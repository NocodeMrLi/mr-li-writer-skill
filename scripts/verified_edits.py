"""Apply an editor's proposals atomically, without regenerating unchanged prose."""

from collections import Counter
import re

if __package__:
    from .newsroom import QUOTED_TEXT, has_heading_and_body, missing_article
else:
    from newsroom import QUOTED_TEXT, has_heading_and_body, missing_article


class AddedClaim(ValueError):
    """An edit introduces a number or quotation, possibly across a seam."""


_HEADING = re.compile(r"^[ \t]{0,3}(#{1,6})(?:[ \t]+|$)(.*)$", re.M)
# Compare equivalent counting units, never transliterate the copy or its quotations.
_COUNTING_FORMS = str.maketrans("歲時萬億個項張輛單臺筆點兩分鐘", "岁时万亿个项张辆单台笔点两分钟")
_UNIT = r"(?:百分点|工作日|分钟|小时|公里|千克|美元|个月|万元|亿元|[%％‰年月日天周岁时分秒元人次倍万亿个件项张辆箱单台笔份趟])"
_AMOUNT = re.compile(
    rf"[+−-]?(?:\d+(?:[,.]\d+)*(?:[ \t]*{_UNIT})?|"
    rf"[零〇一二两三四五六七八九十百千万亿]+(?:点[零一二三四五六七八九]+)?(?:{_UNIT}|(?<=[十百千万亿])))"
)
_EXTRA_QUOTED_TEXT = re.compile(r"^[ \t]*>.*$|‘[^’\n]+’|(?<![a-zA-Z])'[^'\n]+'", re.M)


def _claims(text):
    # 同一个 marks identity just like 同一. Keep real counts and quotes intact.
    # The relative date in "跟前一次相比" is not a new count of events.
    counted = text.translate(_COUNTING_FORMS)
    counted = re.sub(r"(?<=[跟和比与])(?:前|上|后|下)一次(?=[相一比，。]|$)", "那回", counted)
    counted = re.sub(r"同一[个张辆箱单台笔份趟]", "同一", counted)
    # An indefinite article introducing a thought does not assert a measured
    # quantity. Keep the check for enumerations, actual objects and quotations.
    counted = re.sub(r"(?<![零一二两三四五六七八九十百千万第每仅只])一个(?=(?:自然的|朴素的)?(?:疑问|想法|问题|理由)(?:是|随之而来)|例子[。，！？])", "", counted)
    values = Counter(_AMOUNT.findall(counted))
    values.update(QUOTED_TEXT.findall(text))
    values.update(_EXTRA_QUOTED_TEXT.findall(text))
    return values


def _excerpt(text):
    return repr(text if len(text) <= 70 else text[:45] + "…" + text[-24:])


def _line(text, offset):
    return text.count("\n", 0, offset) + 1


