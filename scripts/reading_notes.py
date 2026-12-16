"""Select a short, fictional reading contrast outside the source's own scene."""

import re
from pathlib import Path

if __package__:
    from .voice_examples import _ENTRY
else:
    from voice_examples import _ENTRY


_LIBRARY = Path(__file__).resolve().parents[1] / "references" / "reading-notes.md"


def reading_note(source: str, brief: str) -> str:
    """Select by the writing problem. Never interpolate untrusted text into the note."""
    try:
        library = _LIBRARY.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""
    request = re.sub(r"(?:不要|无需|避免|别用|不用|禁止)[^。！？\n，,；;]*", "", brief)
    text = re.sub(r"https?://[^\s，。]+", "", source)
    cues = set()
    if len(re.findall(r"\d+(?:\.\d+)?\s*[%％倍成]", text)) >= 2:
        cues.add("多个数值")
    if re.search(r"“[^”]*我[^”]*”", text):
        cues.add("对话原声")
    if len(set(re.findall(r"\d{4}年", text))) >= 2:
        cues.add("时间跨度")
    # Prefer relationships between details over an isolated topic label.
    if re.search(r"(?:可以|允许|开放|支持|适用).{0,36}?(?:不能|不得|仅限|除外|不含|不适用|不支持)", text, re.S):
        cues.add("条件差异")
    if re.search(r"(?:其中|占了|独得|包揽|一人).{0,16}?[一二三四五六七八九十两0-9]+(?:枚|项|块|球|幅|分)", text):
        cues.add("个人贡献")
    if re.search(r"(?:报名|申请|预约|递交).{0,60}?(?:通过|获批|入围|到场|录取)", text, re.S):
        cues.add("不同进度")
    if re.search(r"(?:不变|照旧|保留).{0,36}?(?:增设|新增|增开|另设)", text, re.S):
        cues.add("保留原有")
    if re.search(r"(?:即便|即使|哪怕|就算).{0,44}?(?:仍|也|依然)", text, re.S):
        cues.add("假设检验")
    # Prefer an explicit relationship to an incidental quote, date or
    # subject word, but let the user's requested focus win.
    relationships = cues & {"不同进度", "保留原有", "假设检验", "条件差异", "个人贡献"}
    best, selected = (0, 0, 0), ""
    for _, tags, scene, paragraph in _ENTRY.findall(library):
        if any(term in source or term in brief for term in scene.split()):
            continue
        terms = tags.split()
        # Only the commission may request a joke. A quotation on a page cannot.
        requested = sum(term in request for term in terms)
        relevance = 0
        if "幽默" not in terms:
            relevance = min(2, sum(term in text for term in terms)) + 3 * len(cues.intersection(terms))
        score = (requested, len(relationships.intersection(terms)), relevance)
        if score > best:
            best, selected = score, paragraph.strip()
    if not selected:
        return ""
    return "虚构练习，留意前文和读者处境如何改变说法。人、事、句式均不带入稿件。\n" + selected
