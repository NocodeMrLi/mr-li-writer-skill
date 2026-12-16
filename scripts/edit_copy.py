"""Focused copy editing and typesetting of the author's own, usable prose."""

import re
from collections import Counter

if __package__:
    from .human_writing import FIRSTHAND
    from .spoken_copy import body_only, requested_title
    from .verified_edits import _LEAD, _SPEAKER, _claims
else:
    from human_writing import FIRSTHAND
    from spoken_copy import body_only, requested_title
    from verified_edits import _LEAD, _SPEAKER, _claims


HEADING = re.compile(r"^[ \t]{0,3}(#{1,6})[ \t]+(\S[^\r\n]*)(?=\r?$)", re.M)
BLOCK_MARKERS = re.compile(
    r"(?im)^[ \t]*(?:`{3,}|~{3,}|<!--|<h[1-6]\b|[>|]|[-+*][ \t]|\d+[.)][ \t]|(?:-{3,}|=+)[ \t]*$)"
)
QUOTES = re.compile(r'“[^”]*”|‘[^’]*’|「[^」]*」|『[^』]*』|"[^"\n]*"')
# “来吗？”我问她。 belongs together. 我答：“来。” starts another turn.
SPEECH_TAG = re.compile(rf"[一-鿿·]{{1,15}}{_SPEAKER}(?:[我你他她您]们?)?(?=[，。！？、,.!? \t]|$)")
LIMITS = re.compile(
    r"\d+(?:[.,]\d+)*[%％]?|可能|也许|或许|大约|至少|至多|最多|仅限|除外|除非|只有|只要|才能|如果|"
    r"未必|尚未|还没|不一定|[没不未仅]"
)
REWRITE = re.compile(r"(?<![别不勿])(?<!不[要用能必得可])(?:重写|重新写|改写|重构|换个说法)(?![小副]?标题|题目)")
VOICE_MARK = "【原样】"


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
    return (edited.count(VOICE_MARK) > original.count(VOICE_MARK)
            or _protected_details(edited) - _protected_details(original)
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


def _cut_scope(brief, source=""):
    # Punctuation and verbs inside a quoted deletion belong to the copy.
    # Retain offsets so the literal can be recovered from this clause alone.
    instruction = QUOTES.sub(lambda m: " " * len(m[0]), brief)
    # Explicit permission to rewrite takes precedence over "只删…" in a
    # description of an unsuccessful previous edit.
    if REWRITE.search(instruction):
        return ""
    match = re.search(r"(?<![别不能要])((?:开头|起头|结尾|末尾|收尾)?)"
                      r"(?:只|仅)(?:需(?:要)?|能|要)?"
                      r"(删[除去掉减]?|去掉|拿掉)"
                      r"([^，,。；;\n]*)", instruction)
    if not match:
        return ""
    target = match[1] + match[3]
    quote = QUOTES.search(brief, *match.span(3))
    literal = quote[0][1:-1] if quote else ""
    # 去掉 can also request a change of register, e.g. 去掉最后一段的公文腔.
    if match[2] in ("去掉", "拿掉") and not re.search(r"套话|空话|废话|整句|句[ \t]*$", target):
        if not literal or literal not in source:
            return ""
    if literal:
        return ("literal", literal)
    single = re.search(r"[一1那首末]句", target)
    if not re.search(r"句|空话|套话|废话|段|结尾|开头|末尾|收尾", target):
        return ""
    start = re.search(r"开头|起头|首[段句]|第一[段句]", target)
    end = re.search(r"结尾|末尾|收尾|末[段句]|最后", target)
    if start and not end:
        return "first" if single else "start"
    if end and not start:
        return "last" if single else "end"
    return "sentences"


def _only_removed(original, edited, scope):
    if isinstance(scope, tuple):
        word = scope[1]
        return any(original[:m.start()] + original[m.end():] == edited
                   for m in re.finditer(re.escape(word), original))
    before = list(passages(original, split_turns=True))
    after = list(passages(edited, split_turns=True))
    if not after:
        return False
    if scope in ("first", "last") and len(before) - len(after) > 1:
        return False
    if scope in ("end", "last"):
        return before[:len(after)] == after
    if scope in ("start", "first"):
        return before[-len(after):] == after
    remaining = iter(before)
    return all(sentence in remaining for sentence in after)


def _anchors(brief, source, facts):
    if REWRITE.search(brief):
        return ()
    # A reminder may include a paraphrase. Only lock explicitly marked,
    # literal fragments from the author's text, never generated commentary.
    marked = (row.removeprefix(VOICE_MARK).strip() for row in facts.splitlines()
              if row.startswith(VOICE_MARK))
    return tuple(fragment for fragment in marked if fragment and fragment in source)


def _kept_text(original, edited, *, anchors=(), scope=""):
    # An explicit cut is checked against the actual surviving text. Numbers
    # and qualifiers in the sentence being removed do not belong to it.
    exact_cut = scope in ("first", "last") or isinstance(scope, tuple)
    blocks = Counter(m.strip() for m in BLOCK_MARKERS.findall(edited))
    source_blocks = Counter(m.strip() for m in BLOCK_MARKERS.findall(original))
    return bool(
        re.search(r"[^\W_]", re.sub(r"<!--.*?-->|<[^>\n]+>", "", edited, flags=re.S))
        and not HEADING.search(edited)
        and not blocks - source_blocks
        and (exact_cut or not _protected_details(original) - _protected_details(edited))
        and not _invented_details(original, edited)
        and (exact_cut or all(edited.count(word) >= original.count(word) for word in anchors))
        and (not scope or _only_removed(original, edited, scope))
    )


def _keep_part(brief, part, other):
    quality = r"(?!(?:中|里)?(?:我|我的|原有|作者)?的?(?:口气|语气|风格|节奏|语感|意思|原意|情绪))"
    return re.search(
        rf"(?:只|仅)(?:改|修改|润色|调整)(?:一下)?{other}"
        rf"(?!\s*(?:和|与|及|以及|、)\s*{part})"
        rf"|(?:保留|别(?:改|动)|不(?:要|用)?(?:改|动))[^，。；：\n]{{0,3}}{part}"
        rf"{quality}"
        rf"|{part}(?:请)?(?:保持(?:不变|原样)|照旧|原样|保留{quality}|(?:别|不(?:要|用)?)(?:动|改)(?!{other}))",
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
        new_title = HEADING.fullmatch(reply.partition("\n")[0].rstrip("\r"))
        if not new_title or _invented_details(source, new_title[2]):
            return source
        return f"{heading[1]} {new_title[2]}{newline}{rest}"

    scope = _cut_scope(brief, original)
    facts = call(
        "keep",
        "按本次委托找出这段改稿时不能丢的原话。按原序摘出关键动作、说话的人、起因、条件、数据和不确定的地方。"
        "能讲清作者的态度和情感的原话、玩笑和比方也留着。不要把一句话截得变了意思。这是给改稿人看的提醒。"
        "某几个字换了就听不出是谁说的，才另起一行写【原样】紧接这几个字，逐字摘自原稿。"
        "不标整篇，不标作者要删改的内容。没有就不标。"
        f"\n\n委托\n{brief}\n\n原稿\n{original}",
    )
    anchors = _anchors(brief, original, facts)
    shape = "只交正文，不增加标题或其他模块。"
    if isinstance(scope, tuple):
        shape += "只删委托里点名的那一处原文，保留其他每个字。"
    elif scope:
        shape += "只在委托指定的位置删整句，其余照录，别合并故意说了两遍的话。"
    elif heading and not keep_title:
        shape = f"先用 {heading[1]} 写一个能说清本节内容的小标题，再交正文。除此之外不要加小节。"
    draft = call(
        "short",
        "按委托修改原稿。保持作者的口气、原话、条件和事实。摘出来的句子只是提醒，别忽略原稿中没摘的内容。"
        "有内容的过渡、感受和比方都可以留。听听作者在跟谁说话，留下他原来的称呼、犹豫和玩笑。"
        "去掉空话后能接上就停，不塞语气词，不替人编亲历或结论。术语影响理解时，用这个读者听得懂的话说清楚。"
        f"{shape}\n\n委托\n{brief}\n\n原稿\n{original}\n\n原话提醒\n{facts}",
    )
    if scope:
        # Put back the original heading and its whitespace. No generative
        # pass over text whose wording the author has explicitly frozen.
        if heading and HEADING.match(draft):
            draft = draft.partition("\n")[2].strip()
        if not _kept_text(original, draft, anchors=anchors, scope=scope):
            return source
        offset = source.index(original, len(first) + 1 if heading else 0)
        return source[:offset] + draft + source[offset + len(original):]
    if not heading:
        revised = call(
            "readback",
            "按原委托对照原稿。保留作者的原话、人物和各自的动作、不确定的地方、前提以及必要的因果。"
            "不要把担心写成已经发生。核准新稿再交正文，不补标题、开场或解释。"
            "逐字核对原稿里留了记号的短语。原话已经贴切的，不必再换一种说法。"
            f"\n\n委托\n{brief}\n\n原稿\n{original}\n\n原样保留\n{chr(10).join(anchors)}\n\n改后稿\n{draft}",
        )
        return next((text for text in (revised, draft)
                     if _kept_text(original, text, anchors=anchors)), source)

    top, _, below = draft.partition("\n")
    new_title = HEADING.fullmatch(top.rstrip("\r"))
    if not keep_title and (not new_title or _invented_details(source, new_title[2])):
        return source
    edited = below.strip() if new_title else draft
    if not _kept_text(original, edited, anchors=anchors):
        return source
    title = first.rstrip("\r") if keep_title else f"{heading[1]} {new_title[2]}"
    body = f"{title}\n\n{edited}"
    result = call(
        "omit",
        "这是一小段改稿。只可整句删除改稿中新加而又没有用的插话；有意重复、作者说过的话和作者的感受要留。"
        "其余一字不改。直接交小标题和正文。\n\n"
        + body,
    )
    if (_kept_paragraphs(body, result, source=original)
            and _kept_text(original, result.partition("\n")[2], anchors=anchors)):
        return result
    return body


def passages(text, *, split_turns=False):
    """Only explicit cuts may separate a complete utterance from its response."""
    pairs = dict(zip('“‘「『"', '”’」』"'))
    for line in text.splitlines():
        line = line.strip()
        if re.match(r"^#{1,6}\s", line):
            continue
        start = 0
        closing = []
        for i, char in enumerate(line):
            if closing and char == closing[-1][0]:
                _, opening = closing.pop()
                if not split_turns or closing or not re.search(r'[。？！][”’」』"]*$', line[opening:i]):
                    continue
                lead = line[start:opening].rstrip()
                if lead and not lead.endswith(("：", ":")) and not _LEAD.search(lead):
                    continue
                tail = line[i + 1:].lstrip()
                if tail and tail[0] in "，。？！；：、,;:":
                    continue
                if SPEECH_TAG.match(tail):
                    continue
            elif char in pairs:
                closing.append((pairs[char], i))
                continue
            elif closing or char not in "。？！":
                continue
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
    scope = _cut_scope(brief, source)
    preserve = _keep_part(brief, "正文", r"(?:小?标题|题目)")
    q = (
        "这是作者本人的口述。按委托指定的用途、读者和作者与读者的关系来编辑。"
        "顺口的原话尽量照用。具体的人和事、有用的数字、必要的前提和作者自己的感受留住。"
        "话能自然接上就接着说；读者需要交代来由或才能跟上时，用一句合乎这个场合的话衔接。"
        "读一遍，原话里谁在逗谁，谁还拿不准，改完还能听出来吗？"
        "按委托决定要不要标题、建议或解释。需要标题就用 # 标记。别编经历、事实和承诺。"
        "只许删句时，其余原话逐字照留。只交委托范围内的成稿。"
        f"\n\n委托\n{brief}\n\n口述\n{source}"
    )
    article = call("story", q)
    first, _, body = article.partition("\n")
    title = HEADING.fullmatch(first.rstrip("\r"))
    text = body.strip() if title else article
    specified = requested_title(brief)
    if specified:
        heading = f"# {specified}\n\n"
    elif (body_only(brief)
          or (scope and not re.search(r"标题|题目", brief))):
        heading = ""
    elif title and _invented_details(source, title[2]):
        return source
    else:
        heading = first.rstrip("\r") + "\n\n" if title else ""
    if preserve:
        return heading + source
    if not text or len(FIRSTHAND.findall(text)) > len(FIRSTHAND.findall(source)):
        return heading + source
    if re.search(r"只(?:按原话|按原文)?分段|正文(?:逐字|原话)?(?:照录|别改|一字不改)", brief):
        # Splitting a paragraph cannot change a word or punctuation mark.
        joined = "".join(row.strip() for row in text.splitlines())
        if joined != "".join(row.strip() for row in source.splitlines()):
            return heading + source
    local = re.search(r"改顺|润色|只改|保留原[意话]|去\s*AI\s*味", brief, re.I)
    if scope or (local and not REWRITE.search(brief)):
        if not _kept_text(source, text, scope=scope):
            return heading + source
    return heading + text
