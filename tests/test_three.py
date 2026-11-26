"""三句話說清楚的測試。用假的 AI（回傳固定文字的函式），不需要連線。"""

import json

import pytest
from fastapi.testclient import TestClient

from backend import coach, main
from backend.content import THREE_TOPICS
from backend.llm import LLMError

WHAT = "原廠零件漲價了。"
WHY = "照原價出貨會虧錢。"
ASK = "請您今天決定要不要重談價格。"


def fake_llm(payload):
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    return lambda prompt: text


def broken_llm(prompt):
    raise LLMError("連不上")


def ai_three(**overrides):
    data = {
        "what": {"score": 85, "note": "第一句交代清楚了"},
        "why": {"score": 80, "note": "有說出損失"},
        "ask": {"score": 75, "note": "請求很具體"},
        "comment": "不錯",
        "annotations": [{"part": "ask", "quote": "今天決定", "note": "有期限很好"}],
        "reference": {"what": "參考一。", "why": "參考二。", "ask": "參考三。"},
        "tip": "先講事，再講痛，最後講要什麼",
    }
    data.update(overrides)
    return data


def run(what=WHAT, why=WHY, ask=ASK, topic_id=1, llm=None, **kwargs):
    return coach.evaluate_three(what=what, why=why, ask=ask, topic_id=topic_id, llm=llm, **kwargs)


# ---------- 數句子

@pytest.mark.parametrize("text, expected", [
    ("只有一句。", 1),
    ("沒有句號也算一句", 1),
    ("第一句。第二句。", 2),
    ("真的嗎？太好了！", 2),
    ("逗號，頓號、不會，切開。", 1),
    ("先這樣；再那樣。", 2),
    ("連續標點也只算一個斷點！！！", 1),
    ("等一下⋯⋯好。", 1),
    ("", 0),
    ("   \n ", 0),
])
def test_count_sentences(text, expected):
    assert coach.count_sentences(text) == expected


# ---------- 題庫

def test_every_offline_topic_is_well_formed():
    assert len(THREE_TOPICS) == 4
    assert [t["id"] for t in THREE_TOPICS] == [1, 2, 3, 4]
    for topic in THREE_TOPICS:
        assert topic["title"] and topic["to"] and coach.count_chars(topic["content"]) >= 60
        for key in ("what", "why", "ask"):
            ref = topic["reference"][key]
            assert coach.count_sentences(ref) == 1, (topic["title"], key)
            assert coach.count_chars(ref) <= 120, (topic["title"], key)


# ---------- 示範模式

def test_demo_has_no_score_but_gives_reference():
    result = run()
    assert result["mode"] == "demo" and result["passed"] is None and "scores" not in result
    assert result["reference"] == THREE_TOPICS[0]["reference"]


def test_sentence_check_is_real_even_in_demo():
    result = run(what="第一句。第二句。")
    by_key = {p["key"]: p for p in result["parts"]}
    assert by_key["what"]["sentences"] == 2 and by_key["what"]["single"] is False
    assert by_key["why"]["single"] is True
    assert result["all_single"] is False


def test_parts_come_back_in_order_with_labels():
    result = run()
    assert [p["key"] for p in result["parts"]] == ["what", "why", "ask"]
    assert [p["text"] for p in result["parts"]] == [WHAT, WHY, ASK]
    assert all(p["label"] for p in result["parts"])
    assert result["all_single"] is True


def test_demo_with_ai_made_topic_has_no_reference():
    result = run(topic_id=None, topic_text="AI 寫的新題目" * 10)
    assert result["reference"] is None


def test_needs_some_topic():
    with pytest.raises(coach.NotFound):
        run(topic_id=None)
    with pytest.raises(coach.NotFound):
        run(topic_id=99)


# ---------- AI 批改

def test_ai_overall_is_average_and_ignores_ai_overall():
    result = run(llm=fake_llm(ai_three(overall=100)))
    assert result["mode"] == "ai"
    assert result["scores"] == {"what": 85, "why": 80, "ask": 75, "overall": 80}


def test_ai_passes_when_everything_is_fine():
    assert run(llm=fake_llm(ai_three()))["passed"] is True


def test_ai_fails_if_any_sentence_is_too_weak():
    llm = fake_llm(ai_three(**{"ask": {"score": 40, "note": "沒說要對方做什麼"},
                               "what": {"score": 100, "note": ""}, "why": {"score": 100, "note": ""}}))
    result = run(llm=llm)
    by_key = {p["key"]: p for p in result["parts"]}
    assert result["scores"]["overall"] == 80          # 平均有過
    assert by_key["ask"]["ok"] is False and by_key["what"]["ok"] is True
    assert result["passed"] is False                  # 但有一句沒做到，不算過關
    assert by_key["ask"]["note"] == "沒說要對方做什麼"


def test_ai_fails_if_a_box_holds_two_sentences():
    result = run(why="虧錢。很嚴重。", llm=fake_llm(ai_three()))
    by_key = {p["key"]: p for p in result["parts"]}
    assert by_key["why"]["ok"] is False and result["passed"] is False


def test_ai_scores_are_cleaned():
    llm = fake_llm(ai_three(what={"score": 999, "note": "x"}, why={"score": "abc"}, ask="亂寫"))
    scores = run(llm=llm)["scores"]
    assert scores["what"] == 100 and scores["why"] == 0 and scores["ask"] == 0


