"""模型池：壞掉的先躲開、成功的排前面、清單定期更新、有總時間上限。全部用假時鐘與假模型，不連線。"""

import pytest

from backend import llm as L
from backend.llm import LLMError, ModelPool, build_caller, cooldown_seconds


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class FakeError(Exception):
    def __init__(self, code=None, message=""):
        super().__init__(message)
        self.code = code


def make_pool(names, clock=None):
    clock = clock or Clock()
    box = {"names": list(names), "calls": 0, "fail": False}

    def discover():
        box["calls"] += 1
        if box["fail"]:
            raise RuntimeError("連不上")
        return list(box["names"])

    return ModelPool(discover, clock=clock), box, clock


# ---------- 冷卻時間 ----------

def test_404_and_zero_quota_hide_for_hours():
    assert cooldown_seconds(FakeError(404), 1) >= 3600
    assert cooldown_seconds(FakeError(429, "limit: 0, model: x"), 1) >= 3600


def test_ordinary_429_and_auth_errors():
    assert cooldown_seconds(FakeError(429, "slow down"), 1) == 120
    assert cooldown_seconds(FakeError(403), 1) == 600


def test_transient_errors_back_off_but_are_capped():
    assert cooldown_seconds(FakeError(503), 1) == 60
    assert cooldown_seconds(FakeError(503), 2) == 120
    assert cooldown_seconds(FakeError(504), 3) == 240
    assert cooldown_seconds(FakeError(503), 10) == 600
    assert cooldown_seconds(None, 1) == 60


# ---------- 模型池 ----------

def test_candidates_follow_discovered_order():
    pool, _, _ = make_pool(["a", "b", "c"])
    assert pool.candidates() == ["a", "b", "c"]


def test_failed_model_is_skipped_until_cooldown_ends():
    pool, _, clock = make_pool(["a", "b"])
    pool.bad("a", FakeError(503))
    assert pool.candidates() == ["b"]
    clock.advance(59)
    assert pool.candidates() == ["b"]
    clock.advance(2)
    assert pool.candidates() == ["b", "a"] or pool.candidates() == ["a", "b"]
    assert set(pool.candidates()) == {"a", "b"}


def test_success_moves_model_to_front_and_clears_failures():
    pool, _, clock = make_pool(["a", "b"])
    pool.candidates()  # 實際使用時一定先取候選清單
    pool.bad("a", FakeError(503))
    clock.advance(61)
    pool.good("b")
    assert pool.candidates()[0] == "b"
    pool.bad("a", FakeError(503))
    pool.bad("a", FakeError(503))  # 連續失敗兩次 → 躲 120 秒
    clock.advance(61)
    assert "a" not in pool.candidates()
    pool.good("a")                 # 成功一次，失敗次數歸零
    pool.bad("a", FakeError(503))  # 又是「第一次」失敗 → 只躲 60 秒
    clock.advance(61)
    assert "a" in pool.candidates()


def test_when_everything_is_cooling_still_try_the_one_that_recovers_first():
    pool, _, clock = make_pool(["a", "b"])
    pool.bad("a", FakeError(503))
    clock.advance(10)
    pool.bad("b", FakeError(503))
    assert pool.candidates() == ["a"]  # a 先恢復


def test_list_is_refreshed_after_interval_and_new_models_appended():
    pool, box, clock = make_pool(["a", "b"])
    assert pool.candidates() == ["a", "b"]
    box["names"] = ["b", "c"]
    assert pool.candidates() == ["a", "b"]  # 還沒到更新時間，不重抓
    assert box["calls"] == 1
    clock.advance(L.REFRESH_SECONDS + 1)
    assert pool.candidates() == ["b", "c"]  # a 已被下架；c 是新的
    assert box["calls"] == 2


def test_refresh_failure_keeps_old_list_and_retries_soon():
    pool, box, clock = make_pool(["a"])
    pool.candidates()
    clock.advance(L.REFRESH_SECONDS + 1)
    box["fail"] = True
    assert pool.candidates() == ["a"]
    calls = box["calls"]
    pool.candidates()
    assert box["calls"] == calls  # 剛失敗，不會每個請求都重抓
    clock.advance(61)
    box["fail"] = False
    box["names"] = ["a", "z"]
    assert pool.candidates() == ["a", "z"]


def test_empty_discovery_gives_no_candidates():
    pool, _, _ = make_pool([])
    assert pool.candidates() == []


# ---------- 呼叫流程 ----------

def make_caller(names, script):
    """script: {模型名: 要回的文字，或要丟的例外}"""
    pool, box, clock = make_pool(names)
    tried = []

    def generate(name, prompt):
        tried.append(name)
        result = script[name]
        if isinstance(result, Exception):
            clock.advance(2)
            raise result
        return result

    return build_caller(generate, pool, clock=clock), pool, tried, clock


def test_falls_back_to_next_model():
    call, _, tried, _ = make_caller(["a", "b"], {"a": FakeError(503), "b": "好"})
    assert call("題目") == "好"
    assert tried == ["a", "b"]


def test_second_request_skips_the_broken_model():
    call, _, tried, _ = make_caller(["a", "b"], {"a": FakeError(503), "b": "好"})
    call("1")
    tried.clear()
    assert call("2") == "好"
    assert tried == ["b"]  # a 還在躲，不浪費時間


def test_all_failed_raises_llm_error():
    call, _, _, _ = make_caller(["a", "b"], {"a": FakeError(503), "b": FakeError(404)})
    with pytest.raises(LLMError):
        call("x")


def test_empty_text_counts_as_failure():
    call, pool, tried, _ = make_caller(["a", "b"], {"a": "", "b": "好"})
    assert call("x") == "好"
    assert pool.candidates() == ["b", "a"][:1] or "a" not in pool.candidates()


def test_no_models_raises():
    call, _, _, _ = make_caller([], {})
    with pytest.raises(LLMError):
        call("x")


def test_stops_trying_after_total_budget(monkeypatch):
    monkeypatch.setattr(L, "TOTAL_BUDGET_S", 5)
    call, _, tried, clock = make_caller(
        ["a", "b", "c"], {"a": FakeError(504), "b": FakeError(504), "c": "好"}
    )
    # a 花 2 秒、b 花 2 秒，累計 4 秒還沒超過 5 秒 → 會試到 c
    assert call("x") == "好"
    monkeypatch.setattr(L, "TOTAL_BUDGET_S", 3)
    call2, _, tried2, _ = make_caller(
        ["a", "b", "c"], {"a": FakeError(504), "b": FakeError(504), "c": "好"}
    )
    with pytest.raises(LLMError):
        call2("x")  # a、b 共 4 秒 > 3 秒，不再試 c
    assert tried2 == ["a", "b"]
