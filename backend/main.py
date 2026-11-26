"""網站入口：提供批改 API，並把 web/ 資料夾當成網頁送出去。

啟動：uvicorn backend.main:app --reload
"""

from __future__ import annotations

import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import coach
from .content import SUMMARY_LIMIT
from .llm import LLM, make_gemini_llm

load_dotenv()

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
RATE_LIMIT = 10          # 每個訪客
RATE_WINDOW_SECONDS = 60  # 每分鐘最多幾次批改

app = FastAPI(title="表達特訓", docs_url=None, redoc_url=None)
app.state.llm = make_gemini_llm(os.getenv("GEMINI_API_KEY", ""))
app.state.hits = defaultdict(deque)


def get_llm(request: Request) -> Optional[LLM]:
    return request.app.state.llm


def rate_limit(request: Request) -> None:
    """同一個訪客一分鐘內批改太多次就請他等一下，保護 AI 額度。"""
    who = request.client.host if request.client else "unknown"
    now = time.monotonic()
    hits = request.app.state.hits[who]
    while hits and now - hits[0] > RATE_WINDOW_SECONDS:
        hits.popleft()
    if len(hits) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="練得太快了，休息一分鐘再繼續。")
    hits.append(now)


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("不能是空白")
    return value


class Turn(BaseModel):
    line: str = Field(max_length=300)
    reply: str = Field(max_length=400)


class ReplyRequest(BaseModel):
    scene_id: int
    round: int = Field(ge=1, le=5)
    line: str = Field(min_length=1, max_length=300)
    reply: str = Field(min_length=1, max_length=400)
    history: list[Turn] = Field(default_factory=list, max_length=4)

    _check_reply = field_validator("reply")(_not_blank)


class SummaryRequest(BaseModel):
    summary: str = Field(min_length=1, max_length=600)
    story_id: Optional[int] = None
    story_text: Optional[str] = Field(default=None, max_length=1000)

    _check_summary = field_validator("summary")(_not_blank)


class StoryRequest(BaseModel):
    current_id: Optional[int] = None


class ThreeRequest(BaseModel):
    what: str = Field(min_length=1, max_length=120)
    why: str = Field(min_length=1, max_length=120)
    ask: str = Field(min_length=1, max_length=120)
    topic_id: Optional[int] = None
    topic_text: Optional[str] = Field(default=None, max_length=600)
    topic_to: Optional[str] = Field(default=None, max_length=40)

    _check = field_validator("what", "why", "ask")(_not_blank)


class SoWhatRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=100)
    topic_id: Optional[int] = None
    topic_text: Optional[str] = Field(default=None, max_length=600)
    topic_to: Optional[str] = Field(default=None, max_length=40)

    _check = field_validator("answer")(_not_blank)


@app.exception_handler(coach.NotFound)
async def not_found_handler(_: Request, error: coach.NotFound) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.get("/api/meta")
def meta(llm: Optional[LLM] = Depends(get_llm)) -> dict:
    return {
        "mode": "ai" if llm else "demo",
        "summary_limit": SUMMARY_LIMIT,
        "scenes": coach.public_scenes(),
        "first_story": coach.next_story(current_id=None, llm=None),
        "first_topic": coach.next_topic(current_id=None, llm=None),
        "first_sowhat": coach.next_sowhat_topic(current_id=None, llm=None),
    }


@app.post("/api/reply", dependencies=[Depends(rate_limit)])
def reply(body: ReplyRequest, llm: Optional[LLM] = Depends(get_llm)) -> dict:
    return coach.evaluate_reply(
        scene_id=body.scene_id,
        round_num=body.round,
        line=body.line,
        reply=body.reply,
        history=[turn.model_dump() for turn in body.history],
        llm=llm,
    )


@app.post("/api/summary", dependencies=[Depends(rate_limit)])
def summary(body: SummaryRequest, llm: Optional[LLM] = Depends(get_llm)) -> dict:
    return coach.evaluate_summary(
        summary=body.summary, story_id=body.story_id, story_text=body.story_text, llm=llm
    )


@app.post("/api/story", dependencies=[Depends(rate_limit)])
def story(body: StoryRequest, llm: Optional[LLM] = Depends(get_llm)) -> dict:
    return coach.next_story(current_id=body.current_id, llm=llm)


@app.post("/api/three", dependencies=[Depends(rate_limit)])
def three(body: ThreeRequest, llm: Optional[LLM] = Depends(get_llm)) -> dict:
    return coach.evaluate_three(
        what=body.what, why=body.why, ask=body.ask,
        topic_id=body.topic_id, topic_text=body.topic_text, topic_to=body.topic_to, llm=llm,
    )


@app.post("/api/three/topic", dependencies=[Depends(rate_limit)])
def three_topic(body: StoryRequest, llm: Optional[LLM] = Depends(get_llm)) -> dict:
    return coach.next_topic(current_id=body.current_id, llm=llm)


@app.post("/api/sowhat", dependencies=[Depends(rate_limit)])
def sowhat(body: SoWhatRequest, llm: Optional[LLM] = Depends(get_llm)) -> dict:
    return coach.evaluate_sowhat(
        answer=body.answer, topic_id=body.topic_id, topic_text=body.topic_text, topic_to=body.topic_to, llm=llm,
    )


@app.post("/api/sowhat/topic", dependencies=[Depends(rate_limit)])
def sowhat_topic(body: StoryRequest, llm: Optional[LLM] = Depends(get_llm)) -> dict:
    return coach.next_sowhat_topic(current_id=body.current_id, llm=llm)


if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
