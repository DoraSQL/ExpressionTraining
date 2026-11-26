"""補一句所以呢的測試。用假的 AI（回傳固定文字的函式），不需要連線。"""

import json

import pytest
from fastapi.testclient import TestClient

from backend import coach, main
from backend.content import SOWHAT_TOPICS
from backend.llm import LLMError

ANSWER = "流量變多卻沒變成訂單，原因很可能是商品頁變慢了。"


def fake_llm(payload):
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    return lambda prompt: text


def broken_llm(prompt):
    raise LLMError("連不上")


def ai_sowhat(**overrides):
    data = {
        "point": {"score": 85, "note": "抓到重點了"},
        "usable": {"score": 75, "note": "對方知道下一步"},
        "comment": "不錯",
        "annotations": [{"quote": "商品頁變慢", "note": "點出原因很好", "kind": "good"}],
        "reference": "參考一句話。",
        "tip": "事實講完，一定要補結論",
    }
    data.update(overrides)
    return data


def run(answer=ANSWER, topic_id=1, llm=None, **kwargs):
    return coach.evaluate_sowhat(answer=answer, topic_id=topic_id, llm=llm, **kwargs)


# ---------- 題庫

def test_every_offline_topic_is_well_formed():
    assert len(SOWHAT_TOPICS) == 4
    assert [t["id"] for t in SOWHAT_TOPICS] == [1, 2, 3, 4]
    for topic in SOWHAT_TOPICS:
        assert topic["title"] and topic["to"]
        assert 50 <= coach.count_chars(topic["content"]) <= 160, topic["title"]
        assert coach.count_sentences(topic["reference"]) == 1, topic["title"]
        assert coach.count_chars(topic["reference"]) <= coach.SOWHAT_MAX_CHARS, topic["title"]


# ---------- 示範模式

def test_demo_has_no_score_but_gives_reference():
    result = run()
    assert result["mode"] == "demo" and result["passed"] is None and "scores" not in result
    assert result["reference"] == SOWHAT_TOPICS[0]["reference"]
    assert result["text"] == ANSWER


def test_sentence_check_is_real_even_in_demo():
    assert run()["single"] is True and run()["sentences"] == 1
    two = run(answer="流量變多了。商品頁變慢了。")
    assert two["sentences"] == 2 and two["single"] is False


def test_answer_is_stripped():
    assert run(answer="  " + ANSWER + " \n")["text"] == ANSWER


def test_demo_with_ai_made_topic_has_no_reference():
    assert run(topic_id=None, topic_text="AI 寫的新題目" * 10)["reference"] is None


def test_needs_some_topic():
    with pytest.raises(coach.NotFound):
        run(topic_id=None)
    with pytest.raises(coach.NotFound):
        run(topic_id=99)


# ---------- AI 批改

def test_ai_overall_is_average_and_ignores_ai_overall():
    result = run(llm=fake_llm(ai_sowhat(overall=100)))
    assert result["mode"] == "ai"
    assert result["scores"] == {"point": 85, "usable": 75, "overall": 80}
    assert result["notes"] == {"point": "抓到重點了", "usable": "對方知道下一步"}


def test_ai_passes_when_everything_is_fine():
    assert run(llm=fake_llm(ai_sowhat()))["passed"] is True


def test_ai_fails_if_one_score_is_too_weak_even_if_average_passes():
    result = run(llm=fake_llm(ai_sowhat(point={"score": 100, "note": ""}, usable={"score": 40, "note": "不知道怎麼辦"})))
    assert result["scores"]["overall"] == 70   # 平均剛好過
    assert result["passed"] is False           # 但有一項低於 60


def test_ai_fails_if_average_is_too_low():
    result = run(llm=fake_llm(ai_sowhat(point={"score": 65, "note": ""}, usable={"score": 65, "note": ""})))
    assert result["scores"]["overall"] == 65 and result["passed"] is False


def test_ai_fails_if_answer_is_two_sentences():
    result = run(answer="變慢了。要修。", llm=fake_llm(ai_sowhat()))
    assert result["single"] is False and result["passed"] is False


def test_ai_scores_are_cleaned():
    result = run(llm=fake_llm(ai_sowhat(point={"score": 999, "note": "x"}, usable="亂寫")))
    assert result["scores"]["point"] == 100 and result["scores"]["usable"] == 0


def test_annotation_quote_must_appear_in_the_answer():
    llm = fake_llm(ai_sowhat(annotations=[
        {"quote": "商品頁變慢", "note": "好", "kind": "good"},
        {"quote": "沒寫過的字", "note": "不存在"},
        {"quote": "流量變多", "note": "可以更具體"},
    ]))
    notes = run(llm=llm)["annotations"]
    assert [(n["quote"], n["kind"]) for n in notes] == [("商品頁變慢", "good"), ("流量變多", "fix")]


