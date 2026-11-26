"""批改邏輯：接話練習、長話短說、三句話說清楚、補一句所以呢。

每個函式都收一個 llm 參數：
- llm 是函式：請 AI 批改，回傳 mode="ai" 的結果（有分數）。
- llm 是 None：示範模式，回傳 mode="demo" 的結果（沒有分數，只有參考講法）。
- AI 出錯：退回示範內容，並標記 ai_failed=True，讓畫面誠實告知。
"""

from __future__ import annotations

import re
from typing import Optional

from .content import (
    REPLY_PROMPT,
    SCENES,
    STORIES,
    SOWHAT_PARTS,
    SOWHAT_PROMPT,
    SOWHAT_TOPIC_PROMPT,
    SOWHAT_TOPICS,
    STORY_PROMPT,
    SUMMARY_LIMIT,
    SUMMARY_PROMPT,
    THREE_PARTS,
    THREE_PROMPT,
    THREE_TOPIC_PROMPT,
    THREE_TOPICS,
)
from .llm import LLM, LLMError, parse_json

SUMMARY_PASS_SCORE = 70
THREE_PASS_SCORE = 70       # 三句話的平均分
THREE_PART_PASS_SCORE = 60  # 每一句至少要到幾分，才算「這一句做到了」
SOWHAT_PASS_SCORE = 70       # 補一句所以呢的平均分
SOWHAT_PART_PASS_SCORE = 60  # 兩項分數各自至少要到幾分
SOWHAT_MAX_CHARS = 80        # AI 示範的那一句最多幾字
_SCENES_BY_ID = {scene["id"]: scene for scene in SCENES}
_SOWHAT_BY_ID = {topic["id"]: topic for topic in SOWHAT_TOPICS}
_STORIES_BY_ID = {story["id"]: story for story in STORIES}
_TOPICS_BY_ID = {topic["id"]: topic for topic in THREE_TOPICS}


class NotFound(LookupError):
    pass


def count_chars(text: str) -> int:
    """算字數：空白和換行不算，標點算。跟稿紙上一格一字的算法一致。"""
    return len(re.sub(r"\s", "", text or ""))


def get_scene(scene_id: int) -> dict:
    try:
        return _SCENES_BY_ID[scene_id]
    except KeyError:
        raise NotFound(f"沒有第 {scene_id} 題") from None


def get_story(story_id: int) -> dict:
    try:
        return _STORIES_BY_ID[story_id]
    except KeyError:
        raise NotFound(f"沒有第 {story_id} 篇題目") from None


def public_scenes() -> list[dict]:
    """給首頁和練習頁用的題目資料（不含參考答案）。"""
    return [
        {
            "id": scene["id"],
            "who": scene["who"],
            "where": scene["where"],
            "skill": scene["skill"],
            "pass_score": scene["pass_score"],
            "total_rounds": len(scene["rounds"]),
            "first_line": scene["rounds"][0]["line"],
            "first_hint": scene["rounds"][0]["hint"],
        }
        for scene in SCENES
    ]


def public_story(story: dict) -> dict:
    return {
        "id": story.get("id"),
        "title": story["title"],
        "content": story["content"],
        "length": count_chars(story["content"]),
        "points": story.get("points", []),
    }


def _score(value) -> int:
    """把 AI 給的分數整理成 0 到 100 的整數；看不懂就當 0 分。"""
    try:
        return max(0, min(100, round(float(value))))
    except (TypeError, ValueError):
        return 0


def _text(value, limit: int = 400) -> str:
    return str(value).strip()[:limit] if isinstance(value, (str, int, float)) else ""


