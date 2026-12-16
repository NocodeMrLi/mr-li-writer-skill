"""Focused copy editing and typesetting of the author's own, usable prose."""

import re
from collections import Counter

if __package__:
    from .human_writing import FIRSTHAND
    from .verified_edits import _claims
else:
    from human_writing import FIRSTHAND
    from verified_edits import _claims


HEADING = re.compile(r"^[ \t]{0,3}(#{1,6})[ \t]+(\S[^\r\n]*)$", re.M)
BLOCK_MARKERS = re.compile(
    r"(?im)^[ \t]*(?:`{3,}|~{3,}|<!--|<h[1-6]\b|[>|]|[-+*][ \t]|\d+[.)][ \t]|(?:-{3,}|=+)[ \t]*$)"
)
QUOTES = re.compile(r'“[^”]*”|‘[^’]*’|「[^」]*」|『[^』]*』|"[^"\n]*"')
LIMITS = re.compile(
    r"\d+(?:[.,]\d+)*[%％]?|可能|也许|或许|大约|至少|至多|最多|仅限|除外|除非|只有|只要|才能|如果|"
    r"未必|尚未|还没|不一定|[没不未仅]"
)


def _send(respond):
    def call(stage, prompt):
        answer = respond(stage, prompt)
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"{stage} 没有收到有效正文")
        return answer.strip()

    return call


def _check(brief, source):
    if not brief.strip() or not source.strip():
        raise ValueError("需要委托和原文")


def _protected_details(text):
    # In additive pairs 不仅 / 更是 is not a denial. Keep standalone
    # restrictions (不仅限于 …), actual negations and the quoted text intact.
    claims = re.sub(r"不(?:仅(?:仅)?|但|光)(?!限)(?=[^。！？\n]{0,50}(?:更是|而且|还|也))", "", text)
    return Counter(QUOTES.findall(text) + LIMITS.findall(claims))


def _invented_details(original, edited):
    # Local polishing has no licence to add measurements, direct speech,
    # qualifications or a first-hand trial. Keep the original on conflict.
    return (_protected_details(edited) - _protected_details(original)
            or _claims(edited) - _claims(original)
            or len(FIRSTHAND.findall(edited)) > len(FIRSTHAND.findall(original)))


def _kept_paragraphs(body, result, *, source=""):
    # Retain whole sentences in order. An optional cut cannot remove original copy.
    original = re.split(r"\n\s*\n", body)
    revised = re.split(r"\n\s*\n", result)
    if len(original) != len(revised) or original[0] != revised[0]:
        return False
    source_sentences = Counter(passages(source))
    required = Counter(passages(body)) & source_sentences
    if _protected_details(body) != _protected_details(result) or required - Counter(passages(result)):
        return False
    for old, new in zip(original, revised):
        if old == new:
            continue
        sentences = iter(passages(old))
        remaining = list(passages(new))
        if not remaining or len(new) < len(old) / 2:
            return False
        for sentence in remaining:
            if not any(candidate == sentence for candidate in sentences):
                return False
    return True


def _kept_text(original, edited):
    blocks = Counter(m.strip() for m in BLOCK_MARKERS.findall(edited))
    source_blocks = Counter(m.strip() for m in BLOCK_MARKERS.findall(original))
    return bool(
        re.search(r"[^\W_]", re.sub(r"<!--.*?-->|<[^>\n]+>", "", edited, flags=re.S))
        and not HEADING.search(edited)
        and not blocks - source_blocks
        and not _protected_details(original) - _protected_details(edited)
        and not _invented_details(original, edited)
    )


def _keep_part(brief, part, other):
    return re.search(
        rf"(?:只|仅)(?:改|修改|润色|调整)(?:一下)?{other}"
        rf"(?!\s*(?:和|与|及|以及|、)\s*{part})"
        rf"|(?:保留|别(?:改|动)|不(?:要|用)?(?:改|动))[^，。；：\n]{{0,3}}{part}"
        rf"|{part}(?:请)?(?:保持(?:不变|原样)|照旧|原样|保留|(?:别|不(?:要|用)?)(?:动|改)(?!{other}))",
        brief,
    )


