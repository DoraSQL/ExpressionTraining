"""跟 Gemini 講話的地方，以及把 AI 回覆整理成 JSON 的工具。

其他模組只認得「給一段提示詞、回一段文字」的函式（LLM），
所以測試時可以換成假的函式，不需要真的連線。
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from typing import Callable, Optional

LLM = Callable[[str], str]

log = logging.getLogger("expression.llm")

MAX_MODELS_TO_TRY = 4        # 一次請求最多試幾個模型
TIMEOUT_MS = 15_000          # 單一模型最多等幾毫秒（flash-lite 平常 2～5 秒）
TOTAL_BUDGET_S = 35          # 一次請求總共最多等幾秒，超過就不再換下一個模型
REFRESH_SECONDS = 1800       # 模型清單多久重新抓一次（Google 會下架或新增模型）
# 這些名稱的模型不是拿來批改文字的，或免費方案不能用、行為不穩定（實測 omni 系列免費方案額度是 0）
_SKIP_WORDS = (
    "image", "tts", "audio", "live", "embedding", "vision", "robotics", "computer",
    "omni", "preview", "exp", "transcribe", "banana", "customtools", "latest",
    "argon", "carbon", "hydrogen", "neon", "pro",
)


def rank_models(names: list[str]) -> list[str]:
    """把可用的模型名稱排出嘗試順序。

    實測（2026-12）：flash-lite 約 2.5～4 秒回覆，一般 flash 要 45～88 秒（會逾時），
    所以先用 flash-lite，再用 flash；同類中版本新的排前面。
    """
    usable = [n for n in names if "gemini" in n and not any(word in n for word in _SKIP_WORDS)]
    lite = sorted([n for n in usable if "lite" in n], reverse=True)
    flash = sorted([n for n in usable if "flash" in n and "lite" not in n], reverse=True)
    rest = [n for n in usable if n not in lite and n not in flash]
    return lite + flash + rest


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


def _discover_models(client) -> list[str]:
    """向 Gemini 問現在有哪些模型，排出嘗試順序。有設定 GEMINI_MODEL 就排最前面。失敗會丟例外。"""
    chosen: list[str] = []
    preferred = os.getenv("GEMINI_MODEL", "").strip()
    if preferred:
        chosen.append(preferred)
    names = []
    for model in client.models.list():
        actions = getattr(model, "supported_actions", None) or []
        if actions and "generateContent" not in actions:
            continue
        names.append((model.name or "").removeprefix("models/"))
    for name in rank_models(names):
        if name not in chosen:
            chosen.append(name)
    return chosen


def cooldown_seconds(error: Optional[BaseException], fails: int) -> float:
    """這個模型失敗後，要先躲多久再試。

    - 404（下架）、429 且額度為 0（免費方案不能用）：基本上不會自己好，躲 6 小時。
    - 429 一般（用太快）：躲 2 分鐘。
    - 400／401／403（金鑰或請求有問題）：躲 10 分鐘。
    - 其他（503 太多人用、504／逾時、空回應）：暫時性的，第一次躲 1 分鐘，連續失敗越躲越久，上限 10 分鐘。
    """
    code = getattr(error, "code", None)
    text = str(error or "")
    if code == 404:
        return 6 * 3600
    if code == 429:
        return 6 * 3600 if "limit: 0" in text else 120
    if code in (400, 401, 403):
        return 600
    return min(60 * 2 ** max(fails - 1, 0), 600)


class ModelPool:
    """記住每個模型最近的狀況：壞掉的先躲開、成功的排前面、清單定期更新。

    多個訪客同時請求也安全（用鎖保護）。時鐘與抓清單的函式都可以換成假的，方便測試。
    """

    def __init__(self, discover: Callable[[], list[str]], clock: Callable[[], float] = time.monotonic):
        self._discover = discover
        self._clock = clock
        self._lock = threading.Lock()
        self._models: list[str] = []
        self._refreshed_at: Optional[float] = None
        self._cool_until: dict[str, float] = {}
        self._fails: dict[str, int] = {}

    def _refresh_if_stale(self) -> None:
        now = self._clock()
        if self._refreshed_at is not None and now - self._refreshed_at < REFRESH_SECONDS and self._models:
            return
        try:
            found = self._discover()
        except Exception as error:
            log.warning("列出 Gemini 模型失敗：%s: %s", type(error).__name__, error)
            # 失敗就沿用舊清單；一分鐘後再試，不要每個請求都重抓
            self._refreshed_at = now - REFRESH_SECONDS + 60
            return
        if found:
            if found != self._models:
                log.warning("可用模型清單：%s", found)
            # 已經成功過的模型維持原本的前後順序，新的接在後面
            kept = [m for m in self._models if m in found]
            self._models = kept + [m for m in found if m not in kept]
        self._refreshed_at = now

    def candidates(self) -> list[str]:
        """這一次請求要依序嘗試的模型。"""
        with self._lock:
            self._refresh_if_stale()
            now = self._clock()
            ready = [m for m in self._models if self._cool_until.get(m, 0) <= now]
            if not ready and self._models:
                # 全部都在躲：硬挑最快恢復的一個試，總比直接放棄好
                ready = [min(self._models, key=lambda m: self._cool_until.get(m, 0))]
            return ready[:MAX_MODELS_TO_TRY]

    def good(self, name: str) -> None:
        with self._lock:
            self._fails.pop(name, None)
            self._cool_until.pop(name, None)
            if name in self._models:  # 成功的移到最前面，下次先用它
                self._models.remove(name)
                self._models.insert(0, name)

    def bad(self, name: str, error: Optional[BaseException] = None) -> float:
        with self._lock:
            self._fails[name] = self._fails.get(name, 0) + 1
            wait = cooldown_seconds(error, self._fails[name])
            self._cool_until[name] = self._clock() + wait
            return wait


def build_caller(generate: Callable[[str, str], Optional[str]], pool: ModelPool, clock: Callable[[], float] = time.monotonic) -> LLM:
    """把「呼叫某個模型」的函式包成 LLM：依序試、記錄好壞、有總時間上限。"""

    def call(prompt: str) -> str:
        started = clock()
        names = pool.candidates()
        if not names:
            raise LLMError("找不到可用的 Gemini 模型")
        last_error: Optional[BaseException] = None
        for index, name in enumerate(names):
            if index and clock() - started > TOTAL_BUDGET_S:
                log.warning("已等超過 %d 秒，不再換下一個模型", TOTAL_BUDGET_S)
                break
            attempt = clock()
            try:
                text = generate(name, prompt)
            except Exception as error:
                last_error = error
                wait = pool.bad(name, error)
                log.warning("模型 %s 失敗（%.1f 秒），先躲 %d 秒：%s: %s", name, clock() - attempt, wait, type(error).__name__, error)
                continue
            if text:
                pool.good(name)
                return text
            wait = pool.bad(name, None)
            log.warning("模型 %s 回了空內容（%.1f 秒），先躲 %d 秒", name, clock() - attempt, wait)
        raise LLMError(f"AI 暫時連不上：{last_error}")

    return call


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

    def generate(name: str, prompt: str) -> Optional[str]:
        response = client.models.generate_content(model=name, contents=prompt, config=config)
        return getattr(response, "text", None)

    return build_caller(generate, ModelPool(lambda: _discover_models(client)))
