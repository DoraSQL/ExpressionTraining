"""挑模型的順序：要避開免費方案不能用的 omni／preview，並且優先用又快的 flash-lite。"""

from backend.llm import rank_models

# 2026-12 實際列出的名稱（節錄）
REAL_NAMES = [
    "gemini-2.5-pro", "gemini-3-flash-preview", "gemini-3.1-flash-image", "gemini-3.1-flash-lite",
    "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.5-transcribe", "gemini-3.7-flash",
    "gemini-3.8-flash", "gemini-3.8-flash-tts", "gemini-4-argon", "gemini-flash-latest",
    "gemini-nano-banana-3", "gemini-omni-1.2-flash", "gemini-omni-flash-preview",
    "gemini-pro-latest", "gemini-robotics-er-2-preview",
]


def test_lite_comes_first_newest_first():
    ranked = rank_models(REAL_NAMES)
    assert ranked[:2] == ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]


def test_regular_flash_after_lite():
    ranked = rank_models(REAL_NAMES)
    assert ranked[2:5] == ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash"]


def test_unusable_models_are_skipped():
    ranked = rank_models(REAL_NAMES)
    for bad in ("omni", "preview", "tts", "image", "transcribe", "banana", "latest", "argon", "pro"):
        assert not any(bad in name for name in ranked), bad


def test_empty_list_is_fine():
    assert rank_models([]) == []
