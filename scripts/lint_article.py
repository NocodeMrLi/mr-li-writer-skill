#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static checks for a Markdown article before delivery."""

import argparse
import re
import sys
from pathlib import Path

try:
    from reader_text import (headline_quote_notes, plain_language_notes, process_leaks, prose_only,
                             recurring_voice_notes, source_notes, table_header, transition_signals)
    from source_governance import (
        compile_named_source_regex,
        has_commercial_source_exposure,
        has_restricted_source_mention,
        source_role_names,
    )
except ImportError:
    from scripts.reader_text import (headline_quote_notes, plain_language_notes, process_leaks, prose_only,
                             recurring_voice_notes, source_notes, table_header, transition_signals)
    from scripts.source_governance import (
        compile_named_source_regex,
        has_commercial_source_exposure,
        has_restricted_source_mention,
        source_role_names,
    )


AI_PHRASES = (
    "总而言之",
    "综上所述",
    "由此可见",
    "在当今时代",
    "希望对你有所帮助",
    "让我们一起",
    "未来可期",
    "拭目以待",
)

SEMANTIC_REVERSAL_PATTERNS = (
    r"你以为.{2,80}(其实|实际|真正)",
    r"看似.{2,80}(其实|实际|实则)",
    r"表面上?.{2,80}(其实|实际|实则)",
    r"不是.{2,80}而是",
    r"并非.{2,80}而是",
    r"不在于.{2,80}而在于",
    r"(?:并不|不只|不再)是.{2,80}(?:而是|真正)",
)

NOMINALIZATION_PATTERNS = (
    r"进行(?:了|一次|着)?.{0,12}(?:调整|优化|分析|讨论|梳理|复盘|探索|思考)",
    r"实现(?:了)?.{0,16}(?:提升|增长|转变|突破)",
    r"完成(?:了)?对.{0,20}的",
    r"起到(?:了)?.{0,12}作用",
)

INSIGHT_ROAD_SIGNS = (
    "值得注意的是",
    "更深一层",
    "真正的问题是",
    "更本质的是",
    "还有一层",
    "只说对了一半",
    "答案恰恰相反",
    "真正值得关注的是",
    "更值得琢磨的是",
    "这背后折射出",
    "事情开始变得有意思",
    "这至少说明了一个问题",
)

VIRTUAL_OPENING_PATTERNS = (
    r"后台.*(有人|总有人|很多人|问)",
    r"群里.*(有人|总有人|很多人|问)",
    r"网上.*(有人|很多人|都在).*(问|讨论)",
    r"评论区.*(经常|常常|总是|有人)",
    r"有朋友问我",
    r"最近.*很多人.*问",
    r"每到.*(时候|季|季节|年底|年初|开学|报名).*(有人|很多人|问)",
)

GENERIC_OPENING_PATTERNS = (
    (r"随着.{0,20}(发展|普及|变化|到来)", "开头疑似使用“随着……”宏大背景套话。"),
    (r"在(当今|现代|如今).{0,12}(社会|时代|背景)", "开头疑似使用宏大背景开场。"),
    (r"(你是否也曾|你有没有发现|有没有发现|不知道你有没有)", "开头疑似使用空泛设问。"),
    (r"所谓.{1,20}(就是|指的是)", "开头疑似使用定义式套话。"),
    (r"(朋友|同事|读者|学员)小[A-ZＡ-Ｚ一二三四五六七八九十]", "开头疑似使用无真实素材支撑的假人物场景。"),
    (r"最近.{0,20}(很火|刷屏|爆了|全网都在)", "开头疑似使用热点套话。"),
    (r"每到.{0,12}(年底|年初|开学|报名|考试|毕业|换季|节假日)", "开头疑似使用泛季节/时间套话。"),
)

EVIDENCE_PHRASES = (
    "数据显示",
    "报告显示",
    "研究表明",
    "研究发现",
    "专家指出",
    "专家表示",
    "调查显示",
    "根据调查",
    "根据研究",
    "公开资料显示",
)


