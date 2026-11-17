"""批改邏輯的測試。用假的 AI（回傳固定文字的函式），不需要連線。"""

import json

import pytest

from backend import coach
from backend.content import SCENES, STORIES, SUMMARY_LIMIT
from backend.llm import LLMError, parse_json


def fake_llm(payload):
    """做一個假 AI：不管問什麼都回同一份內容。"""
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    return lambda prompt: text


def broken_llm(prompt):
    raise LLMError("連不上")


REPLY = "哈哈真的被妳發現了！妳最近在忙什麼？"


def ai_reply(**overrides):
    data = {
        "empathy": 80, "clarity": 80, "tact": 80,
        "comment": "不錯", "reaction": "她笑了", "reference": "示範", "why": "因為",
        "annotations": [{"quote": "真的被妳發現了", "kind": "good", "note": "先自嘲"}],
        "next_line": "下一句", "next_hint": "下一個提示",
    }
    data.update(overrides)
    return data


# ---------- parse_json

def test_parse_json_plain():
    assert parse_json('{"a": 1}') == {"a": 1}


def test_parse_json_with_code_fence():
    assert parse_json('好的，以下是結果：\n```json\n{"a": 1}\n```') == {"a": 1}


def test_parse_json_with_chatter_around():
    assert parse_json('結果如下 {"a": 1} 希望有幫助') == {"a": 1}


@pytest.mark.parametrize("raw", ["", "   ", "完全不是 JSON", "[1, 2]"])
def test_parse_json_rejects_garbage(raw):
    with pytest.raises(LLMError):
        parse_json(raw)


# ---------- 接話：示範模式

def test_demo_reply_has_no_score():
    result = coach.evaluate_reply(1, 1, "台詞", "abc", llm=None)
    assert result["mode"] == "demo"
    assert "scores" not in result
    assert result["passed"] is None
    assert result["reference"] == SCENES[0]["rounds"][0]["reference"]
    assert result["next_line"] == SCENES[0]["rounds"][1]["line"]


def test_demo_reply_last_round_has_no_next_line():
    result = coach.evaluate_reply(1, 2, "台詞", "abc", llm=None)
    assert result["is_last"] is True
    assert result["next_line"] == ""


# ---------- 接話：AI 模式

def test_ai_reply_overall_is_average_and_ignores_ai_overall():
    llm = fake_llm(ai_reply(empathy=90, clarity=60, tact=75, overall=100))
    result = coach.evaluate_reply(1, 1, "台詞", REPLY, llm=llm)
    assert result["scores"]["overall"] == 75


def test_ai_reply_passes_at_threshold():
    llm = fake_llm(ai_reply(empathy=70, clarity=70, tact=70))
    assert coach.evaluate_reply(1, 1, "台詞", REPLY, llm=llm)["passed"] is True


def test_ai_reply_fails_below_threshold():
    llm = fake_llm(ai_reply(empathy=69, clarity=69, tact=69))
    result = coach.evaluate_reply(1, 1, "台詞", REPLY, llm=llm)
    assert result["passed"] is False
    assert result["pass_score"] == 70


def test_harder_scene_has_higher_threshold():
    llm = fake_llm(ai_reply(empathy=80, clarity=80, tact=80))
    assert coach.evaluate_reply(1, 1, "台詞", REPLY, llm=llm)["passed"] is True
    assert coach.evaluate_reply(4, 1, "台詞", REPLY, llm=llm)["passed"] is False


def test_ai_reply_clamps_and_cleans_scores():
    llm = fake_llm(ai_reply(empathy=250, clarity=-5, tact="abc"))
    scores = coach.evaluate_reply(1, 1, "台詞", REPLY, llm=llm)["scores"]
    assert (scores["empathy"], scores["clarity"], scores["tact"]) == (100, 0, 0)


def test_ai_reply_drops_annotations_not_in_reply():
    llm = fake_llm(ai_reply(annotations=[
        {"quote": "真的被妳發現了", "kind": "good", "note": "好"},
        {"quote": "這句話學員根本沒講", "kind": "fix", "note": "改"},
        {"quote": "", "kind": "fix", "note": "空的"},
        "不是物件",
    ]))
    notes = coach.evaluate_reply(1, 1, "台詞", REPLY, llm=llm)["annotations"]
    assert [n["quote"] for n in notes] == ["真的被妳發現了"]
    assert notes[0]["kind"] == "good"


def test_ai_reply_unknown_kind_becomes_fix():
    llm = fake_llm(ai_reply(annotations=[{"quote": "哈哈", "kind": "???", "note": "x"}]))
    assert coach.evaluate_reply(1, 1, "台詞", REPLY, llm=llm)["annotations"][0]["kind"] == "fix"


def test_ai_reply_last_round_gives_closing_not_next_line():
    result = coach.evaluate_reply(1, 2, "台詞", REPLY, llm=fake_llm(ai_reply(next_line="再見")))
    assert result["next_line"] == "" and result["closing"] == "再見"