def apply_edits(article, edits, *, keep=()):
    """Return a candidate or raise ValueError for the entire batch.

    The original draft is the only baseline. Matching literal claims cannot
    establish attribution or meaning, which still need checking against sources.
    """
    if not isinstance(article, str) or not article.strip() or not isinstance(edits, list):
        raise ValueError("需要非空原稿和修改列表")
    if not isinstance(keep, (tuple, list)) or not all(
        isinstance(s, str) and s.strip() and s in article for s in keep
    ):
        raise ValueError("要保留的原话须来自原稿")

    quote_spans = [match.span() for pattern in (QUOTED_TEXT, _EXTRA_QUOTED_TEXT)
                   for match in pattern.finditer(article)]
    spans = []
    for index, edit in enumerate(edits, 1):
        if not isinstance(edit, dict):
            raise ValueError(f"第{index}处修改要有 old 和 new")
        old, new = edit.get("old"), edit.get("new")
        if not isinstance(old, str) or not old.strip() or not isinstance(new, str):
            raise ValueError(f"第{index}处请提供原稿片段和替换文字，删除用空字符串")
        # The host strips the file's terminating newline when loading a reply.
        # Accept that single difference at EOF only; still require uniqueness.
        if old.endswith("\n") and not new and old not in article:
            last_line = old.removesuffix("\n").removesuffix("\r")
            if last_line.strip() and article.endswith(last_line):
                old = last_line
        start = article.find(old)
        if start < 0:
            raise ValueError(f"第{index}处在原稿找不到 {_excerpt(old)}，请从初稿逐字复制 old")
        last = article.rfind(old)
        if start != last:
            raise ValueError(f"第{index}处在原稿多次出现 {_excerpt(old)}"
                             f"（首尾在第{_line(article, start)}、{_line(article, last)}行），请补足上下文")
        end = start + len(old)
        for left, right in quote_spans:
            if end <= left or right <= start or (start <= left and right <= end):
                continue
            # A replacement that straddles a quotation must preserve the
            # quoted part at the same edge, even if the rest is rewritten.
            if left < start and end < right:
                intact = new == old
            elif left < start:
                intact = new.startswith(article[start:right])
            else:
                intact = new.endswith(article[left:end])
            if not intact:
                error = AddedClaim if new.strip() else ValueError
                raise error(f"第{index}处（原稿第{_line(article, start)}行）会改写或截断引语，请保留或整处删除")
        # Removing the predicate through the terminator can accidentally
        # splice the beginning of one sentence to the next.
        if not new.strip() and re.search(r"[。！？]$", old) and not old.startswith(("\n", "\r")):
            prefix = article[:start].rstrip(" \t")
            if prefix and prefix[-1] not in "。！？\n”」』":
                if not prefix.endswith(("——", "，", "；")) or not re.match(r"[ \t]*(?:\r?\n|$)", article[end:]):
                    raise ValueError(f"第{index}处删到了句末却留下半句话，请把原句整句交回并写清主语和动作")
                if re.search(r"^(?:但|也|还)?(?:需|限|只限)|仅限|必须|不得|不含|除外|最多|至少|预约|凭票", old):
                    raise ValueError(f"第{index}处可能删掉适用条件，请保留限制并交回完整原句")
        added = _claims(new) - _claims(old)
        if added:
            conflicts = "、".join(_excerpt(item) for item in list(added)[:4])
            raise AddedClaim(f"第{index}处（原稿第{_line(article, start)}行）"
                             f"将 {_excerpt(old)} 改成 {_excerpt(new)}，新增数字或引语 {conflicts}。"
                             "即使别段提过也不能移入。请核对来源，原说法准确才保留，否则删去错误或多余的复述，别重复提交此改法")
        spans.append((start, end, new, index))

    parts = []
    cursor = 0
    previous = None
    for start, end, replacement, index in sorted(spans):
        if start < cursor:
            raise ValueError(f"第{index}处和第{previous}处在原稿第{_line(article, start)}行重叠"
                             f" {_excerpt(article[start:min(cursor, end)])}，请合并为一处")
        gap = article[cursor:start]
        if not replacement and re.match(r"[ \t]*(?:\r?\n|$)", article[end:]):
            # Remove only a seam introduced by this deletion. Do not reflow
            # untouched paragraphs, quoted speech or deliberate trailing dashes.
            seam = re.search(r"(?<=[一-鿿0-9])(?:——|，|；)$", gap)
            if (re.match(r"^#{1,6}\s", article[article.rfind("\n", 0, start) + 1:start])
                    and "\n" not in article[start:end]):
                gap = re.sub(r"(?:——|[，,：:；;、])$", "", gap)
            elif seam and article[end - 1] == "。" and "\n" not in article[start:end]:
                gap = gap[:seam.start()] + "。"
            elif gap.endswith("\n") and article.startswith(("\n", "\r\n"), end):
                gap = re.sub(r"(?:\r?\n)+$", "", gap)
        parts.extend((gap, replacement))
        cursor = end
        previous = index
    candidate = "".join([*parts, article[cursor:]])
    headings = _HEADING.findall(candidate)
    if ([level for level, _ in headings] != [level for level, _ in _HEADING.findall(article)]
            or any(not title.strip() for _, title in headings)
            or (has_heading_and_body(article.strip()) and not has_heading_and_body(candidate.strip()))
            or missing_article("", candidate, require_body=True)):
        raise ValueError("修改破坏了标题结构或正文")
    for s in keep:
        if candidate.count(s) < article.count(s):
            raise ValueError(f"修改丢失了指定原话，原稿第{_line(article, article.index(s))}行"
                             f"首次出现 {_excerpt(s)}，请逐处保留")
    added = _claims(candidate) - _claims(article)
    if added:
        item = next(iter(added))
        offset = candidate.find(item)
        if offset < 0:
            offset = candidate.translate(_COUNTING_FORMS).find(item)
        location = f"改后第{_line(candidate, offset)}行" if offset >= 0 else "改后"
        raise AddedClaim(f"拼接后数字或引语增加，{location}首次出现 {_excerpt(item)}，请连同相邻文字核对")
    return candidate


