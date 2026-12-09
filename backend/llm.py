"""跟 Gemini 講話的地方，以及把 AI 回覆整理成 JSON 的工具。

其他模組只認得「給一段提示詞、回一段文字」的函式（LLM），
所以測試時可以換成假的函式，不需要真的連線。
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from typing import Callable, Optional

LLM = Callable[[str], str]

log = logging.getLogger("expression.llm")

MAX_MODELS_TO_TRY = 3
TIMEOUT_MS = 25_000
_SKIP_WORDS = ("image", "tts", "audio", "live", "embedding", "vision", "robotics", "computer")


class LLMError(RuntimeError):
    """AI 連不上，或回來的東西看不懂。"""


def parse_json(raw: str) -> dict:
    """把 AI 回的文字變成 dict。AI 有時會多包一層 ```json 或加開場白，這裡三種都試。"""
    if not raw or not raw.strip():
        raise LLMError("AI 沒有回傳內容")
    text = raw.strip()
    candidates = [text]
    block = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if block:
        candidates.append(block.group(1))
    brace = re.search(r"\{[\s\S]*\}", text)
    if brace:
        candidates.append(brace.group(0))
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        if isinstance(data, dict):
            return data
    raise LLMError("AI 回傳的不是可以讀懂的 JSON")


def _pick_models(client) -> list[str]:
    """挑出最多三個可用的文字模型。有設定 GEMINI_MODEL 就優先用它。"""
    chosen: list[str] = []
    preferred = os.getenv("GEMINI_MODEL", "").strip()
    if preferred:
        chosen.append(preferred)
    try:
        names = []
        for model in client.models.list():
            actions = getattr(model, "supported_actions", None) or []
            if actions and "generateContent" not in actions:
                continue
            name = (model.name or "").removeprefix("models/")
            if "gemini" not in name or any(word in name for word in _SKIP_WORDS):
                continue
            names.append(name)
        # flash 系列又快又便宜，排前面；同類中版本新的排前面
        flash = sorted([n for n in names if "flash" in n and "lite" not in n], reverse=True)
        rest = [n for n in names if n not in flash]
        for name in flash + rest:
            if name not in chosen:
                chosen.append(name)
    except Exception as error:
        log.warning("列出 Gemini 模型失敗：%s: %s", type(error).__name__, error)
    log.info("將依序嘗試的模型：%s", chosen[:MAX_MODELS_TO_TRY])
    return chosen[:MAX_MODELS_TO_TRY]


def make_gemini_llm(api_key: str) -> Optional[LLM]:
    """有金鑰就回傳一個可以呼叫的函式；沒有就回傳 None（示範模式）。"""
    api_key = (api_key or "").strip()
    if not api_key:
        return None
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return None

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))
    config = types.GenerateContentConfig(response_mime_type="application/json")
    state: dict = {"models": None}

    def call(prompt: str) -> str:
        if state["models"] is None:
            state["models"] = _pick_models(client)
        if not state["models"]:
            raise LLMError("找不到可用的 Gemini 模型")
        last_error: Exception | None = None
        for name in list(state["models"]):
            started = time.monotonic()
            try:
                response = client.models.generate_content(model=name, contents=prompt, config=config)
                text = getattr(response, "text", None)
                if text:
                    # 成功的模型移到最前面，下次先用它
                    state["models"].remove(name)
                    state["models"].insert(0, name)
                    return text
            except Exception as error:  # 換下一個模型再試
                last_error = error
                log.warning("模型 %s 失敗（%.1f 秒）：%s: %s", name, time.monotonic() - started, type(error).__name__, error)
                continue
            log.warning("模型 %s 回了空內容（%.1f 秒）", name, time.monotonic() - started)
        raise LLMError(f"AI 暫時連不上：{last_error}")

    return call
