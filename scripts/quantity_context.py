"""Surface changes to what a quantity counts. Findings are questions, not verdicts."""
import re
import unicodedata

_NUMBER = re.compile(
    r"(?<![\d.])(?:半|\d+(?:,\d{3})*(?:\.\d+)?|[零〇一二两三四五六七八九十百千万亿]+)"
    r"(?:个小时|个月|小时|个|名|件|次|台|张|本|笔|趟|组|份|分钟|秒|天|周|元|%|倍)"
)
_CLAUSE = re.compile(r"[^，。！？:;：；、\n]+")


def _contexts(text):
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r'[ \t*“”「」"]', "", text)
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text).replace(",", "，")
    for clause in _CLAUSE.findall(text):
        for m in _NUMBER.finditer(clause):
            value = m[0]
            if value.startswith(("一", "两", "二", "三", "四", "五", "六", "七", "八", "九")) and len(value) == 2:
                continue
            left = clause[max(0, m.start()-10):m.start()]
            right = clause[m.end():m.end()+10]
            yield value, left, right


def quantity_notes(source, article):
    anchors = {}
    for value, left, right in _contexts(source):
        anchors.setdefault(value, []).append((left, right))
    seen = set()
    for value, left, right in _contexts(article):
        originals = anchors.get(value)
        if not originals or (value, right[:4] or left[-4:]) in seen:
            continue
        # A new noun following the same classifier, or a changed verb attached
        # to a time interval. Preserve alternate wording for human judgment.
        if not right and not value.endswith(("小时", "分钟", "秒", "天", "倍", "%")):
            continue
        if any((right and tail and right[:2] == tail[:2])
               or (left and head and left[-2:] == head[-2:] and
                   (not right or not tail or value.endswith(("分钟", "小时", "秒", "天", "元"))))
               for head, tail in originals):
            continue
        snippet = left + value + right
        examples = "、".join(a + value + b for a, b in originals[:2])
        seen.add((value, right[:4] or left[-4:]))
        yield (f"核对“{snippet}”。原文写“{examples}”。这个数说的还是同一件事吗？"
               "看清数的是什么、哪个动作发生了变化，别把总数写成新增量或把不同单位当成一回事。")