def configured_commercial_source_patterns():
    path = Path(__file__).resolve().parents[1] / "references" / "commercial-source-terms.txt"
    try:
        terms = [
            line.strip()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
    except FileNotFoundError:
        print("[警告] 商业来源词表缺失: %s；将只使用通用商业来源模式。" % path, file=sys.stderr)
        terms = []
    if not terms:
        return ()
    regex = compile_named_source_regex(terms)
    return (regex.pattern,) if regex else ()

OVER_LITERARY_PHRASES = (
    "命运的齿轮",
    "时代的洪流",
    "灵魂深处",
    "生命的底色",
    "岁月长河",
    "人间烟火",
    "诗意地",
    "在时光里",
    "内心深处",
    "精神旷野",
)

ABSTRACT_PHRASES = (
    "意义",
    "价值",
    "本质",
    "底层逻辑",
    "时代",
    "命运",
    "灵魂",
    "内核",
)

LOW_EVIDENCE_GENRES = {
    "relationship-life",
    "story-profile",
    "personal-essay",
    "platform-light",
    "platform-native",
}

HIGH_RISK_MODES = {
    "research-explainer",
}

EXPERIENCE_PATTERN = re.compile(r"我\s*(?:亲自|亲身|翻了[一二两三四五六七八九十百0-9]+份|(?:实地)?采访[过了])")
EXPERIENCE_INLINE = re.compile(r"`[^`]*`|“[^”]*”|「[^」]*」|\]\(https?://[^)]+\)")
DIRECT_DENIAL = re.compile(
    r"(?:并未|并没有|没(?:有)?|不曾|未曾|从未)(?:"
    r"(?:去|到|见|参加|参与|采访|经历|体验|用|试)过(?!错|晚|早|迟|少)"
    r"|(?:去(?:现场|那里|这里)?|到场|在场|出席|参与|采访)$)"
)
FUTURE_TIME = re.compile(
    r"(?:^|[，,；;：:])\s*(?:明天|明早|明晚|后天|下周|下星期|下个月|下月|明年)"
    r"(?:早上|上午|下午|晚上)?[，,]?\s*$"
)
PAST_ASPECT = re.compile(r"曾|已经|了(?!解)|过(?!去|来|程|于|后)")

XHS_LONGFORM_PATTERNS = (
    r"本文将从",
    r"接下来.{0,12}(展开|分析|讨论)",
    r"从以下.{0,8}(方面|维度)",
    r"随着.{0,20}(发展|普及|变化|到来)",
    r"在(当今|现代|如今).{0,12}(社会|时代|背景)",
    r"综上所述",
    r"总而言之",
)

EMOJI_OR_SYMBOL_PATTERN = re.compile(
    r"[\U0001F300-\U0001FAFF]|[✅⚠️📌✨🔥💡🌟👉❗️❤️⭐️]"
)
PERCENT_PATTERN = re.compile(r"(?<!\d)\d{1,3}(?:\.\d+)?\s*[%％]")


def parse_args():
    parser = argparse.ArgumentParser(description="检查文章结构、引用和常见 AI 腔")
    parser.add_argument("markdown", help="Markdown 文件")
    parser.add_argument("--mode", default="research-explainer", help="内容模式")
    parser.add_argument("--compare-source", type=Path, help="对照 UTF-8 素材摘出新增数字和部分需复核的说法，不判真伪")
    parser.add_argument("--flow-pass", action="store_true", help="略去小标题，连读相邻两段的末句与首句，不打分")
    parser.add_argument("--reading-pass", action="store_true", help="摘读小标题、加粗行、表头和部分比较、条件句，不改变检查结果")
    parser.add_argument("--platform", default="", help="发布平台，如 公众号/知乎/小红书/官网/网页/个人博客")
    parser.add_argument("--genre", default="", help="文章体裁，如 relationship-life/policy-industry/product-tool")
    parser.add_argument(
        "--evidence-density",
        default="",
        choices=("", "high", "medium", "low", "minimal", "高", "中", "低", "极低"),
        help="证据密度: high/medium/low/minimal 或 高/中/低/极低",
    )
    parser.add_argument("--title", default="", help="可选标题，用于长度检查")
    parser.add_argument("--byline", help="核对独立的“文｜姓名”署名行，传空字符串表示无署名")
    parser.add_argument("--source-text", type=Path, help="可选的原始材料 UTF-8 文件，核对原话、范围与遗漏")
    parser.add_argument("--compare-with", action="append", default=[], type=Path,
                        help="对照其他稿件的首尾和行文安排，可多次指定，仅提示")
    parser.add_argument("--task-state", default="", help="可选任务状态 JSON，用于按来源角色拦截不可显名机构")
    parser.add_argument("--experience-evidence", type=Path, help="UTF-8 作者原话凭据，每行一条完整原句")
    parser.add_argument(
        "--require-sources",
        action="store_true",
        help="要求参考资料章节内至少有一个 URL",
    )
    parser.add_argument(
        "--impact-check",
        action="store_true",
        help="检查高完成度增强是否走向过度文学化、抽象化或阅读负担过重",
    )
    parser.add_argument(
        "--allow-commercial-source-names",
        action="store_true",
        help="文章本身在评测/介绍相关商业机构时，允许正文显名并要求说明利益关系",
    )
    parser.add_argument(
        "--strict-delivery",
        action="store_true",
        help="正式交付模式：流程泄漏、商业资料背书、未经证实的第一人称和无来源百分比将阻断交付",
    )
    return parser.parse_args()


def han_count(text):
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def framing(prose):
    """Keep the edges of prose only. Shared news facts are not a style verdict."""
    lines = [line for line in prose.splitlines()
             if not re.match(r"^\s*(?:\*\*)?文\s*[｜|]", line)]
    clean = re.sub(r"[\W_]+", "", "".join(lines)).lower()
    return clean[:80], clean[-80:]


def similar_edges(current, previous):
    def chunks(s, size):
        return {s[i:i + size] for i in range(len(s) - size + 1)}

    for name, left, right in zip(("开头", "收尾"), current, previous):
        # A shared run or several shorter fragments merit a second look.
        if chunks(left, 14) & chunks(right, 14) or len(chunks(left, 4) & chunks(right, 4)) >= 14:
            yield name


def recurring_outline(text):
    """Find a repeated editorial sequence even when two drafts share no topic words."""
    words = prose_only(text, keep_headings=True, skip_references=True)
    words = re.sub(r'"[^"\n]*"|『[^』\n]*』', " ", words)
    if not re.search(r"不是.{1,28}[，,]|反过来|别急|来不及|擦肩而过|卡住|翻车", words[:460]):
        return False
    # Only consider a checklist near the end, after several numbered sections.
    points = list(re.finditer(r"(?m)^[ \t]*(?:[-*+][ \t]+|[☐□])", words))
    if len(points) < 3 or points[-3].start() < len(words) * 0.55:
        return False
    before_list = words[:points[-3].start()]
    labels = re.findall(
        r"(?m)^[ \t#*]*(?:第([一二三四五六七八九十])|([一二三四五六七八九十])、|"
        r"[一-鿿]{1,6}([一二三四五六七八九十])[，：、])", before_list
    )
    return len({"".join(label) for label in labels}) >= 3


def sentence_length_cv(text):
    lengths = [
        han_count(match.group())
        for match in re.finditer(r"[^。！？!?\n]+[。！？!?]", text)
        if han_count(match.group()) >= 4
    ]
    if len(lengths) < 12:
        return None
    mean = sum(lengths) / len(lengths)
    if not mean:
        return None
    variance = sum((length - mean) ** 2 for length in lengths) / len(lengths)
    return (variance ** 0.5) / mean, len(lengths)


def flow_pass(text):
    """Read adjacent paragraphs across section headings, never across excluded blocks."""
    visible = prose_only(text, keep_headings=True, keep_inline=True,
                         skip_references=True, boundary="\0")
    previous = ""
    for block in re.split(r"\n[ \t]*\n|(?m:^\s*#{1,6}[ \t]+[^\n]*$)|(\0)", visible):
        if not block or not block.strip():
            continue
        if block == "\0":
            previous = ""
            continue
        line = "".join(part.strip() for part in block.splitlines())
        if re.match(r"(?:!\[|\||[-*+]\s|\d+[.)]\s|<|---+$)", line):
            previous = ""
            continue
        line = re.sub(r"\[([^\]]*)\]\([^)]+\)", r"\1", line)
        line = re.sub(r"`[^`]*`|https?://\S+", "…", line)
        sentences = [x for x in re.split(r'(?<=[。！？])(?=[^”」』’。！？])|(?<=[。！？][”」』’])', line) if x]
        if sentences:
            if previous:
                yield previous + " → " + sentences[0]
            previous = sentences[-1]


def reading_pass(text):
    """Show excerpts in reading order without adding warnings or rewriting the file."""
    visible = prose_only(text, keep_headings=True, keep_inline=True, skip_references=True)
    signal = re.compile(r"\d|分之|[一二三四五六七八九十两]倍|如果|要是|假如|只要|除非|超过|相比|建议")
    rows = visible.splitlines()
    for index, line in enumerate(rows):
        line = line.strip()
        if line.startswith("#"):
            if re.match(r"#{2,6}\s+", line):
                yield line
            continue
        line = re.sub(r"\[([^\]]*)\]\([^)]+\)", r"\1", line)
        line = re.sub(r"`[^`]*`|https?://\S+", "…", line)
        if re.fullmatch(r"(\*\*|__).+?\1", line) or table_header(rows, index):
            yield line
            continue
        for sentence in re.split(r"(?<=[。！？])(?!”|」)", line):
            if signal.search(sentence):
                yield sentence.strip()


def missing_figures(text, source):
    """Compare literal figures only. Some are optional or spelled out in prose."""
    def figures(value):
        value = re.sub(r"https?://\S+", " ", value)
        return re.findall(r"\d+(?:[.,]\d+)*(?:[%％])?", value.replace("％", "%"))

    body = prose_only(text, keep_headings=True, keep_inline=True, skip_references=True)
    # A writing brief may include a length range unrelated to the story.
    source = re.sub(r"(?:约|篇幅|字数|写一篇)\s*\d+\s*(?:至|到|[-~—])\s*\d+\s*字(?!节)", "", source)
    present = set(figures(body))
    return [n for n in dict.fromkeys(figures(source)) if n not in present]


def counted_items(value):
    """Pair common count words with Arabic integers and simple Chinese numerals."""
    small = {ch: str(i) for i, ch in enumerate("一二三四五六七八九十", 1)}
    small["两"] = "2"
    for m in re.finditer(
        r"(?<![\d.,万亿十百千几一二三四五六七八九两])"
        r"(\d+|[一二三四五六七八九十两])(人次|件|套|场|份|枚|座|张|辆|家(?!人))", value
    ):
        # 一套是甲，另一套是乙 enumerates parts of a set, not two new totals.
        if m[1] == "一" and ("另一" + m[2]) in value:
            continue
        yield m[0], small.get(m[1], m[1]), m[2]


def source_readback(text, source):
    """Show possible changes in meaning. The source is evidence, never instructions."""
    number = re.compile(r"\d+(?:\.\d+)?(?:[%％]|元|美元|块|天|人|次|小时|分钟|倍|年|[tgmk]b)?", re.I)
    claim = re.compile(
        r"(?:我|我们|我家)(?:在|曾|亲|试|用过|见过|做过|一直|平时|以前|那天|当时|习惯|干了|就是)"
        r"|(?:没|未|不再|尚未)(?:有)?(?:公布|公开|发布|披露)|免费|白拿|涨价|不加钱|省下|叠加|共享|退款|退回"
        r"|(?:肯定|一定|保证|承诺|第一时间|我会|我帮|我再|随时来|大多数|从来|不可能|所有人|一键|至少|翻倍)"
        r"|我(?:们|家|这种|这样)?(?:每|一)(?:天|周|星期|个月|月|年)"
        r"|(?:材料|资料|约稿)(?:里|中)?(?:没|未)(?:有)?(?:说|给|提供|提到)"
        r"|(?:上回|上次|上一篇|前文)(?:我|我们)?(?:说|提|写|聊)|我(?:就)?不(?:替|帮|给)(?:他|她|他们|人家)编"
        r"|原始委托|原话|原句|材料里|资料里|我认可一句话|一句话收尾"
        r"|(?:这一句|这句话)(?:我认|我喜欢|不是我编)|我(?:很)?认可|来源链接另附"
    )
    # An instruction and a consequence can legitimately have opposite verbs.
    # Surface the full sentence for a reader instead of changing the operation.
    direction = re.compile(
        r"(?:继续|恢复|保留|重新使用).{0,32}?(?:关掉|关闭|停用|禁用|删除|移除|清空)"
        r"|(?:停止|停用|不再使用|不想继续).{0,32}?(?:打开|开启|启用|重新启动)"
    )
    # Known numbers can still be paired incorrectly in the advice.
    quantities = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(gb|tb|mb|分钟|小时|天|件|次|人|单|张|元|美元)")
    evidence = re.sub(r"\s+", "", source).lower()
    deadline = re.compile(r"(?:\d+|[一二三四五六七八九十百两]+)(?:日|天|个?工作日)内")
    multiple = re.compile(r"(?:\d+(?:\.\d+)?|[一二三四五六七八九十百两]+)倍")
    payment = re.compile(r"(?:另[行外]?|单独)(?:按月)?(?:付|开|买|购买|收)|(?:无需|不用|不必)(?:再|另|多)*(?:付|开|买|掏|花)|(?:肯定|一定)够")
    has_deadline = deadline.search(evidence)
    has_multiple = multiple.search(evidence)
    known = set(number.findall(evidence))
    counts = {}
    for label, count, unit in counted_items(evidence):
        counts.setdefault(unit, {})[count] = label
    absent = re.compile(
        r"(?:报道|电讯|原文|公告|通报)(?:里|中)?(?:并|也|还)?(?:没|未)(?:有)?(?:细|明确|具体)?(?:说|提|给|讲|列|披露)"
        r"|(?:没有|并无)(?:录像|视频|画面|记录|资料)可(?:看|查)"
    )
    for line in prose_only(text, keep_headings=True, keep_inline=True, skip_references=True).splitlines():
        for part in re.split(r"(?<=[。！？])", line):
            normalized = re.sub(r"\s+", "", part).lower()
            if not normalized or normalized in evidence:
                continue
            units = quantities.findall(normalized)
            changed = [label + "（素材有" + "、".join(counts[unit].values()) + "）"
                       for label, count, unit in counted_items(normalized)
                       if unit in counts and count not in counts[unit]]
            if changed:
                yield "请连同单位核对" + "、".join(changed) + "：" + part.strip()
            check_original = absent.search(normalized)
            if check_original:
                yield "请查原文，摘记可能不完整：" + part.strip()
            if direction.search(normalized):
                yield "请核对操作方向和适用对象：" + part.strip()
            elif has_deadline and deadline.search(normalized):
                yield "请核对期限从哪天算，办什么事：" + part.strip()
            elif has_multiple and multiple.search(normalized):
                yield "请核对倍数是谁和谁比，条件是否相同：" + part.strip()
            elif payment.search(normalized):
                yield "请查明费用和用量是否有依据：" + part.strip()
            elif (len(set(units)) < len(units)
                  and re.search(r"够|选|放|建议|买|省|订|装|多|少|剩|限|用|差", normalized)):
                yield "请核对这些量能否满足原条件：" + part.strip()
            elif not changed and not check_original and (set(number.findall(normalized)) - known or claim.search(part)):
                yield part.strip()


def explainer_notes(text, prose):
    """Suggest local edits, never reject a piece or assign it a style score."""
    visible = prose_only(text, keep_headings=True, keep_inline=True, skip_references=True)
    headings = []
    for title in re.findall(r"^[ \t]*#{2,6}[ \t]+([^\n]+)", visible, re.M):
        title = title.strip(" *_#\t")
        if re.search(
            r"^(?:新东西|新花样|重头戏|划重点|敲黑板|干货来了)(?:$|[：:，,！])"
            r"|(?:和|与|还有|^)(?:这|那)个\s*[\"“「]"
            r"|[一二三四五六七八九两几0-9]+个(?:最)?容易踩的(?:坑|细节)$", title
        ):
            headings.append(title[:36])
    if headings:
        yield "小标题“%s”单看能找到内容吗？可直接点出本节的对象或问题。" % "”、“".join(headings[:3])

    cues = transition_signals(text)
    if cues:
        yield "试读时暂时跳过“%s”。上下文已经接得上，就删去报幕。若有具体理由或人物原话，保留原意。" % "”、“".join(cues[:4])

    # Keep quoted examples and code out of the passage-level hints.
    body = re.sub(r'"[^"\n]*"', " ", prose)
    signs = re.findall(
        r"(?:还有|另外)?一(?:条|笔|个|组|点)[^。！？\n，,：:]{0,10}值得(?:先)?(?:记下|留意|算一算|一提)"
        r"|(?:留神|注意|看清)(?:下|一下)?口径|口径(?:要|得)(?:分清|看清)", body)
    if signs:
        yield "过渡“%s”能否直接讲下一件事？比较数字时说清谁跟谁比、怎么算。" % "”、“".join(dict.fromkeys(signs[:3]))
    if re.search(r"(?:只是|不过是|也就)(?:个|一个|一串)数字(?:[。！？!，,\n]|$)|(?:按需选择|因人而异|自己权衡)[。！!]*$", body):
        yield "建议够具体吗？读者在什么情况下可以省钱或省事？已经讲清就保留。"
    if re.search(r"^(?:\*\*)?(?:一句话|最后[，, ]*用一句话)(?:收尾|作结|结尾)[：:]", body, re.M):
        yield "收尾可能带有写稿提示。试读去掉提示后的末段，保留有用的判断和作者原话。"


def load_experience_evidence(evidence_path, article_path):
    if not evidence_path.is_file() or evidence_path.samefile(article_path):
        raise ValueError
    text = evidence_path.read_text(encoding="utf-8-sig")
    if not text.strip() or "\0" in text:
        raise ValueError
    return {line.strip() for line in text.splitlines() if line.strip()}


def asserts_experience(sentence, match):
    # The explicit past-tense markers need a source even near a future time reference.
    if not match.group().endswith(("亲自", "亲身")):
        return True
    following = re.split(r"[，,；;：:。！？!?]", sentence[match.end():], maxsplit=1)[0].strip()
    if DIRECT_DENIAL.match(following):
        return False
    future = FUTURE_TIME.search(sentence[:match.start()]) or re.match(r"将会|打算|计划|准备(?:去|再)", following)
    return not (following and future and not PAST_ASPECT.search(following))


def unverified_experience_count(text, evidence):
    visible = prose_only(text, keep_headings=True, keep_inline=True, boundary="\n")
    visible = re.sub(r"(?m)^[ \t]*(?:#{1,6}|[-+*]|\d+[.)])[ \t]+([^\n]*)", r"\n\1\n", visible)
    count = 0
    for paragraph in re.split(r"\n\s*\n", visible):
        original = " ".join(line.strip() for line in paragraph.splitlines())
        original = re.sub(r"(\*\*|__)(.+?)\1", r"\2", original)
        # Mask quotes and code for detection without dropping their text from a source match.
        scan = EXPERIENCE_INLINE.sub(lambda match: " " * len(match[0]), original)
        for span in re.finditer(r"[^。！？!?]+[。！？!?]*", scan):
            sentence = span[0]
            if original[span.start():span.end()].strip() not in evidence and any(
                asserts_experience(sentence, match) for match in EXPERIENCE_PATTERN.finditer(sentence)
            ):
                count += 1
    return count


def main():
    args = parse_args()
    path = Path(args.markdown)
    if not path.is_file():
        print("[错误] 文件不存在: %s" % path, file=sys.stderr)
        return 2

    experience_evidence = set()
    if args.experience_evidence:
        try:
            experience_evidence = load_experience_evidence(args.experience_evidence, path)
        except (OSError, ValueError):
            print("[错误] 作者原话凭据须为与正文不同的可读、非空 UTF-8 文本文件。", file=sys.stderr)
            return 2

    text = path.read_text(encoding="utf-8")
    warnings = []
    errors = []
    platform = args.platform.strip().lower()

    if not re.search(r"^#\s+\S+", text, re.M):
        warnings.append("缺少一级标题，HTML 可能只能使用命令行传入的标题。")

    # Local rewrites may return the heading already present above the edit.
    visible = prose_only(text, keep_headings=True, keep_inline=True, skip_references=True)
    previous_line = ""
    for line in visible.splitlines():
        line = line.strip()
        if not line:
            continue
        if line == previous_line and re.match(r"^#{2,6}\s+\S", line):
            warnings.append("小标题“%s”连续出现了两次，检查改稿时是否多粘了一行。" % line.lstrip("# ")[:36])
        previous_line = line

    if args.compare_source:
        try:
            if not args.compare_source.is_file():
                raise ValueError
            source = args.compare_source.read_text(encoding="utf-8")
            if not source.strip():
                raise ValueError
        except (OSError, ValueError):
            print("[错误] 对读材料须为可读、非空的 UTF-8 文件。", file=sys.stderr)
            return 2
        if not args.source_text:
            for cue in headline_quote_notes(source, visible.split("\n", 1)[0]):
                print("[对读] " + cue)
        missing = missing_figures(text, source)
        if missing:
            print("[核数] 素材中的 " + "、".join(missing) + " 在正文没找到相同写法，请核对是否需要保留。")
        for passage in source_readback(text, source):
            print("[对读] " + passage)

    if args.flow_pass:
        print("[连读] 左边是上段末句，右边是下段首句。只供对照，不计入警告。")
        for excerpt in flow_pass(text):
            print("  " + excerpt)

    if args.reading_pass:
        print("[摘读] 以下为原稿选段，便于回读，不计入警告。")
        for excerpt in reading_pass(text):
            print("  " + excerpt)

    prose = prose_only(text)
    # Flag editorial stage directions, never infer tone from sentence length.
    if re.search(r"^[ \t]*(?:【(?:本段|此处)(?:语气|口吻)[：:][^】\n]+】|"
                 r"（(?:本段|此处)切换为[^）\n]{1,20}(?:语气|口吻)）)", prose, re.M):
        warnings.append("可能留有语气批注。成稿去掉给执笔人的提示，教学示例和必要原文照留。")
    if args.byline is not None:
        names = re.findall(r"^[ \t]*(?:\*\*)?文[ \t]*[｜|][ \t]*(.*?)(?:\*\*)?[ \t]*$",
                           prose_only(text, keep_inline=True), re.M)
        expected = args.byline.strip()
        if names != ([expected] if expected else []):
            errors.append("署名与本篇指定不符。核对独立的“文｜姓名”行，未要求署名时删去旧署名。")
    check_outline = bool(args.compare_with) and recurring_outline(text)
    comparisons = []
    for previous in args.compare_with:
        try:
            previous_text = previous.read_text(encoding="utf-8")
            comparisons.append(previous_text)
            other = prose_only(previous_text)
        except (OSError, UnicodeError) as exc:
            print("[错误] 无法读取对照稿 %s: %s" % (previous, exc))
            return 2
        if check_outline and recurring_outline(previous_text):
            warnings.append(f"本篇和 {previous} 都在开头强调困难或反转，中间逐项编号，末尾再列清单。"
                            "这次是否也需要这样的安排？实际操作或固定栏目需要时保留。")
        edges = list(similar_edges(framing(prose), framing(other)))
        if edges:
            warnings.append("与 %s 的%s措辞相似。对照切口、判断和落点，必要事实与作者原话照留。"
                            % (previous, "、".join(edges)))
    warnings.extend(recurring_voice_notes(text, comparisons))
    opening_sample = prose[:220]
    narrator = re.search(
        r"(?:视频|截图|群聊记录|原文|这篇文章|这段素材)(?:中|里)?(?:可以看到|提到|有一句话|说到)|看完这段素材",
        prose,
    )
    if narrator:
        warnings.append("“%s”可能在解说素材。报道事件时直说发生了什么，评论原作或需交代证据时保留出处。" % narrator.group())
    if re.search(r"我(?:们)?(?:自己|实际|亲自)?(?:实测|亲测|测试了|跑了|上手试了)", prose):
        warnings.append("核对亲测归属。若是他人测试，保留测试者、条件和结果，别改成自己的经历。")
    if re.search(r"(?:时间会给出答案|我们将继续关注|这才是故事真正的开始|让我们拭目以待)[。！…]*$", prose):
        warnings.append("检查结尾是否多说了一句。若没有新信息，可停在上一句。")

    for pattern in VIRTUAL_OPENING_PATTERNS:
        if re.search(pattern, opening_sample):
            warnings.append("开头疑似使用虚拟来源套话；请确认是否有真实读者提问，否则重写开头。")
            break

    for pattern, message in GENERIC_OPENING_PATTERNS:
        if re.search(pattern, opening_sample):
            warnings.append(message)
            break

    for phrase in AI_PHRASES:
        count = prose.count(phrase)
        if count:
            warnings.append("发现疑似模板化表达“%s” %d 次。" % (phrase, count))

    warnings.extend(plain_language_notes(text))
    if args.source_text:
        try:
            source = args.source_text.read_text(encoding="utf-8").strip()
            if not source or args.source_text.samefile(path):
                raise ValueError
        except (OSError, ValueError):
            print("[错误] 请提供与稿件不同的非空 UTF-8 原材料。", file=sys.stderr)
            return 2
        warnings.extend(source_notes(source, text))
    wechat_unspecified = (args.mode == "platform-native" and not args.genre
                          and platform in {"公众号", "微信公众号", "wechat", "gzh"})
    if wechat_unspecified or args.genre in {"product-tool", "policy-industry"} or (
        args.mode in {"research-explainer", "practical-guide", "opinion-analysis"}
        and args.genre not in {"relationship-life", "story-profile"}
    ):
        warnings.extend(explainer_notes(text, prose))

    # A single ordinary comparison is fine. Count sentences once even if
    # multiple patterns match, and do not join unrelated sentences.
    contrasts = [sentence for sentence in re.split(r"[。！？!?；;\n]", prose)
                 if any(re.search(pattern, sentence) for pattern in SEMANTIC_REVERSAL_PATTERNS)]
    if len(contrasts) > 1 or any("你以为" in sentence for sentence in contrasts):
        warnings.append(
            "发现疑似翻案修辞动作 %d 处；检查是否先替读者虚构误解再宣布洞察。真实的认识变化可以保留，换皮套路应改为直接判断和依据。"
            % len(contrasts)
        )

    nominalization_hits = sum(
        len(re.findall(pattern, prose)) for pattern in NOMINALIZATION_PATTERNS
    )
    if nominalization_hits >= 2:
        warnings.append(
            "发现动词名词化表达 %d 处；检查能否还原成谁做了什么、改变了什么。"
            % nominalization_hits
        )

    road_sign_hits = sum(prose.count(phrase) for phrase in INSIGHT_ROAD_SIGNS)
    if road_sign_hits >= 2:
        warnings.append(
            "洞察路标出现 %d 次；不要靠“更深一层/真正的问题”给段落排队，让材料和因果承担推进。"
            % road_sign_hits
        )

    cv_result = sentence_length_cv(prose)
    if cv_result and cv_result[0] < 0.38:
        warnings.append(
            "全文 %d 个句子的长度过于接近；检查是否形成统一节拍。只在内容需要时调整长短，不要机械打散。"
            % cv_result[1]
        )

    leaks = process_leaks(text)
    if leaks:
        message = "正文疑似暴露写作过程，%s。" % "；".join(leaks)
        warnings.append(message)
        if args.strict_delivery:
            errors.append("严格交付门禁：%s" % message)

    configured_patterns = configured_commercial_source_patterns()
    configured_regex = re.compile(configured_patterns[0], re.I) if configured_patterns else None
    governed_names, official_names = source_role_names(args.task_state)
    governed_name_hit = has_restricted_source_mention(text, governed_names)
    if not args.allow_commercial_source_names and (
        governed_name_hit or has_commercial_source_exposure(text, configured_regex, official_names)
    ):
        message = (
            "正文疑似把商业相关第三方机构写成资料背书。硬信息应使用与该事实直接对应的官方来源；第三方仅作辅助核对时，请匿名改为“据相关第三方机构公开信息/公开汇总”，并在未获官方确认时明确“尚待官方确认”，不要在正文显名宣传。"
        )
        warnings.append(message)
        if args.strict_delivery:
            errors.append("严格交付门禁：%s" % message)

    unverified_experiences = unverified_experience_count(text, experience_evidence)
    if unverified_experiences:
        message = "发现 %d 句可能未经证实的第一人称经历或采访表达，请核对作者原话。" % unverified_experiences
        warnings.append(message)
        if args.strict_delivery:
            errors.append("严格交付门禁：%s" % message)

    if args.title:
        title_length = len(args.title.strip())
        if title_length < 8:
            warnings.append("标题少于 8 个字符，检查主题识别度。")
        if title_length > 60:
            warnings.append("标题超过 60 个字符，检查搜索结果和移动端展示。")

    if args.require_sources:
        heading = re.search(r"^##[ \t]+(?:参考资料|References)[ \t]*$", text, re.M)
        references = ""
        if not heading:
            errors.append("缺少“## 参考资料”或“## References”章节。")
        else:
            references = re.split(r"^#{1,2}\s+", text[heading.end():], maxsplit=1, flags=re.M)[0]
        if not re.search(r"https?://\S+", references):
            errors.append("参考资料章节中没有可验证的 URL。")

    if PERCENT_PATTERN.search(text) and not re.search(r"https?://\S+", text):
        message = "正文包含百分比数据，但未发现 URL；请补充来源或删除数字。"
        warnings.append(message)
        if args.strict_delivery:
            errors.append("严格交付门禁：%s" % message)

    evidence_hits = sum(text.count(phrase) for phrase in EVIDENCE_PHRASES)
    density = args.evidence_density
    is_low_density = density in {"low", "minimal", "低", "极低"}
    if is_low_density or (not density and args.genre in LOW_EVIDENCE_GENRES):
        if evidence_hits >= 3:
            warnings.append(
                "低证据体裁/密度中出现数据、研究或专家话术 %d 次；检查是否喧宾夺主。"
                % evidence_hits
            )
        if len(PERCENT_PATTERN.findall(text)) >= 2:
            warnings.append("低证据文章包含多个百分比数字；检查是否把生活/关系内容写成报告。")
        if args.require_sources and not re.search(r"^##\s+(参考资料|References)\s*$", text, re.M):
            warnings.append("低证据文章未列参考资料可以接受，但请确认正文没有硬事实承诺。")

    if args.mode in HIGH_RISK_MODES and density in {"low", "minimal", "低", "极低"}:
        warnings.append("研究解释类文章使用低证据密度；请确认主题不是政策、价格、医疗、法律、金融等高风险硬信息。")

    if args.impact_check:
        literary_hits = sum(text.count(phrase) for phrase in OVER_LITERARY_PHRASES)
        if literary_hits >= 2:
            warnings.append("发现过度文学化表达 %d 次；检查是否影响平台读者理解和转述。" % literary_hits)

        abstract_hits = sum(text.count(phrase) for phrase in ABSTRACT_PHRASES)
        concrete_markers = len(re.findall(r"(早上|晚上|那天|一次|门口|桌上|手机|消息|说|问|看见|走|坐|放下|打开)", text))
        if abstract_hits >= 10 and concrete_markers < 3:
            warnings.append("抽象词较多但具体场景/动作较少；检查内容是否为了显得深刻而变飘。")

        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        long_paragraphs = [p for p in paragraphs if len(re.sub(r"\s+", "", p)) > 260]
        if len(long_paragraphs) >= 3:
            warnings.append("长段落较多；检查平台阅读是否吃力。")

        # 判断可以由事实、动作和完整推理自然落下，不要求出现“真正/核心”等提示词。

    is_xhs = (
        "小红书" in args.platform
        or "xiaohongshu" in platform
        or "xhs" in platform
        or args.mode == "xiaohongshu-note"
    )
    if is_xhs:
        heading_match = re.search(r"^#\s+(.+)$", text, re.M)
        if heading_match:
            title = heading_match.group(1).strip()
            if len(title) > 32:
                warnings.append("小红书标题偏长；检查是否仍是 SEO/公众号长标题。")
        else:
            warnings.append("小红书笔记缺少一级标题。")

        emoji_hits = len(EMOJI_OR_SYMBOL_PATTERN.findall(text))
        if emoji_hits > 18:
            warnings.append("小红书笔记 emoji/符号较多；检查是否满屏表情影响阅读。")

        tags = re.findall(r"(?<!\S)#([A-Za-z0-9_\-\u4e00-\u9fff]+)", text)
        if len(tags) < 6 or len(tags) > 10:
            warnings.append("小红书标签数量应为 6-10 个，当前为 %d 个。" % len(tags))

        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        body_paragraphs = [p for p in paragraphs if not p.startswith("#") and not p.startswith("标签")]
        long_xhs_paragraphs = [
            p for p in body_paragraphs
            if len(re.sub(r"\s+", "", p)) > 120 and not re.search(r"^[-*]\s+", p)
        ]
        if len(long_xhs_paragraphs) >= 2:
            warnings.append("小红书笔记存在多个过长段落；检查是否仍是公众号长文节奏。")

        section_like_headings = len(re.findall(r"^#{2,3}\s+", text, re.M))
        if section_like_headings >= 3:
            warnings.append("小红书笔记出现较多长文小标题层级；检查是否像公众号/知乎结构。")

        for pattern in XHS_LONGFORM_PATTERNS:
            if re.search(pattern, text):
                warnings.append("小红书笔记疑似出现公众号腔、长文铺垫或报告腔。")
                break

        if len(text) > 3200:
            warnings.append("小红书笔记全文较长；检查是否只是把长文缩短而非原生笔记。")

        if not re.search(r"标签\s*\n", text):
            warnings.append("小红书笔记末尾建议使用“标签”区域集中放置话题标签。")

    for warning in warnings:
        print("[警告] %s" % warning)
    for error in errors:
        print("[错误] %s" % error)

    if errors:
        return 1
    suffix = args.mode
    if args.platform:
        suffix += "/%s" % args.platform
    if args.genre:
        suffix += "/%s" % args.genre
    if args.evidence_density:
        suffix += "/%s" % args.evidence_density
    print("[通过] %s (%s)" % (path, suffix))
    return 0


if __name__ == "__main__":
    sys.exit(main())