def polish_excerpt(brief, source, respond):
    """Edit one narrative excerpt. The caller isolates the requested text first."""
    _check(brief, source)
    call = _send(respond)
    source = source.strip("\r\n")
    first, newline, rest = source.partition("\n")
    heading = HEADING.fullmatch(first.rstrip("\r"))
    original = rest.strip() if heading else source.strip()
    if HEADING.search(original):
        raise ValueError("请按小节分别改稿，保留其余内容")
    if not original:
        raise ValueError("需要待改正文")
    keep_title = _keep_part(brief, r"(?:小?标题|题目)", "正文")
    keep_body = _keep_part(brief, "正文", r"(?:小?标题|题目)")
    if keep_body:
        if not heading or keep_title:
            return source
        reply = call("short", f"只据正文改标题。用 {heading[1]} 标记标题，只交标题。\n\n委托\n{brief}\n\n正文\n{original}")
        new_title = HEADING.fullmatch(reply.partition("\n")[0])
        if not new_title or _invented_details(source, new_title[2]):
            return source
        return f"{heading[1]} {new_title[2]}{newline}{rest}"

    facts = call(
        "keep",
        "按本次委托找出这段改稿时不能丢的原话。按原序摘出关键动作、说话的人、起因、条件、数据和不确定的地方。"
        "能讲清作者的态度和情感的原话、玩笑和比方也留着。不要把一句话截得变了意思。这是给改稿人看的提醒。"
        f"\n\n委托\n{brief}\n\n原稿\n{original}",
    )
    shape = "只交正文，不增加标题或其他模块。"
    if heading and not keep_title:
        shape = f"先用 {heading[1]} 写一个能说清本节内容的小标题，再交正文。除此之外不要加小节。"
    draft = call(
        "short",
        "按委托修改原稿。保持作者的口气、原话、条件和事实。摘出来的句子只是提醒，别忽略原稿中没摘的内容。"
        "有内容的过渡、感受和比方都可以留。听听作者在跟谁说话，留下他原来的称呼、犹豫和玩笑。"
        "去掉空话后能接上就停，不塞语气词，不替人编亲历或结论。术语影响理解时，用这个读者听得懂的话说清楚。"
        f"{shape}\n\n委托\n{brief}\n\n原稿\n{original}\n\n原话提醒\n{facts}",
    )
    if not heading:
        revised = call(
            "readback",
            "按原委托对照原稿。保留作者的原话、人物和各自的动作、不确定的地方、前提以及必要的因果。"
            "不要把担心写成已经发生。核准新稿再交正文，不补标题、开场或解释。"
            f"\n\n委托\n{brief}\n\n原稿\n{original}\n\n改后稿\n{draft}",
        )
        return revised if _kept_text(original, revised) else source

    top, _, below = draft.partition("\n")
    new_title = HEADING.fullmatch(top)
    if not keep_title and (not new_title or _invented_details(source, new_title[2])):
        return source
    edited = below.strip() if new_title else draft
    if not _kept_text(original, edited):
        return source
    title = first.rstrip("\r") if keep_title else f"{heading[1]} {new_title[2]}"
    body = f"{title}\n\n{edited}"
    result = call(
        "omit",
        "这是一小段改稿。只可整句删除改稿中新加而又没有用的插话；有意重复、作者说过的话和作者的感受要留。"
        "其余一字不改。直接交小标题和正文。\n\n"
        + body,
    )
    return result if _kept_paragraphs(body, result, source=original) else body


def passages(text):
    """Keep quotations and text following a quoted fragment together."""
    for line in text.splitlines():
        line = line.strip()
        if re.match(r"^#{1,6}\s", line):
            continue
        start = 0
        closing = []
        for i, char in enumerate(line):
            if closing and char == closing[-1]:
                closing.pop()
            elif char in '“‘「『"':
                closing.append(dict(zip('“‘「『"', '”’」』"'))[char])
            if not closing and char in "。？！":
                yield line[start : i + 1].strip()
                start = i + 1
        if line[start:].strip():
            yield line[start:].strip()


def edit_notes(brief, source, respond):
    """For the author's own short oral draft, never third-party source material."""
    _check(brief, source)
    call = _send(respond)
    if re.search(r"(?m)^\s*(?:#|>|\||```)|以下网页只作资料", source):
        raise ValueError("此处只接受作者本人的纯文字口述")
    q = (
        "这是作者本人的口述。按委托指定的用途、读者和作者与读者的关系来编辑。"
        "顺口的原话尽量照用。具体的人和事、有用的数字、必要的前提和作者自己的感受留住。"
        "话能自然接上就接着说；读者需要交代来由或才能跟上时，用一句合乎这个场合的话衔接。"
        "按委托决定要不要标题、建议或解释。别编经历、事实和承诺。只交委托范围内的成稿。"
        f"\n\n委托\n{brief}\n\n口述\n{source}"
    )
    return call("story", q)
