"""Selected checks adapted from KKKKhazix/human-writing, MIT.
Copyright (c) 2026 Human Writing Skill contributors. See NOTICE.md.
Upstream check_prose.py blob 6d5bac772e968204d2905d2d4ddb1bb10d8bc757.
"""

from __future__ import annotations

import collections
import re
from dataclasses import dataclass


NOMINALIZATION_PATTERNS = (
    re.compile(r"进行(?:了|一次|一场|着)?[^。，！？\n]{0,10}(?:调整|优化|升级|分析|讨论|沟通|梳理|复盘|迭代|探索|尝试|思考|规划|布局)"),
    re.compile(r"实现了?[^。，！？\n]{0,14}的?[^。，！？\n]{0,6}(?:提升|增长|突破|转变|跃升|落地)"),
    re.compile(r"完成了?对[^。，！？\n]{0,16}的"),
    re.compile(r"起到了?[^。，！？\n]{0,12}的?作用"),
    re.compile(r"具有[^。，！？\n]{0,10}(?:意义|价值)"),
)


REPEATED_OPENERS = (
    "其实",
    "不过",
    "当然",
    "所以",
    "但是",
    "后来",
    "当时",
    "很多人",
    "问题是",
    "更重要的是",
    "说到这里",
)

FIRSTHAND = re.compile(
    r"我(?:们)?(?:自己|本人|亲自|亲手|昨天|今天|上周|刚刚|刚|特意|也|还|曾经|曾|在现场){0,3}"
    r"(?:实测|亲测|试过|试了|用过|用了|跑了一趟|去过|体验过|体验了|采访了|亲眼|亲耳)"
)

LEFT_BRANCH_PATTERNS = (
    re.compile(r"(?:^|[。！？]\s*)在[^，。！？\n]{12,70}(?:以后|之后|之前|以前|过程中|情况下|背景下)，"),
    re.compile(r"(?:^|[。！？]\s*)那些[^，。！？\n]{10,60}的[^，。！？\n]{2,30}[，。]"),
    re.compile(r"(?:^|[。！？]\s*)(?:真正|最终|最后)让[^，。！？\n]{8,70}的，是"),
)

METAPHOR_FIELDS = {
    "温度": ("降温", "升温", "冷却", "余温", "温度最高"),
    "生死战争": ("杀死", "死因", "枪响", "开火", "战场", "引爆", "弹药"),
    "建筑灾害": ("坍塌", "崩塌", "地基", "砖头", "支柱", "废墟"),
    "仓储租赁": ("仓库", "库房", "租金", "取货", "入库", "库存"),
    "道路竞赛": ("赛道", "跑道", "岔路", "十字路口", "终点线", "门票"),
    "机器器官": ("齿轮", "引擎", "发动机", "血管", "骨架", "肌肉"),
    "海洋航行": ("蓝海", "浪潮", "潮水", "航船", "灯塔", "彼岸"),
}


@dataclass
class Paragraph:
    position: int
    text: str
    han: int
    sentences: int