def _quoted_items(items, source: str, note_key: str, max_items: int) -> list[dict]:
    """只留下 quote 真的出現在學員文字裡的項目，免得紅筆畫在不存在的字上。"""
    kept: list[dict] = []
    if not isinstance(items, list):
        return kept
    for item in items:
        if not isinstance(item, dict):
            continue
        quote = _text(item.get("quote"), 40)
        note = _text(item.get(note_key), 120)
        if not quote or not note or quote not in source:
            continue
        if any(quote in other["quote"] or other["quote"] in quote for other in kept):
            continue
        entry = {"quote": quote, note_key: note}
        if "kind" in item:
            entry["kind"] = "good" if item.get("kind") == "good" else "fix"
        kept.append(entry)
        if len(kept) >= max_items:
            break
    return kept


# ---------------------------------------------------------------- 接話練習

def _demo_reply(scene: dict, round_num: int, ai_failed: bool = False) -> dict:
    rounds = scene["rounds"]
    current = rounds[round_num - 1]
    is_last = round_num >= len(rounds)
    return {
        "mode": "demo",
        "ai_failed": ai_failed,
        "passed": None,
        "is_last": is_last,
        "reaction": current["reaction"],
        "reference": current["reference"],
        "why": current["why"],
        "next_line": "" if is_last else rounds[round_num]["line"],
        "next_hint": "" if is_last else rounds[round_num]["hint"],
    }


def evaluate_reply(
    scene_id: int,
    round_num: int,
    line: str,
    reply: str,
    history: Optional[list[dict]] = None,
    llm: Optional[LLM] = None,
) -> dict:
    scene = get_scene(scene_id)
    total = len(scene["rounds"])
    if not 1 <= round_num <= total:
        raise NotFound(f"這一題沒有第 {round_num} 回合")
    if llm is None:
        return _demo_reply(scene, round_num)

    is_last = round_num >= total
    past = "\n".join(f"對方：{h.get('line', '')}\n學員：{h.get('reply', '')}" for h in (history or []))
    prompt = REPLY_PROMPT.format(
        who=scene["who"],
        where=scene["where"],
        skill=scene["skill"],
        round_num=round_num,
        total_rounds=total,
        history=past or "（這是第一回合）",
        line=line,
        reply=reply,
        next_line_rule=(
            "對話在這裡結束，請寫對方最後一句收尾的話，約 30 字"
            if is_last
            else "假設學員講得不錯，對方接下來會說的話，要把話題推進一步，40 到 70 字"
        ),
        next_hint_rule="留空字串" if is_last else "給學員下一回合的提示，約 40 字，不要直接給答案",
    )
    try:
        data = parse_json(llm(prompt))
    except LLMError:
        return _demo_reply(scene, round_num, ai_failed=True)

    scores = {key: _score(data.get(key)) for key in ("empathy", "clarity", "tact")}
    overall = round(sum(scores.values()) / 3)
    passed = overall >= scene["pass_score"]
    fallback = scene["rounds"][round_num] if not is_last else None
    return {
        "mode": "ai",
        "ai_failed": False,
        "scores": {**scores, "overall": overall},
        "pass_score": scene["pass_score"],
        "passed": passed,
        "is_last": is_last,
        "comment": _text(data.get("comment")),
        "annotations": _quoted_items(data.get("annotations"), reply, "note", 3),
        "reaction": _text(data.get("reaction")),
        "reference": _text(data.get("reference")) or scene["rounds"][round_num - 1]["reference"],
        "why": _text(data.get("why")),
        "next_line": "" if is_last else (_text(data.get("next_line")) or fallback["line"]),
        "next_hint": "" if is_last else (_text(data.get("next_hint")) or fallback["hint"]),
        "closing": _text(data.get("next_line")) if is_last else "",
    }


# ---------------------------------------------------------------- 長話短說

