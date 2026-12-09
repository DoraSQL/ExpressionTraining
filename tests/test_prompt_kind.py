"""三個會輸出眉批的提示詞，都必須要求 AI 回 kind，並說明 good／fix 的意思。

三句話的提示詞曾經漏掉 kind，結果稱讚的眉批全被預設成 fix（畫成紅色）。
"""
import pytest

from backend import content

PROMPTS = {
    "reply": "REPLY_PROMPT",
    "three": "THREE_PROMPT",
    "sowhat": "SOWHAT_PROMPT",
}


@pytest.mark.parametrize("name", list(PROMPTS))
def test_prompt_asks_for_kind_and_explains_it(name):
    prompt = getattr(content, PROMPTS[name])
    assert '"kind": "good 或 fix"' in prompt
    assert "就一定要標 good" in prompt