def han_count(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def heavy_de_sentences(text: str):
    """找出主干可能被多个“的”压到后面的长句。"""

    matches = []
    pattern = re.compile(r"[^。！？!?\n]+(?:[。！？!?]|$)")
    for match in pattern.finditer(text):
        value = match.group()
        if han_count(value) >= 38 and value.count("的") >= 4:
            matches.append(match)
    return matches


def anaphora_runs(text: str, minimum: int = 3):
    """找出同一句里三个以上小句用同一个开头的排比。"""

    matches = []
    for sentence in re.finditer(r"[^。！？!?\n]+(?:[。！？!?]|$)", text):
        clauses = [
            clause.strip()
            for clause in re.split(r"[，、；,;]", sentence.group())
            if han_count(clause) >= 3
        ]
        if len(clauses) < minimum:
            continue
        run = 1
        for previous, current in zip(clauses, clauses[1:]):
            if previous[:2] == current[:2] and re.match(r"[一-鿿]{2}", current):
                run += 1
                if run >= minimum:
                    matches.append(sentence)
                    break
            else:
                run = 1
    return matches


def prose_paragraphs(text: str) -> list[Paragraph]:
    paragraphs = []
    cursor = 0
    for block in re.split(r"\n\s*\n", text):
        position = text.find(block, cursor)
        cursor = max(position + len(block), cursor)
        clean = re.sub(r"[>*_`]", "", block).strip()
        if not clean or clean.startswith(("#", "http", "![", "```")):
            continue
        if re.match(r"^(?:[-+*]|\d+[.、])\s", clean):
            continue
        count = han_count(clean)
        if count < 4:
            continue
        sentences = max(1, len(re.findall(r"[。！？!?]", clean)))
        paragraphs.append(Paragraph(position, clean, count, sentences))
    return paragraphs


def opener_counts(paragraphs: list[Paragraph]):
    counts = collections.Counter()
    examples = {}
    for paragraph in paragraphs:
        value = paragraph.text.lstrip("“‘\"（(")
        for opener in REPEATED_OPENERS:
            if value.startswith(opener):
                counts[opener] += 1
                examples.setdefault(opener, paragraph.position)
                break
    return counts, examples


def metaphor_cluster(text: str, distance: int = 800):
    hits = []
    for field, words in METAPHOR_FIELDS.items():
        for word in words:
            for match in re.finditer(re.escape(word), text):
                hits.append((match.start(), field, word))
    hits.sort()
    for index, (start, _, _) in enumerate(hits):
        window = []
        for i in range(index, len(hits)):
            if hits[i][0] - start > distance:
                break
            window.append(hits[i])
        fields = {hit[1] for hit in window}
        if len(fields) >= 3:
            return window, fields
    return None


def voice_questions(text: str):
    """Read combinations in context. A lone conversational turn proves nothing."""
    for pattern, question in (
        (r"(?:说实话|说真的|说句实在话|讲真|说白了|怎么说呢|坦白说|你别说)[，,]",
         "这些口头禅是作者平常的说法，还是每一段都在起头？试着直接接上前一句，语气有变化就留。"),
        (r"(?:再|不妨|比如)?(?:假如|假设|想象一下|设想一下)[，, ]?你",
         "每次都要读者换一个身份吗？如果在比较不同条件就保留，否则看看能否用同一件事讲明白。"),
        (r"我(?:个人|倒|还是|反而|也|更)?觉得",
         "每处都需要提醒读者这是个人判断吗？让理由接着上文走，拿掉会把意见说成事实的地方要留。"),
    ):
        starts = re.finditer(r"(?:^|[。！？])\s*(" + pattern + ")", text, re.M)
        leads = [match[1].rstrip("，,") for match in starts]
        if len(leads) >= 3:
            yield f"几处都从“{'、'.join(leads[:3])}”说起。{question}"

    staged = re.search(
        r"(?:你是不是也|你有没有|不知道你有没有)[^。！？\n]{0,28}[？?]\s*"
        r"(?:先别急|别急着|听我|且听|别慌|今天就来)", text)
    if staged:
        yield f"“{staged[0]}”在回答读者的疑问吗？如果只为让人往下看，试着从答案讲起。"
    ending = re.search(
        r"(?:让我们|让大家)(?:一起|共同|一同)?(?:拭目以待|拥抱未来|期待更多可能|见证更多可能)"
        r"[^。！？\n]{0,22}[。！？!]?\s*$", text)
    if ending:
        yield f"“{ending[0].strip()}”换到别的文章也能用吗？停在上一句试读，别把作者真想说的祝愿删了。"


def prose_findings(visible: str):
    """Use the upstream detectors on unquoted body text, without a style score."""
    rows = [line if not re.match(r"^\s*(?:[#|>]|[-+*]\s|\d+[.、]\s)", line) else ""
            for line in visible.splitlines()]
    text = "\n".join(rows)
    yield from voice_questions(text)
    heavy = heavy_de_sentences(text)
    lead = next((m for p in LEFT_BRANCH_PATTERNS for m in p.finditer(text)), None)
    if heavy or lead:
        example = (heavy[0] if heavy else lead).group().strip("。！？ \n")
        yield f"“{example[:48]}”是不是读了很久才知道谁做了什么？试着让人和动作早点出现，条件别丢。"
    nouns = [m.group() for p in NOMINALIZATION_PATTERNS for m in p.finditer(text)]
    if len(nouns) > 1:
        yield f"“{nouns[0]}”和“{nouns[1]}”能直接说是谁怎么做的吗？是术语就保留。"
    counts, _ = opener_counts(prose_paragraphs(text))
    for opener, count in counts.most_common(1):
        if count >= 3:
            yield f"有{count}段都从“{opener}”说起。前一个动作已经把话带过来了，还需要每段都转一次吗？"
    cluster = metaphor_cluster(text)
    if cluster:
        hits, _ = cluster
        example = "、".join(dict.fromkeys(h[2] for h in hits))
        yield f"“{example}”说的都是眼前的实物吗？如果在用不同的比喻解释同一个意思，读者得来回猜。"


def parallel_phrases(visible: str):
    runs = anaphora_runs(visible)
    if runs:
        yield f"“{runs[0].group().strip()[:42]}”里几句用同样的开头。重复是在加重语气、添细节，还是只为排得整齐？"