def evaluate_summary(
    summary: str,
    story_id: Optional[int] = None,
    story_text: Optional[str] = None,
    llm: Optional[LLM] = None,
) -> dict:
    """story_id 是離線題目；story_text 是 AI 出的新題目（沒有預存的參考答案）。"""
    known = get_story(story_id) if story_id is not None else None
    text = known["content"] if known else (story_text or "").strip()
    if not text:
        raise NotFound("沒有題目內容")

    count = count_chars(summary)
    base = {
        "count": count,
        "limit": SUMMARY_LIMIT,
        "within_limit": count <= SUMMARY_LIMIT,
        "over_by": max(0, count - SUMMARY_LIMIT),
    }

    def demo(ai_failed: bool = False) -> dict:
        return {
            **base,
            "mode": "demo",
            "ai_failed": ai_failed,
            "passed": None,
            "reference": known["reference"] if known else "",
            "points": known["points"] if known else [],
        }

    if llm is None:
        return demo()
    prompt = SUMMARY_PROMPT.format(limit=SUMMARY_LIMIT, story=text, count=count, summary=summary)
    try:
        data = parse_json(llm(prompt))
    except LLMError:
        return demo(ai_failed=True)

    focus, concise = _score(data.get("focus")), _score(data.get("concise"))
    overall = round((focus + concise) / 2)
    reference = _text(data.get("reference"), 300)
    if not reference or count_chars(reference) > SUMMARY_LIMIT:
        # AI 的示範自己超過字數就不能當示範；有預存答案就用預存的
        reference = known["reference"] if known else ""
    return {
        **base,
        "mode": "ai",
        "ai_failed": False,
        "scores": {"focus": focus, "concise": concise, "overall": overall},
        "pass_score": SUMMARY_PASS_SCORE,
        "passed": base["within_limit"] and overall >= SUMMARY_PASS_SCORE,
        "comment": _text(data.get("comment")),
        "wordy": _quoted_items(data.get("wordy"), summary, "suggestion", 4),
        "reference": reference,
        "tip": _text(data.get("tip"), 60),
        "points": known["points"] if known else [],
    }


# ---------------------------------------------------------------- 三句話說清楚

def count_sentences(text: str) -> int:
    """算有幾句：句號、問號、驚嘆號、分號都算斷句；逗號不算。
    只有標點或引號的片段（例如「好。」後面那個」）不算一句。"""
    pieces = re.split(r"[。！？!?；;]+", text or "")
    return sum(1 for piece in pieces if re.search(r"\w", piece))


def get_topic(topic_id: int) -> dict:
    try:
        return _TOPICS_BY_ID[topic_id]
    except KeyError:
        raise NotFound(f"沒有第 {topic_id} 題") from None


def public_topic(topic: dict) -> dict:
    """給畫面用的題目（不含參考答案）。"""
    return {
        "id": topic.get("id"),
        "title": topic["title"],
        "to": topic["to"],
        "content": topic["content"],
        "length": count_chars(topic["content"]),
    }


def _clean_reference(value) -> Optional[dict]:
    """AI 的示範必須是三格、每格剛好一句；不然不能當示範。"""
    if not isinstance(value, dict):
        return None
    cleaned = {}
    for part in THREE_PARTS:
        text = _text(value.get(part["key"]), 120)
        if count_sentences(text) != 1:
            return None
        cleaned[part["key"]] = text
    return cleaned