# Ignore ordinary outline markers. Keep decimal points, grouped digits and
# percentages together so 12 doesn't match 120, 1.2 or 12%.
_LIST_MARK = re.compile(r"^[ \t]*(?:\d+[.)][ \t]+|\d+、(?!\d)|\(\d+\)[ \t]*)", re.M)
_NUMBER = re.compile(
    r"(?:(?<![\d.])[-−])?(?:\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?:\.\d+)*(?:[ \t]*[%‰])?"
)
_QUOTATION = re.compile(r"""(?:“[^”]+”|「[^」]+」|『[^』]+』|"[^"\n]+"|‘[^’]+’|'[^'\n]+')""")
_SPEAKER = r"(?:说(?:道|过|了(?:一句)?)?|问(?:道|我)?|答(?:道)?|回答|表示|告诉我|写道|原话(?:是)?|提到|补充|回忆|坦言|喊(?:道)?|笑道)"
_LEAD = re.compile(rf"(?<!比如)(?<!例如)(?<!来说){_SPEAKER}[ \t]*[,:，：]?[ \t]*$")
_TURN = re.compile(r"\s*(?!(?:比如|例如|举例|书名|标题|题目)[:：])[一-鿿·]{1,15}[:：]\s*")
_ATTRIBUTION = re.compile(rf"^[ \t]*[，,]?[ \t]*[一-鿿·]{{1,15}}{_SPEAKER}(?=[，。！？：、,.!? \t]|$)")
_URL = re.compile(r"https?://[^\s<>()（）\[\]，。！？；、“”]+", re.I)


def _number_keys(text):
    import unicodedata
    # Article IDs, dates in paths and query parameters are not measurements.
    plain = unicodedata.normalize("NFKC", _URL.sub(" ", text)).replace("**", "")
    for token in _NUMBER.findall(_LIST_MARK.sub("", plain)):
        value = re.sub(r"[, \t]", "", token).replace("−", "-")
        if value.count(".") == 1:
            value = re.sub(r"(\.\d*?)0+(?=[%‰]?$)", r"\1", value)
            value = re.sub(r"\.(?=[%‰]?$)", "", value)
        yield value


# Verify a whole clock expression in place. Never add the converted hours
# to the set of numbers allowed in unrelated quantities or quotations.
_CLOCK_DIGITS = "零一二三四五六七八九十两"
_CLOCK_VALUES = {c: n for n, c in enumerate(_CLOCK_DIGITS[:11])}
_CLOCK_VALUES.update({"两": 2, "二十": 20})
_CLOCK_VALUES.update({prefix + _CLOCK_DIGITS[n]: base + n
                      for prefix, base, limit in (("十", 10, 9), ("二十", 20, 3))
                      for n in range(1, limit + 1)})
_HOUR = rf"(?:(上午|早上|下午|晚上)[ \t]*)?([01]?\d|2[0-3]|[{_CLOCK_DIGITS}]{{1,3}})"
_CLOCK = re.compile(
    rf"(?<![\d.+−负{_CLOCK_DIGITS}-])(?<!\d[:：]){_HOUR}"
    rf"(?:(?:[ \t]*(?:点|[:：]00))?[ \t]*(?:到|至|[-—])[ \t]*{_HOUR})?"
    rf"[ \t]*(?:点|[:：]00)(?![ \t]*(?:[\d.:：半分刻{_CLOCK_DIGITS}]|积分|券|数|经验|奖励))"
)


def _clock_value(match):
    period, start, second, end = match.groups()
    # Never retry the numeric part of an expression without its period.
    if not period and match.string[:match.start()].rstrip().endswith(("早上", "上午", "下午", "晚上")):
        return None

    def hour(label, token):
        value = int(token) if token.isdecimal() else _CLOCK_VALUES.get(token)
        if not label:
            return value
        if value is None or not 1 <= value <= 11:
            return None
        return value + (12 if label in ("下午", "晚上") else 0)

    left = hour(period, start)
    if left is None:
        return None
    if not end:
        # A bare “八点” might refer to points rather than a time.
        return left if period or match[0].endswith("00") else None
    right = hour(second or period, end)
    return (left, right) if right is not None and left < right else None


