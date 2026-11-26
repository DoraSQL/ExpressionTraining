"""API 的測試：網址、輸入檢查、次數上限。"""

import json

import pytest
from fastapi.testclient import TestClient

from backend import main


@pytest.fixture
def client():
    main.app.state.llm = None
    main.app.state.hits.clear()
    with TestClient(main.app) as test_client:
        yield test_client
    main.app.state.llm = None
    main.app.state.hits.clear()


def test_meta_in_demo_mode(client):
    data = client.get("/api/meta").json()
    assert data["mode"] == "demo"
    assert data["summary_limit"] == 150
    assert [s["id"] for s in data["scenes"]] == [1, 2, 3, 4]
    assert "reference" not in json.dumps(data["scenes"])
    assert data["first_story"]["id"] == 1


def test_meta_reports_ai_mode_when_llm_exists(client):
    main.app.state.llm = lambda prompt: "{}"
    assert client.get("/api/meta").json()["mode"] == "ai"


def test_reply_demo(client):
    response = client.post("/api/reply", json={"scene_id": 1, "round": 1, "line": "台詞", "reply": "你好"})
    assert response.status_code == 200
    assert response.json()["mode"] == "demo"


def test_reply_with_ai(client):
    main.app.state.llm = lambda prompt: json.dumps({"empathy": 90, "clarity": 90, "tact": 90})
    data = client.post("/api/reply", json={"scene_id": 1, "round": 1, "line": "台詞", "reply": "你好"}).json()
    assert data["mode"] == "ai" and data["scores"]["overall"] == 90 and data["passed"] is True


@pytest.mark.parametrize("reply", ["", "   \n ", "字" * 401])
def test_reply_rejects_blank_or_too_long(client, reply):
    response = client.post("/api/reply", json={"scene_id": 1, "round": 1, "line": "台詞", "reply": reply})
    assert response.status_code == 422


def test_reply_unknown_scene_is_404(client):
    response = client.post("/api/reply", json={"scene_id": 9, "round": 1, "line": "台詞", "reply": "你好"})
    assert response.status_code == 404


def test_summary_demo(client):
    data = client.post("/api/summary", json={"summary": "字" * 160, "story_id": 3}).json()
    assert data["mode"] == "demo" and data["over_by"] == 10 and data["reference"]


def test_summary_rejects_too_long(client):
    assert client.post("/api/summary", json={"summary": "字" * 601, "story_id": 1}).status_code == 422


def test_story_cycles(client):
    assert client.post("/api/story", json={"current_id": 1}).json()["id"] == 2


def test_rate_limit(client):
    body = {"scene_id": 1, "round": 1, "line": "台詞", "reply": "你好"}
    codes = [client.post("/api/reply", json=body).status_code for _ in range(main.RATE_LIMIT + 1)]
    assert codes[:-1] == [200] * main.RATE_LIMIT
    assert codes[-1] == 429


@pytest.mark.skipif(not (main.WEB_DIR / "index.html").exists(), reason="首頁在第二階段才會建立")
def test_home_page_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "表達特訓" in response.text
