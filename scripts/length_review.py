"""Check explicit body length requirements without prescribing structure."""

import re
import unicodedata


_N = r"(?:\d{1,3}(?:,\d{3})+|\d{1,7}|[零〇一二两三四五六七八九十百千万]{1,12})"
_LIMIT = re.compile(
    rf"(?<![\d.])(?P<low>{_N})(?:字)?(?:至|到|[-~—–]+)(?P<high>{_N})字(?!节)"
    rf"|(?:至少|不[得能可要]?[少低]于|最少|≥|>=)(?:写)?(?P<min>{_N})字(?!节)"
    rf"|(?<![\d.])(?P<above>{_N})字以上"
    rf"|(?:不(?:得|能|可|要)?超(?:过|出)?|最多|至多|最长|不多于|不高于|≤|<=|上限(?:为|是|:)?)"
    rf"(?:写)?(?P<max>{_N})字(?!节)"
    rf"|(?<![\d.])(?P<below>{_N})字(?:以内|之内|内|以下|为上限|为限|封顶)"
    rf"|(?<!不)(?<!不得)(?<!不能)(?<!不可)(?<!不要)(?:少于|低于)(?P<under>{_N})字(?!节)"
)
_OTHER = (
    r"标题|题目|每段|每节|每条|每个|每句|每行|摘要|导语|引言|开头|结尾|"
    r"图注|字幕|署名"
)
_BODY = r"正文|全文|整篇|全篇|成稿|总字数|总篇幅"
_SCOPE = re.compile(
    rf"(?:(?P<local>{_OTHER})|(?P<source>原稿|原文|旧稿|素材|材料))(?:的?(?:{_BODY}))?|写一篇|{_BODY}"
)
_CLAUSE = re.compile(r"[,。;！!?？\n]")
_OUTPUT = re.compile(r"写(?:一?[篇则份条段个])?$|写成|写为|改成|改为|整理[成为]|(?:压缩?|精简|缩短)[至到为成]")


def _value(raw):
    if raw[0].isdigit():
        return int(raw.replace(",", ""))
    raw = raw.replace("两", "二").replace("〇", "零")
    if not re.search(r"[十百千万]", raw):
        return int(raw.translate(str.maketrans("零一二三四五六七八九", "0123456789")))
    large = total = digit = 0
    units = {"十": 10, "百": 100, "千": 1000}
    for char in raw:
        if char == "万":
            large = (total + digit or 1) * 10000
            total = digit = 0
        elif char in units:
            total += (digit or 1) * units[char]
            digit = 0
        else:
            digit = "零一二三四五六七八九".index(char)
    return large + total + digit


def requested_form(brief):
    """Route by the primary deliverable. The writer still sees the full brief."""
    form = r"(?:短讯|简讯|快讯|短文|摘要|短稿|简报)"
    size = r"(?:不超过|约|最多)?\s*[0-9零〇一二两三四五六七八九十百千万]+\s*字(?:以内|左右|以下)?的?"
    compact = rf"\s*(?:一篇|一则|一条|一份|一段|一个)?\s*(?:{size})?\s*{form}"
    brief = re.sub(
        r"(?:不要|不用|别|不是|不写|拒绝|不需要|无需|不必|不要再)(?:把[^，。！？；\n]{1,15}?)?"
        r"(?:改写成|改成|写成|写|给|只给|只写|做成)?(?:我)?"
        + compact + rf"(?:\s*{size})?", "", brief)
    if re.search(r"文章|长文|长篇|正文|深度评论|完整稿", brief):
        brief = re.sub(r"(?:另附|附上|附带|附赠|附|另加|另写|再写|再给|另给|并附|加上)"
                       + compact + rf"(?:\s*(?:[，,]\s*)?{size})?", "", brief)
    return brief


def _body_limits(brief):
    brief = requested_form(brief)
    text = re.sub(r"[ \t]", "", unicodedata.normalize("NFKC", brief))
    for match in _LIMIT.finditer(text):
        clauses = _CLAUSE.split(text[:match.start()])
        context = clauses[-1]
        if not context and len(clauses) > 1 and re.fullmatch(rf"小?(?:{_OTHER})", clauses[-2]):
            continue
        scopes = list(_SCOPE.finditer(context))
        if scopes:
            last = scopes[-1]
            # “把原稿压到200字以内” sets an output limit. The same action
            # applied to a title or abstract still limits only that part.
            if last["local"] or (last["source"] and not _OUTPUT.search(context, last.end())):
                continue
        if re.match(r"的?(?:小?标题|题目|摘要|导语|引言|图注|字幕)", text[match.end():]):
            continue
        if match["high"] and _value(match["high"]) < _value(match["low"]):
            continue
        yield match


def short_request(brief):
    """Route by the requested copy, never by the size of a headline or source."""
    brief = requested_form(unicodedata.normalize("NFKC", brief))
    limits = list(_body_limits(brief))
    ceilings = _ceilings(limits)
    if ceilings:
        return min(ceilings) <= 300
    if limits:
        return False
    # A plain target affects routing, but is not an enforceable maximum.
    compact = re.sub(r"[ \t]", "", brief)
    target = re.sub(rf"({_N}字)(?:左右)?(?=的|[，,。、\s]|$)", r"\1以内", compact)
    for match in _body_limits(target):
        if match["below"]:
            return _value(match["below"]) <= 300
    intent = re.sub(r"(?:根据|读完|结合|参考|这[条则篇份])(?:这[条则篇份])?(?:短讯|简讯|快讯|短文|摘要|短稿|简报)", "", brief)
    if re.search(r"(?:写|创作|整理|生成|给我|要)[^,。;!?\n]{0,20}(?:文章|长文|长篇|正文|深度评论|完整稿)", intent):
        intent = re.sub(rf"[,。;]\s*摘要\s*(?=控制|改成|写成|不超|最多|限|约|为|{_N}字)", "", intent)
    return bool(re.search(r"短讯|简讯|快讯|短文|短稿|摘要|简报", intent))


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


def _ceilings(limits):
    ceilings = []
    for match in limits:
        limit = match["high"] or match["max"] or match["below"] or match["under"]
        if limit:
            ceilings.append(_value(limit) - bool(match["under"]))
    return ceilings


def over_limit(brief, article):
    """Return feedback only for an explicit upper bound."""
    ceilings = _ceilings(_body_limits(brief))
    if ceilings:
        ceiling = min(ceilings)
        size = _body_size(article)
        if size > ceiling:
            return (f"正文约{size}字，委托最多允许{ceiling}字，需删减约{size - ceiling}字。"
                    "先删重复解释、铺垫和已经说过的结尾，再合并讲同一件事的句子。"
                    "保留关键事实、出处、适用条件和指定原话，读一遍删改后的衔接。")
    return ""


def length_issue(brief, article):
    """Return feedback for an explicit upper bound or a substantial shortfall."""
    return over_limit(brief, article) or shortfall(brief, article)