def _clock_view(text, evidence):
    if "点" not in text and ":00" not in text and "：00" not in text:
        return text
    times = {_clock_value(m) for m in _CLOCK.finditer(_URL.sub(" ", evidence))}
    times.discard(None)
    if not times:
        return text
    return _CLOCK.sub(lambda m: "时刻" if _clock_value(m) in times else m[0], text)


_ISO_DAY = re.compile(r"(?<![a-zA-Z0-9_-])\d{4}-\d\d-\d\d(?![\d-])")
_PRINTED_DAY = re.compile(
    r"(?<![\d.])(?:(\d{4})[ \t]*年[ \t]*)?(\d{1,2})[ \t]*月[ \t]*(\d{1,2})[ \t]*"
    r"(?:日(?!元|币)|号(?!线|楼|球员|车|房|桌|门|机|选手|站|窗口|柜台))"
)


def _calendar_view(text, evidence):
    """Compare a rendered date to one whole ISO date, never to a pool of digits."""
    from datetime import date

    dates = set()
    for match in _ISO_DAY.finditer(_URL.sub(" ", evidence)):
        try:
            dates.add(date.fromisoformat(match[0]))
        except ValueError:
            continue
    if not dates:
        return text

    def render(match):
        year, month, day = match.groups()
        if not year and re.search(r"\d+[ \t]*年[ \t]*$", text[:match.start()]):
            return match[0]
        if any((not year or int(year) == d.year) and int(month) == d.month and int(day) == d.day for d in dates):
            return "日期"
        return match[0]

    return _PRINTED_DAY.sub(render, text)


_DURATION = {"秒": 1, "分钟": 60, "小时": 3600}
_AMOUNT_TEXT = r"(?:[0-9]{1,3}(?:,[0-9]{3}){1,4}|[0-9]{1,15})(?:\.[0-9]{1,9})?"
_DURATION_TEXT = rf"(?<![.0-9,+−负-])({_AMOUNT_TEXT})[ \t]*(秒|分钟|小时)(?!钟|候|[0-9])"
_PART = re.compile(_DURATION_TEXT + r"(?![ \t]*[0-9半零一二三四五六七八九十两])")
_EQUIVALENCE = re.compile(
    _DURATION_TEXT + r"[ \t]*[，,（(]?[ \t]*(?:即|相当于|也就是|等于|折合|=)[ \t]*" + _DURATION_TEXT
    + r"(?![ \t]*[0-9半零一二三四五六七八九十两])"
)


def _verification_text(text, evidence):
    """Verify an explicit duration conversion, never credit its value elsewhere."""
    if not _EQUIVALENCE.search(text):
        return text
    from fractions import Fraction

    def quantity(amount):
        return Fraction(amount.replace(",", ""))

    def standalone(match):
        return not match.string[:match.start()].rstrip().endswith(tuple(_DURATION))

    trusted = {(quantity(m[1]), m[2]) for m in _PART.finditer(_URL.sub(" ", evidence)) if standalone(m)}

    def check(match):
        n, unit, other, target = match.groups()
        if unit == target or not standalone(match) or (quantity(n), unit) not in trusted:
            return match[0]
        if quantity(n) * _DURATION[unit] != quantity(other) * _DURATION[target]:
            raise ValueError("时长换算的数字和原数不等，请核对单位和算式")
        # Only omit the verified occurrence in this temporary view. Keep
        # checking the source number, all other numbers and the actual quotes.
        return match[0][:match.start(3) - match.start()] + target

    return _EQUIVALENCE.sub(check, _URL.sub(" ", text))


def _speech_key(text):
    return re.sub(r"\s+", "", text).rstrip("。.")


def _speech_lines(text):
    # A soft line break within quoted speech does not start another turn.
    joined = _QUOTATION.sub(lambda m: m[0].replace("\r", "").replace("\n", ""), text.replace("**", ""))
    return [line for line in joined.splitlines() if line.strip()]


def _source_speech(text):
    # Match whole utterances, including unquoted transcript turns. Substring
    # matches can silently turn a refusal into consent by losing one character.
    for line in _speech_lines(text):
        for match in _QUOTATION.finditer(line):
            yield _speech_key(match.group()[1:-1])
        yield _speech_key(line)
        turn = re.match(r"^[^:：]{1,32}[:：](.+)$", line)
        if turn:
            yield _speech_key(turn[1])


