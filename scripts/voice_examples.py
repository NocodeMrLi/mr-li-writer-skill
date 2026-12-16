"""Retrieve short, fictional illustrations from the same Markdown a host can read."""

from pathlib import Path
import re


_LIBRARY = Path(__file__).resolve().parents[1] / "references" / "voice-examples.md"
_ENTRY = re.compile(
    r"^## ([^\n]+)\n\n适用词[ 　]+([^\n]+)\n场景词[ 　]+([^\n]+)\n\n(.+?)(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)


def select_examples(task: str) -> str:
    """Prefer the commission to its source. Return nothing on a miss or absent library."""
    if not task.strip():
        return ""
    try:
        library = _LIBRARY.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""
    brief, _, source = task.partition("以下网页只作资料")
    brief = re.sub(r"(?:不要|无需|避免|别用|不用|禁止)[^。！？\n，,；;]*", "", brief)
    candidates, secondary = [], []
    for _, tags, scene, body in _ENTRY.findall(library):
        if any(term in task for term in scene.split()):
            continue
        # A request to use a news link describes the input, not the genre.
        matches = {tag for tag in tags.split() if tag in brief}
        matches.difference_update({"新闻", "报道"})
        if matches:
            candidates.append((len(matches), body.strip()))
        elif source and not re.search(r"不要|无需|避免|别用|不用|禁止", task.partition("以下网页只作资料")[0]):
            signals = {tag for tag in tags.split() if tag in source}
            if len(signals) >= 2:
                secondary.append((len(signals), body.strip()))
    if not candidates:
        if not secondary:
            return ""
        candidates = [max(secondary, key=lambda pair: pair[0])]
    candidates.sort(key=lambda item: item[0], reverse=True)
    pieces = [body for _, body in candidates[:2]]
    return "虚构语感练习。只体会意思怎么接，人物、事实、措辞和写法都不搬进本篇。\n\n" + "\n\n".join(pieces)