def test_annotation_must_quote_the_right_sentence():
    llm = fake_llm(ai_three(annotations=[
        {"part": "ask", "quote": "今天決定", "note": "好"},
        {"part": "what", "quote": "今天決定", "note": "引用的字不在第一句"},
        {"part": "why", "quote": "沒寫過的字", "note": "不存在"},
        {"part": "zzz", "quote": "漲價", "note": "沒有這個部位"},
        {"part": "what", "quote": "漲價", "note": "好", "kind": "good"},
    ]))
    notes = run(llm=llm)["annotations"]
    assert [(n["part"], n["quote"]) for n in notes] == [("ask", "今天決定"), ("what", "漲價")]


def test_annotations_capped_at_three():
    llm = fake_llm(ai_three(annotations=[
        {"part": "what", "quote": "原廠", "note": "一"},
        {"part": "what", "quote": "零件", "note": "二"},
        {"part": "why", "quote": "虧錢", "note": "三"},
        {"part": "ask", "quote": "重談", "note": "四"},
    ]))
    assert len(run(llm=llm)["annotations"]) == 3


def test_ai_reference_must_be_three_single_sentences():
    bad = fake_llm(ai_three(reference={"what": "兩句。真的。", "why": "好。", "ask": "好。"}))
    assert run(llm=bad)["reference"] == THREE_TOPICS[0]["reference"]
    missing = fake_llm(ai_three(reference={"what": "好。"}))
    assert run(llm=missing)["reference"] == THREE_TOPICS[0]["reference"]
    good = fake_llm(ai_three())
    assert run(llm=good)["reference"] == {"what": "參考一。", "why": "參考二。", "ask": "參考三。"}


def test_ai_bad_reference_on_ai_made_topic_is_none():
    llm = fake_llm(ai_three(reference="亂寫"))
    assert run(topic_id=None, topic_text="新題目" * 20, llm=llm)["reference"] is None


def test_ai_failure_falls_back_to_demo_and_says_so():
    result = run(llm=broken_llm)
    assert result["mode"] == "demo" and result["ai_failed"] is True
    assert result["all_single"] is True and result["reference"]


@pytest.mark.parametrize("raw", ["完全不是 JSON", "[]", ""])
def test_ai_garbage_falls_back_to_demo(raw):
    assert run(llm=fake_llm(raw))["mode"] == "demo"


def test_prompt_contains_what_the_learner_wrote():
    seen = []
    run(llm=lambda prompt: (seen.append(prompt), json.dumps(ai_three()))[1])
    assert WHAT in seen[0] and WHY in seen[0] and ASK in seen[0]
    assert THREE_TOPICS[0]["content"] in seen[0] and THREE_TOPICS[0]["to"] in seen[0]


# ---------- 換題

def test_next_topic_cycles_offline():
    assert coach.next_topic(None)["id"] == 1
    assert coach.next_topic(1)["id"] == 2
    assert coach.next_topic(4)["id"] == 1


def test_public_topic_does_not_leak_the_reference():
    assert "reference" not in json.dumps(coach.next_topic(None), ensure_ascii=False)


def test_next_topic_from_ai():
    llm = fake_llm({"title": "新題目", "to": "主管", "content": "內" * 80})
    topic = coach.next_topic(1, llm=llm)
    assert topic["source"] == "ai" and topic["id"] is None and topic["to"] == "主管"


@pytest.mark.parametrize("llm", [broken_llm, fake_llm({"title": "", "to": "主管", "content": "太短"}),
                                 fake_llm({"title": "標題", "to": "", "content": "內" * 80})])
def test_next_topic_falls_back_when_ai_is_bad(llm):
    topic = coach.next_topic(1, llm=llm)
    assert topic["source"] == "offline" and topic["id"] == 2


# ---------- API

@pytest.fixture
def client():
    main.app.state.llm = None
    main.app.state.hits.clear()
    with TestClient(main.app) as test_client:
        yield test_client
    main.app.state.llm = None
    main.app.state.hits.clear()


def body(**overrides):
    data = {"what": WHAT, "why": WHY, "ask": ASK, "topic_id": 1}
    data.update(overrides)
    return data


def test_meta_has_first_topic(client):
    topic = client.get("/api/meta").json()["first_topic"]
    assert topic["id"] == 1 and topic["to"] and topic["source"] == "offline"


def test_three_demo(client):
    response = client.post("/api/three", json=body())
    assert response.status_code == 200
    assert response.json()["mode"] == "demo" and response.json()["all_single"] is True


def test_three_with_ai(client):
    main.app.state.llm = fake_llm(ai_three())
    data = client.post("/api/three", json=body()).json()
    assert data["mode"] == "ai" and data["passed"] is True


@pytest.mark.parametrize("field", ["what", "why", "ask"])
@pytest.mark.parametrize("value", ["", "   ", "字" * 121])
def test_three_rejects_blank_or_too_long(client, field, value):
    assert client.post("/api/three", json=body(**{field: value})).status_code == 422


def test_three_unknown_topic_is_404(client):
    assert client.post("/api/three", json=body(topic_id=99)).status_code == 404


def test_three_topic_endpoint(client):
    assert client.post("/api/three/topic", json={"current_id": 1}).json()["id"] == 2
    assert client.post("/api/three/topic", json={}).json()["id"] == 1


def test_three_is_rate_limited(client):
    for _ in range(main.RATE_LIMIT):
        assert client.post("/api/three", json=body()).status_code == 200
    assert client.post("/api/three", json=body()).status_code == 429