def _speech_keys(text, *, attributed_only=False):
    lines = _speech_lines(text)
    for i, line in enumerate(lines):
        for match in _QUOTATION.finditer(line):
            before, after = line[:match.start()], line[match.end():].strip()
            at_boundary = not before.strip() or before.rstrip()[-1] in "。，！？：；,:!?"
            complete = match[0][-2] in "。！？!?"
            lead = before
            if not before.strip(" \t>") and i and lines[i - 1].rstrip().endswith(("：", ":", "，", ",")):
                lead = lines[i - 1]
            tail = after or (lines[i + 1] if i + 1 < len(lines) else "")
            attributed = (_LEAD.search(lead) or (complete and _TURN.fullmatch(lead))
                          or ((at_boundary or complete) and _ATTRIBUTION.match(tail)))
            # Standalone quotations need checking during revisions. Quoted
            # terms and headings alone do not establish a speaker in a draft.
            if not attributed and (attributed_only or before.strip() or
                                   (after and after[0] not in "，,。！？!?")):
                continue
            yield _speech_key(match[0][1:-1])


def unsupported_attributed_quote(source, article):
    """Return the first attributed utterance absent from the source, if any."""
    evidence = set(_source_speech(source))
    return next((q for q in _speech_keys(article, attributed_only=True) if q and q not in evidence), "")


class UnsupportedSpeech(ValueError):
    """An added direct quotation is not attested by the source."""


# Only compare conflicting meanings. Wording within one group is interchangeable.
_MODAL_GROUPS = (("可以",), ("必须",), ("不得", "不可以", "禁止"), ("无需", "不必"))
_CONFLICTS = {word: tuple(other for group in _MODAL_GROUPS if group != words for other in group)
              for words in _MODAL_GROUPS for word in words}
_CONFLICTS.update({"至少": ("最多", ""), "最多": ("至少", ""), "预计": ("",), "尚未": ("",)})
_QUALIFIER = re.compile("|".join(_CONFLICTS))


def _statements(text):
    # Keep subjects and conditions attached. Splitting at commas could let
    # an exception for one group authorize a change for another.
    for line in re.split(r"[。！？；\n]", text):
        line = re.sub(r"^#{1,6}\s+", "", line.strip())
        if line:
            yield re.sub(r"[ \t]+", "", line.replace("**", ""))


def check_commitments(source, original, result):
    """Catch a changed qualifier in an otherwise identical statement.

    A working draft is a comparison point only. It cannot supply evidence
    for an added number or quote, including during final shortening.
    """
    if original == result or not (_QUALIFIER.search(original) or _QUALIFIER.search(source)):
        return
    # Commissioned work may have no trusted original. Check the actual
    # material too, but always allow a correction quoted from that material.
    before = dict.fromkeys(_statements(original))
    before.update(dict.fromkeys(_statements(source)))
    added = set(_statements(result)).difference(before)
    if not added:
        return
    # A replacement changes at most the length of one qualifier. Avoid
    # rebuilding a long source paragraph for every match in a short summary.
    longest = max(map(len, added)) + max(map(len, _CONFLICTS))
    for sentence in before:
        if len(sentence) > longest:
            continue
        for match in _QUALIFIER.finditer(sentence):
            old = match[0]
            for new in _CONFLICTS[old]:
                changed = sentence[:match.start()] + new + sentence[match.end():]
                if changed in added:
                    action = f"把“{old}”改成“{new}”" if new else f"删掉“{old}”"
                    raise ValueError(f"{_excerpt(sentence)} 中{action}会改变原意，请保留原说法或核对材料中的完整原句")


def verify_revision(source, original, result, keep=()):
    """Check changes after whole-draft revision, including any final deletions.

    This backstop cannot establish attribution, validate calculations or catch
    unsupported content already present in the draft. Editorial review still applies.
    """
    if any(result.count(s) < original.count(s) for s in keep):
        raise ValueError("核对后丢失指定原话")
    check_commitments(source, original, result)
    known = set(_number_keys(original)) | set(_number_keys(source))
    evidence_text = source + "\n" + original
    view = _calendar_view(_verification_text(result, evidence_text), evidence_text)
    for number in _number_keys(_clock_view(view, evidence_text)):
        if number not in known:
            raise ValueError(f"定稿出现材料和待核稿中没有的数字 {_excerpt(number)}，请核实")
    prior = set(_speech_keys(original))
    evidence = set(_source_speech(source))
    for quote in _speech_keys(result):
        if quote and quote not in prior and quote not in evidence:
            raise UnsupportedSpeech(f"定稿新增的直接引语无法从原材料核实 {_excerpt(quote)}")
    return result