def test_annotations_capped_at_three():
    llm = fake_llm(ai_sowhat(annotations=[
        {"quote": "流量", "note": "一"}, {"quote": "訂單", "note": "二"},
        {"quote": "原因", "note": "三"}, {"quote": "商品頁", "note": "四"},
    ]))
    assert len(run(llm=llm)["annotations"]) == 3


def test_ai_reference_must_be_one_short_sentence():
    fallback = SOWHAT_TOPICS[0]["reference"]
    assert run(llm=fake_llm(ai_sowhat(reference="兩句。真的。")))["reference"] == fallback
    assert run(llm=fake_llm(ai_sowhat(reference="字" * 100 + "。")))["reference"] == fallback
    assert run(llm=fake_llm(ai_sowhat(reference=["亂寫"])))["reference"] == fallback
    assert run(llm=fake_llm(ai_sowhat()))["reference"] == "參考一句話。"


def test_ai_bad_reference_on_ai_made_topic_is_none():
    result = run(topic_id=None, topic_text="新題目" * 20, llm=fake_llm(ai_sowhat(reference="兩句。真的。")))
    assert result["reference"] is None


def test_ai_failure_falls_back_to_demo_and_says_so():
    result = run(llm=broken_llm)
    assert result["mode"] == "demo" and result["ai_failed"] is True
    assert result["single"] is True and result["reference"]


@pytest.mark.parametrize("raw", ["完全不是 JSON", "[]", ""])
def test_ai_garbage_falls_back_to_demo(raw):
    assert run(llm=fake_llm(raw))["mode"] == "demo"


def test_prompt_contains_what_the_learner_wrote():
    seen = []
    run(llm=lambda prompt: (seen.append(prompt), json.dumps(ai_sowhat()))[1])
    assert ANSWER in seen[0]
    assert SOWHAT_TOPICS[0]["content"] in seen[0] and SOWHAT_TOPICS[0]["to"] in seen[0]


# ---------- 換題

def test_next_topic_cycles_offline():
    assert coach.next_sowhat_topic(None)["id"] == 1
    assert coach.next_sowhat_topic(1)["id"] == 2
    assert coach.next_sowhat_topic(4)["id"] == 1


def test_public_topic_does_not_leak_the_reference():
    assert "reference" not in json.dumps(coach.next_sowhat_topic(None), ensure_ascii=False)


def test_next_topic_from_ai():
    llm = fake_llm({"title": "新題目", "to": "主管", "content": "內" * 70})
    topic = coach.next_sowhat_topic(1, llm=llm)
    assert topic["source"] == "ai" and topic["id"] is None and topic["to"] == "主管"


@pytest.mark.parametrize("llm", [broken_llm, fake_llm({"title": "", "to": "主管", "content": "太短"}),
                                 fake_llm({"title": "標題", "to": "", "content": "內" * 70})])
def test_next_topic_falls_back_when_ai_is_bad(llm):
    topic = coach.next_sowhat_topic(1, llm=llm)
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
    data = {"answer": ANSWER, "topic_id": 1}
    data.update(overrides)
    return data


def test_meta_has_first_sowhat(client):
    topic = client.get("/api/meta").json()["first_sowhat"]
    assert topic["id"] == 1 and topic["to"] and topic["source"] == "offline" and "reference" not in topic


def test_sowhat_demo(client):
    response = client.post("/api/sowhat", json=body())
    assert response.status_code == 200
    assert response.json()["mode"] == "demo" and response.json()["single"] is True


def test_sowhat_with_ai(client):
    main.app.state.llm = fake_llm(ai_sowhat())
    data = client.post("/api/sowhat", json=body()).json()
    assert data["mode"] == "ai" and data["passed"] is True


@pytest.mark.parametrize("value", ["", "   ", "字" * 101])
def test_sowhat_rejects_blank_or_too_long(client, value):
    assert client.post("/api/sowhat", json=body(answer=value)).status_code == 422


def test_sowhat_unknown_topic_is_404(client):
    assert client.post("/api/sowhat", json=body(topic_id=99)).status_code == 404


def test_sowhat_topic_endpoint(client):
    assert client.post("/api/sowhat/topic", json={"current_id": 1}).json()["id"] == 2
    assert client.post("/api/sowhat/topic", json={}).json()["id"] == 1


def test_sowhat_is_rate_limited(client):
    for _ in range(main.RATE_LIMIT):
        assert client.post("/api/sowhat", json=body()).status_code == 200
    assert client.post("/api/sowhat", json=body()).status_code == 429