def test_ai_reply_missing_next_line_falls_back_to_script():
    result = coach.evaluate_reply(1, 1, "台詞", REPLY, llm=fake_llm(ai_reply(next_line="", next_hint="")))
    assert result["next_line"] == SCENES[0]["rounds"][1]["line"]
    assert result["next_hint"] == SCENES[0]["rounds"][1]["hint"]


@pytest.mark.parametrize("llm", [broken_llm, fake_llm("我不是 JSON")])
def test_ai_failure_falls_back_to_demo_and_says_so(llm):
    result = coach.evaluate_reply(1, 1, "台詞", REPLY, llm=llm)
    assert result["mode"] == "demo"
    assert result["ai_failed"] is True
    assert "scores" not in result


def test_reply_prompt_contains_the_conversation():
    seen = {}

    def spy(prompt):
        seen["prompt"] = prompt
        return json.dumps(ai_reply())

    coach.evaluate_reply(2, 2, "這一句台詞", "我的回覆", history=[{"line": "上一句", "reply": "上一答"}], llm=spy)
    for piece in ("同事阿強", "這一句台詞", "我的回覆", "上一句", "上一答", "第 2 回合"):
        assert piece in seen["prompt"]


def test_unknown_scene_or_round():
    with pytest.raises(coach.NotFound):
        coach.evaluate_reply(99, 1, "x", "y")
    with pytest.raises(coach.NotFound):
        coach.evaluate_reply(1, 3, "x", "y")


# ---------- 長話短說

def test_count_chars_ignores_whitespace_only():
    assert coach.count_chars("一 二\n三，4。") == 6


def test_every_offline_story_has_a_valid_reference():
    for story in STORIES:
        assert 80 <= coach.count_chars(story["reference"]) <= SUMMARY_LIMIT, story["title"]
        assert len(story["points"]) == 3


def test_demo_summary_uses_the_reference_of_that_story():
    for story in STORIES:
        result = coach.evaluate_summary("隨便寫", story_id=story["id"], llm=None)
        assert result["mode"] == "demo" and "scores" not in result
        assert result["reference"] == story["reference"]


def test_summary_length_check_is_real_even_in_demo():
    ok = coach.evaluate_summary("字" * 150, story_id=1)
    over = coach.evaluate_summary("字" * 151, story_id=1)
    assert ok["within_limit"] is True and ok["over_by"] == 0
    assert over["within_limit"] is False and over["over_by"] == 1


def ai_summary(**overrides):
    data = {"focus": 80, "concise": 80, "comment": "好", "tip": "先講結果",
            "wordy": [{"quote": "基本上", "suggestion": "刪掉"}], "reference": "示範摘要"}
    data.update(overrides)
    return data


def test_ai_summary_passes_only_when_within_limit():
    llm = fake_llm(ai_summary(focus=90, concise=90))
    assert coach.evaluate_summary("基本上" + "字" * 100, story_id=1, llm=llm)["passed"] is True
    assert coach.evaluate_summary("基本上" + "字" * 200, story_id=1, llm=llm)["passed"] is False


def test_ai_summary_fails_on_low_score():
    llm = fake_llm(ai_summary(focus=60, concise=70))
    result = coach.evaluate_summary("基本上這樣", story_id=1, llm=llm)
    assert result["scores"]["overall"] == 65 and result["passed"] is False


def test_ai_summary_keeps_only_real_wordy_quotes():
    llm = fake_llm(ai_summary(wordy=[
        {"quote": "基本上", "suggestion": "刪掉"},
        {"quote": "沒寫過的字", "suggestion": "刪掉"},
    ]))
    result = coach.evaluate_summary("基本上出事了", story_id=1, llm=llm)
    assert [w["quote"] for w in result["wordy"]] == ["基本上"]


def test_ai_summary_replaces_overlong_reference():
    llm = fake_llm(ai_summary(reference="長" * 151))
    assert coach.evaluate_summary("基本上", story_id=2, llm=llm)["reference"] == STORIES[1]["reference"]


def test_ai_summary_failure_falls_back_to_demo():
    result = coach.evaluate_summary("基本上", story_id=1, llm=broken_llm)
    assert result["mode"] == "demo" and result["ai_failed"] is True


def test_summary_needs_some_story():
    with pytest.raises(coach.NotFound):
        coach.evaluate_summary("x")
    with pytest.raises(coach.NotFound):
        coach.evaluate_summary("x", story_id=99)


# ---------- 換題

def test_next_story_cycles_offline():
    assert coach.next_story(None)["id"] == 1
    assert coach.next_story(1)["id"] == 2
    assert coach.next_story(4)["id"] == 1


def test_next_story_from_ai():
    llm = fake_llm({"title": "新題目", "content": "內" * 300})
    story = coach.next_story(1, llm=llm)
    assert story["source"] == "ai" and story["id"] is None and story["length"] == 300


@pytest.mark.parametrize("llm", [broken_llm, fake_llm({"title": "", "content": "太短"})])
def test_next_story_falls_back_when_ai_is_bad(llm):
    story = coach.next_story(1, llm=llm)
    assert story["source"] == "offline" and story["id"] == 2