def evaluate_three(
    what: str,
    why: str,
    ask: str,
    topic_id: Optional[int] = None,
    topic_text: Optional[str] = None,
    topic_to: Optional[str] = None,
    llm: Optional[LLM] = None,
) -> dict:
    """topic_id 是離線題目；topic_text / topic_to 是 AI 出的新題目（沒有預存的參考答案）。

    「每一格剛好一句」是程式數出來的，示範模式也照常檢查；
    內容好不好（有沒有講到重點）才交給 AI。
    """
    known = get_topic(topic_id) if topic_id is not None else None
    content = known["content"] if known else (topic_text or "").strip()
    if not content:
        raise NotFound("沒有題目內容")
    to = known["to"] if known else (topic_to or "").strip() or "對方"

    written = {"what": what, "why": why, "ask": ask}
    parts = []
    for part in THREE_PARTS:
        text = written[part["key"]].strip()
        sentences = count_sentences(text)
        parts.append({
            "key": part["key"], "label": part["label"], "text": text,
            "sentences": sentences, "single": sentences == 1,
        })
    base = {"parts": parts, "all_single": all(p["single"] for p in parts)}
    fallback_reference = dict(known["reference"]) if known else None

    def demo(ai_failed: bool = False) -> dict:
        return {**base, "mode": "demo", "ai_failed": ai_failed, "passed": None, "reference": fallback_reference}

    if llm is None:
        return demo()
    prompt = THREE_PROMPT.format(content=content, to=to, what=parts[0]["text"], why=parts[1]["text"], ask=parts[2]["text"])
    try:
        data = parse_json(llm(prompt))
    except LLMError:
        return demo(ai_failed=True)

    scores = {}
    for part in parts:
        item = data.get(part["key"])
        item = item if isinstance(item, dict) else {}
        score = _score(item.get("score"))
        scores[part["key"]] = score
        part["score"] = score
        part["note"] = _text(item.get("note"), 120)
        part["ok"] = part["single"] and score >= THREE_PART_PASS_SCORE
    overall = round(sum(scores.values()) / 3)

    by_key = {p["key"]: p["text"] for p in parts}
    annotations: list[dict] = []
    for item in data.get("annotations") if isinstance(data.get("annotations"), list) else []:
        if not isinstance(item, dict):
            continue
        part_key, quote, note = item.get("part"), _text(item.get("quote"), 40), _text(item.get("note"), 120)
        if part_key not in by_key or not quote or not note or quote not in by_key[part_key]:
            continue
        if any(a["part"] == part_key and (quote in a["quote"] or a["quote"] in quote) for a in annotations):
            continue
        annotations.append({"part": part_key, "quote": quote, "note": note,
                            "kind": "good" if item.get("kind") == "good" else "fix"})
        if len(annotations) >= 3:
            break

    return {
        **base,
        "mode": "ai",
        "ai_failed": False,
        "scores": {**scores, "overall": overall},
        "pass_score": THREE_PASS_SCORE,
        "part_pass_score": THREE_PART_PASS_SCORE,
        "passed": base["all_single"] and all(p["ok"] for p in parts) and overall >= THREE_PASS_SCORE,
        "comment": _text(data.get("comment")),
        "annotations": annotations,
        "reference": _clean_reference(data.get("reference")) or fallback_reference,
        "tip": _text(data.get("tip"), 60),
    }


def next_topic(current_id: Optional[int] = None, llm: Optional[LLM] = None) -> dict:
    """換一題。有 AI 就請它寫新的；沒有或失敗，就輪到下一題離線題目。"""
    if llm is not None:
        try:
            data = parse_json(llm(THREE_TOPIC_PROMPT))
            title, to, content = _text(data.get("title"), 30), _text(data.get("to"), 20), _text(data.get("content"), 400)
            if title and to and count_chars(content) >= 60:
                return {**public_topic({"title": title, "to": to, "content": content}), "source": "ai"}
        except LLMError:
            pass
    ids = [topic["id"] for topic in THREE_TOPICS]
    index = (ids.index(current_id) + 1) % len(ids) if current_id in ids else 0
    return {**public_topic(THREE_TOPICS[index]), "source": "offline"}


# ---------------------------------------------------------------- 補一句所以呢

def get_sowhat_topic(topic_id: int) -> dict:
    try:
        return _SOWHAT_BY_ID[topic_id]
    except KeyError:
        raise NotFound(f"沒有第 {topic_id} 題") from None


def public_sowhat_topic(topic: dict) -> dict:
    """給畫面用的題目（不含參考答案）。"""
    return {
        "id": topic.get("id"),
        "title": topic["title"],
        "to": topic["to"],
        "content": topic["content"],
        "length": count_chars(topic["content"]),
    }


def _clean_sowhat_reference(value) -> Optional[str]:
    """AI 的示範必須是剛好一句、而且夠短；不然不能當示範。"""
    text = _text(value, 200)
    if count_sentences(text) != 1 or count_chars(text) > SOWHAT_MAX_CHARS:
        return None
    return text


