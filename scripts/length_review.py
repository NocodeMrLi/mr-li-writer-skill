"""Check explicit body length requirements without prescribing structure."""

import re
import unicodedata


_N = r"(?:\d{1,3}(?:,\d{3})+|\d{1,7}|[零〇一二两三四五六七八九十百千万]{1,12})"
_LIMIT = re.compile(
    rf"(?<![\d.])(?P<low>{_N})(?:字)?(?:至|到|[-~—–]+)(?P<high>{_N})字(?!节)"
    rf"|(?:至少|不少于|不得少于|不低于|最少)(?:写)?(?P<min>{_N})字(?!节)"
    rf"|(?<![\d.])(?P<above>{_N})字以上"
    rf"|(?:不(?:得|能|可|要)?超(?:过|出)?|最多|至多|最长|不多于|不高于|上限(?:为|是|:)?)"
    rf"(?:写)?(?P<max>{_N})字(?!节)"
    rf"|(?<![\d.])(?P<below>{_N})字(?:以内|之内|内|以下|为上限|为限|封顶)"
    rf"|(?<!不)(?<!不得)(?<!不能)(?<!不可)(?<!不要)(?:少于|低于)(?P<under>{_N})字(?!节)"
)
_OTHER = (
    r"标题|题目|每段|每节|每条|每个|每句|每行|摘要|导语|引言|开头|结尾|"
    r"原稿|原文|旧稿|素材|材料|图注|字幕|署名"
)
_BODY = r"正文|全文|整篇|全篇|成稿|总字数|总篇幅"
_SCOPE = re.compile(rf"(?P<local>{_OTHER})(?:的?(?:{_BODY}))?|{_BODY}")
_CLAUSE = re.compile(r"[,。;！!?？\n]|改成|写成|写一篇")


def _value(raw):
    if raw[0].isdigit():
        return int(raw.replace(",", ""))
    large = total = digit = 0
    units = {"十": 10, "百": 100, "千": 1000}
    for char in raw.replace("两", "二").replace("〇", "零"):
        if char == "万":
            large = (total + digit or 1) * 10000
            total = digit = 0
        elif char in units:
            total += (digit or 1) * units[char]
            digit = 0
        else:
            digit = "零一二三四五六七八九".index(char)
    return large + total + digit


def _body_limits(brief):
    text = re.sub(r"[ \t]", "", unicodedata.normalize("NFKC", brief))
    for match in _LIMIT.finditer(text):
        context = _CLAUSE.split(text[:match.start()])[-1]
        scopes = list(_SCOPE.finditer(context))
        if scopes and scopes[-1]["local"]:
            continue
        if match["high"] and _value(match["high"]) < _value(match["low"]):
            continue
        yield match


def _body_size(article):
    body = re.sub(r"^#\s+[^\n]*", "", article.strip(), count=1)
    body = re.sub(r"\[([^\]]*)\]\([^)]+\)", r"\1", body)
    return len(re.sub(r"[\s#*_`>|]", "", body))


def shortfall(brief, article):
    """Return editorial feedback below 85% of an explicit lower bound."""
    for match in _body_limits(brief):
        lower = match["low"] or match["min"] or match["above"]
        if not lower:
            continue
        low = _value(lower)
        size = _body_size(article)
        if size * 100 >= low * 85:
            return ""
        return (f"正文约{size}字，委托下限为{low}字，还差约{low - size}字。"
                "回到材料和前稿，看看哪里删掉了读者理解这件事需要的细节或理由。"
                "只补有依据、能把事情讲清的内容。材料不够就保留短稿，别编经历或重复总结凑字。")
    return ""


def length_issue(brief, article):
    """Return feedback for an explicit upper bound or a substantial shortfall."""
    ceilings = []
    for match in _body_limits(brief):
        limit = match["high"] or match["max"] or match["below"] or match["under"]
        if limit:
            ceilings.append(_value(limit) - bool(match["under"]))
    if ceilings:
        ceiling = min(ceilings)
        size = _body_size(article)
        if size > ceiling:
            return (f"正文约{size}字，委托最多允许{ceiling}字，需删减约{size - ceiling}字。"
                    "先删重复解释、铺垫和已经说过的结尾，再合并讲同一件事的句子。"
                    "保留关键事实、出处、适用条件和指定原话，读一遍删改后的衔接。")
    return shortfall(brief, article)