def evaluate_sowhat(
    answer: str,
    topic_id: Optional[int] = None,
    topic_text: Optional[str] = None,
    topic_to: Optional[str] = None,
    llm: Optional[LLM] = None,
) -> dict:
    """topic_id 是離線題目；topic_text / topic_to 是 AI 出的新題目（沒有預存的參考答案）。

    「剛好一句」是程式數出來的，示範模式也照常檢查；
    有沒有講出重點、對方知不知道怎麼辦，才交給 AI。
    """
    known = get_sowhat_topic(topic_id) if topic_id is not None else None
    content = known["content"] if known else (topic_text or "").strip()
    if not content:
        raise NotFound("沒有題目內容")
    to = known["to"] if known else (topic_to or "").strip() or "對方"

    text = (answer or "").strip()
    sentences = count_sentences(text)
    base = {"text": text, "sentences": sentences, "single": sentences == 1}
    fallback_reference = known["reference"] if known else None

    def demo(ai_failed: bool = False) -> dict:
        return {**base, "mode": "demo", "ai_failed": ai_failed, "passed": None, "reference": fallback_reference}

    if llm is None:
        return demo()
    prompt = SOWHAT_PROMPT.format(content=content, to=to, answer=text)
    try:
        data = parse_json(llm(prompt))
    except LLMError:
        return demo(ai_failed=True)

    scores, notes = {}, {}
    for part in SOWHAT_PARTS:
        item = data.get(part["key"])
        item = item if isinstance(item, dict) else {}
        scores[part["key"]] = _score(item.get("score"))
        notes[part["key"]] = _text(item.get("note"), 120)
    overall = round(sum(scores.values()) / len(scores))

    annotations = _quoted_items(data.get("annotations"), text, "note", 3)
    for item in annotations:
        item.setdefault("kind", "fix")

    return {
        **base,
        "mode": "ai",
        "ai_failed": False,
        "scores": {**scores, "overall": overall},
        "notes": notes,
        "pass_score": SOWHAT_PASS_SCORE,
        "part_pass_score": SOWHAT_PART_PASS_SCORE,
        "passed": base["single"]
        and all(score >= SOWHAT_PART_PASS_SCORE for score in scores.values())
        and overall >= SOWHAT_PASS_SCORE,
        "comment": _text(data.get("comment")),
        "annotations": annotations,
        "reference": _clean_sowhat_reference(data.get("reference")) or fallback_reference,
        "tip": _text(data.get("tip"), 60),
    }


def next_sowhat_topic(current_id: Optional[int] = None, llm: Optional[LLM] = None) -> dict:
    """換一題。有 AI 就請它寫新的；沒有或失敗，就輪到下一題離線題目。"""
    if llm is not None:
        try:
            data = parse_json(llm(SOWHAT_TOPIC_PROMPT))
            title, to, content = _text(data.get("title"), 30), _text(data.get("to"), 20), _text(data.get("content"), 300)
            if title and to and count_chars(content) >= 50:
                return {**public_sowhat_topic({"title": title, "to": to, "content": content}), "source": "ai"}
        except LLMError:
            pass
    ids = [topic["id"] for topic in SOWHAT_TOPICS]
    index = (ids.index(current_id) + 1) % len(ids) if current_id in ids else 0
    return {**public_sowhat_topic(SOWHAT_TOPICS[index]), "source": "offline"}


def next_story(current_id: Optional[int] = None, llm: Optional[LLM] = None) -> dict:
    """換一題。有 AI 就請它寫新的；沒有或失敗，就輪到下一篇離線題目。"""
    if llm is not None:
        try:
            data = parse_json(llm(STORY_PROMPT))
            title, content = _text(data.get("title"), 30), _text(data.get("content"), 800)
            if title and count_chars(content) >= 150:
                return {**public_story({"title": title, "content": content}), "source": "ai"}
        except LLMError:
            pass
    ids = [story["id"] for story in STORIES]
    index = (ids.index(current_id) + 1) % len(ids) if current_id in ids else 0
    return {**public_story(STORIES[index]), "source": "offline"}
