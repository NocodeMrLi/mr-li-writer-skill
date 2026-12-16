"""Shared checks for editorial residue, distinct from the subject of an article."""
import re

if __package__:
    from .human_writing import parallel_phrases, prose_findings
    from .quantity_context import quantity_notes
else:
    from human_writing import parallel_phrases, prose_findings
    from quantity_context import quantity_notes


# Check what was done to this article. Words such as "采集" or "模型" alone
# often describe a product, a method or a required disclosure.
PROCESS_LEAKS = (
    (r"根据用户提供的(?:素材|信息|资料|要求)|(?:以下|下面)是(?:为你|为您)?(?:整理好|生成|改写|撰写)的(?:文章|正文|稿件)",
     "把用户指令或交稿说明写进了文章"),
    (r"(?:本文|本篇|这篇文章|本稿|正文)(?:为|是|系)?(?:二创|二次创作|基于(?:原文|素材|链接)改写)|二创整理",
     "出现内部二创整理口径"),
    (r"(?:本次|此次|这次)(?:资料)?(?:检索|搜索|查询|整理)(?:结果)?(?:显示|发现|得到)|"
     r"(?:^|[。！？])(?:根据)?(?:检索|搜索)结果显示",
     "出现检索/搜索结果等生产过程表述"),
    (r"(?:本文|本稿|这篇文章|本篇(?:文章)?|以上内容|全文)(?:系|是)?(?:通过|由|使用|借助)"
     r"[^，。！？\n]{0,12}(?:AI|模型|提示词|脚本|爬虫)[^，。！？\n]{0,8}(?:撰写|整理|生成|改写|汇总)(?!的)",
     "出现稿件生成或整理说明，请核对是否为必须保留的披露"),
    (r"(?:^|[（(，。])(?:页面|资料|信息|数据)?(?:抓取|爬取|采集|检索)时间[：:]|"
     r"\d{4}\s*年\s*\d{1,2}\s*月\s*(?:抓取|爬取|采集|检索)(?:[，。)）]|$)|"
     r"(?:根据|本次|本文)(?:页面|资料|数据)?(?:抓取|爬取|采集)(?:到的|结果|页面|口径)",
     "出现后台资料处理口径"),
)


def process_leaks(text):
    """Return distinct reasons for reviewing production notes in reader copy."""
    text = prose_only(text, keep_headings=True)
    return [reason for pattern, reason in PROCESS_LEAKS if re.search(pattern, text, re.I | re.M)]


def prose_only(text, *, keep_headings=False, keep_inline=False, skip_references=False, boundary=None):
    """Exclude examples, quotations and reference entries from style heuristics."""
    lines = []
    fence = None
    references = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if fence:
            if re.fullmatch(re.escape(fence[0]) + "{%d,}" % len(fence), stripped.rstrip()):
                fence = None
            continue
        marker = re.match(r"`{3,}|~{3,}", stripped)
        if marker:
            if boundary is not None:
                lines.append(boundary)
            fence = marker.group()
            continue
        if re.match(r"^#{1,2}\s+", stripped):
            references = bool(re.fullmatch(r"##\s+(参考资料|References)\s*", stripped))
        if stripped.startswith(">") or (references and (skip_references or not keep_headings)):
            if boundary is not None and (not lines or lines[-1] != boundary):
                lines.append(boundary)
            continue
        if not keep_headings and stripped.startswith("#"):
            continue
        if not keep_inline:
            line = re.sub(r"`[^`]*`|“[^”]*”|「[^」]*」|\]\(https?://[^)]+\)", " ", line)
        lines.append(line)
    return "\n".join(lines).strip()


def transition_signals(text):
    """Flag editorial asides for a contextual reread. Never remove prose by pattern."""
    body = re.sub(r'"[^"\n]*"', " ", prose_only(text))
    pattern = re.compile(
        r"(?:这|那)(?:条|则|篇)(?:新闻|消息|报道)(?:本身)?(?:很小|不大|很短|没什么爆点)"
        r"|(?:没(?:有)?(?:什么)?爆点|几句话就(?:能)?(?:讲|说)完了)"
        r"|(?:先报(?:一下)?(?:数字|数据)|翻译成人话|先看账本)[：:]"
        r"|(?:这|那)?(?:几个字|句话|一行|一项|一点|一处|一组数)(?:很|也|更)?值得(?:多看一眼|停一下|多想|细品|琢磨)"
        r"|(?:数字|数据|跑分|成绩|比例|成本|判断|细节|[这那]个\s+|[一二三四五六七八九十百千万]+分之[一二三四五六七八九十]+)"
        r"\s*(?:都|本身|很|更|也)?值得(?:多|先)?(?:停一停|停一下|停下来|多看一眼|多说两句|记住|细品|琢磨|多想一下)"
        r"|我(?:却|倒|想)?(?:在|要在)?[^。！？\n]{0,22}(?:几个字上|句话上|段话之间|数字上)停(?:了|一下|一停)"
        r"|我(?:最|更|倒)?想(?:先)?(?:说|聊|讲)的(?:却)?是(?:一个人|一件事|一个数字|一个细节)[。！]"
        r"|按下不表|数字自己会(?:讲|说话)|(?:把|将)那[^。！？\n]{0,12}按下的[^。！？\n]{1,8}放回来"
    )
    return list(dict.fromkeys(m.group().strip() for m in pattern.finditer(body)))


def table_header(rows, index):
    if "|" not in rows[index] or index + 1 >= len(rows):
        return False
    return bool(re.fullmatch(r"\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?", rows[index + 1].strip()))


def repeated_explanations(visible):
    """Catch a heading or table restated in nearby prose, regardless of topic."""
    rows = [row.strip() for row in visible.splitlines() if row.strip()]
    for i, row in enumerate(rows[:-1]):
        following = rows[i + 1]
        if not (row.startswith("#") or following.startswith("#") or "|" in row + following):
            # A local edit can copy the preceding passage into the next paragraph.
            shared = re.match(r"(?:[^。！？]+[。！？]){2}", following)
            if shared and len(shared[0]) >= 18 and row.endswith(shared[0]):
                yield f"“{shared[0][:26]}”连续出现在上段末尾和下段开头。是有意呼应，还是改稿时多贴了一遍？"
        headline = i == 0 and row.startswith("# ") and len(rows) >= 3
        if ((headline or re.match(r"^#{2,6}\s+", row)) and not row.endswith(("?", "？"))
                and not following.startswith("#") and not table_header(rows, i + 1)):
            title = re.sub(r"\W+", "", row)
            first, *ending = re.split(r"([。！？!?])", following, maxsplit=1)
            # Allow clauses in a different order. Never treat a question as a repeated answer.
            first = "" if ending and ending[0] in "?？" else re.sub(r"\W+", "", first)
            pairs = {title[j:j + 2] for j in range(len(title) - 1)}
            if 6 <= len(title) <= 60 and 0 < len(first) <= 2 * len(title) and (
                    sum(pair in first for pair in pairs) >= 0.75 * len(pairs)):
                if headline:
                    if len(title) >= 16 and len(first) <= 1.45 * len(title):
                        yield (f"题目“{row[2:]}”和开头几乎只换了语序。读到正文有没有多知道一点？"
                               "如果开头在交代必要背景就留下，优先把题目写短，别为求变化添出情节。")
                else:
                    yield f"“{row.lstrip('# ')}”和下一句说法很接近。正文能不能直接讲新增的信息？"
        if table_header(rows, i):
            end = i + 2
            while end < len(rows) and "|" in rows[end] and not rows[end].startswith("#"):
                end += 1
            figures = r"\d+(?:\.\d+)?[%％]?"
            numbers = set(re.findall(figures, " ".join(rows[i + 2:end])))
            for near in rows[max(0, i - 1):i] + rows[end:end + 1]:
                if len(numbers.intersection(re.findall(figures, near))) >= 3:
                    yield f"“{row[:45]}”和旁边一段用了几个相同的数字。核对它们是不是同一组数，正文还有没有补充有用的信息。"
                    break


def repeated_rhythm(visible):
    """Suggest reading runs aloud, including those split across paragraphs."""
    previous = ""
    streaks = [0, 0]
    reported = False
    for line in visible.splitlines():
        if not line.strip():
            continue
        if line.startswith("#") or "|" in line or line.strip() == "—":
            previous, streaks, reported = "", [0, 0], False
            continue
        for clause in re.split(r"[，；。！？、,;!?]", line):
            clause = clause.strip()
            if not clause:
                continue
            if len(clause) < 4:
                previous, streaks, reported = "", [0, 0], False
                continue
            for side, edge in enumerate((slice(0, 2), slice(-3, None))):
                same = clause[edge] == previous[edge] and re.fullmatch(r"[一-鿿]+", clause[edge])
                streaks[side] = streaks[side] + 1 if same else 0
            if max(streaks) >= 2 and not reported:
                yield (f"“{previous[:25]}”附近几句节奏很像。读到第三句还有新的意思或情绪吗？"
                       "只为排得整齐才加的话可以省。确有区别的内容、作者有意的重复和原话都要留。")
                reported = True
            if not any(streaks):
                reported = False
            previous = clause


def article_context_notes(visible):
    """Review distant passages together. Signals alone never justify an edit."""
    rows = [r.strip() for r in visible.splitlines() if r.strip()]
    if not rows:
        return
    # Count distinct enumerations, not the items inside a list or measurements.
    groups = {}
    for row in rows:
        if "|" in row or re.match(r"^(?:[-*+] |\d+[.、])", row):
            continue
        for m in re.finditer(
            r"(?<![\d.])(?:[两二三四五六七八九]|[2-9])(?:道|条|处|个|件|段|步|组|类|问)"
            r"(?!月|小时|星期|工作日|人[，。]|百分点|年度)[一-鿿]{0,5}", row
        ):
            if row.startswith("#") or len(row) < 32 or re.search(
                r"我把|整理|分成|压成|先看|按顺序|逐[项条]|下面|分别|这篇", row
            ):
                groups.setdefault(m[0][:2], row[:42])
    if len(groups) >= 3:
        examples = " / ".join(dict.fromkeys(list(groups.values())[:3]))
        yield f"文中几次换了分类（{examples}）。逐项看是否便于查找，还是给同一件事反复起名字。"

    # Track changes in certainty across distant sentences. Equal digits alone
    # do not establish a common denominator, so ask instead of declaring an error.
    qualified = {}
    warned = False
    for sentence in re.split(r"[。！？；\n]", visible):
        for m in re.finditer(r"(?<![\d.])\d+(?:\.\d+)?(?:[%％]|万|亿)?", sentence):
            value = m[0]
            before = sentence[max(0, m.start()-32):m.start()]
            after = sentence[m.end():m.end()+18]
            if re.search(r"估算|预计|推测|估计|大概|约为|大约|不到|可能|暂定|至多", before):
                qualified.setdefault(value, sentence.strip()[:56])
            elif (value in qualified and len(value) > 1 and
                  re.search(r"确定|就是|保证|至少|每月|每年|固定|额度|上限|底线|肯定|一定", before + after)):
                yield (f"前文“{qualified[value]}”带有限定，后文“{sentence.strip()[:56]}”"
                       f"又提到 {value}。是同一个数吗？请核对估计、适用范围和承诺有没有混淆。")
                warned = True
                break
        if warned:
            break

    # An announced reaction followed by a rebuttal is different from attributed speech.
    intro = "\n".join(rows[:8])
    imagined = re.search(
        r"(?<![我他她])(?:看完|听完|看到这|读到这|说到这|你可能|你一定|很多人|有人可能)"
        r"[^。！？\n]{0,18}(?:想|以为|觉得|问|念头|第一反应)[^。！？\n]{0,24}", intro
    )
    if (imagined and not re.search(r"[我他她]", imagined[0].split("，")[0])
            and re.search(r"其实|我倒|恰恰|正好相反|误判|误区|事实[却是]", intro[imagined.end():][:85])):
        yield f"“{imagined[0]}”有真实依据吗？如果只为了接下来的反驳，试着直接说你了解的事。"

    # A checklist may be useful on its own. Compare its wording with earlier prose,
    # not with adjacent entries, code, table separators or quoted material.
    bullet = re.compile(r"^(?:[-*+]\s+|[☐□]|\d+[.、]\s*)")
    def phrases(line):
        return set(re.findall(r"(?=([一-鿿]{4}))", line))

    earlier = set()
    matches = {}
    for line in rows:
        if bullet.match(line):
            common = phrases(line) & earlier
            if common:
                matches.setdefault(min(common, key=line.index), line[:32])
        else:
            matches.clear()
            if not line.startswith("#"):
                earlier.update(phrases(line))
        if len(matches) >= 3:
            yield ("清单中有几项和前文重复（" + " / ".join(matches.values()) +
                   "）。读者需要单独拿着它办事吗？需要就保留，否则合在一处讲。")
            break


def recurring_voice_notes(article, recent):
    """Notice a repeated approach in distinct, explicitly provided drafts."""
    def narration(text):
        visible = prose_only(text, skip_references=True)
        visible = re.sub(r'"[^"\n]*"|『[^』]*』|‘[^’]*’|\*\*|__', "", visible)
        return "\n".join(line.strip() for line in visible.splitlines()
                         if line.strip() and not re.match(r"^\s*(?:文\s*[｜|]|!\[|[|<])", line))

    if not recent:
        return
    if not isinstance(recent, (list, tuple)) or not all(isinstance(t, str) for t in recent):
        raise ValueError("往期稿件请用文本列表或元组")
    current = narration(article)
    patterns = (
        (r"^(?:不妨|比如|试着)?(?:假设|假如|设想一下|想象一下|试想)",
         "假设开场。能从眼前的选择或已有记录说起吗？需要设例时，仍得让人知道它是假设。"),
        (r"^(?:你有没有|你是不是|你是否|不知道你有没有|有没有过)[^。！？\n]{1,50}[？?]",
         "向读者提问开场。哪篇确实需要读者先回想一下，哪篇可以直接给答案？"),
        (r"(?:^|[。！？\n])(?:写在最后[，：。]?|最后(?:我)?(?:再)?(?:想说|说一句|说一声))[^\n]{0,85}$",
         "提醒读者要收尾了。把末段放回上一段试读，提醒本身有用就留。"),
    )
    comparisons = {narration(text) for text in recent} - {"", current}
    for pattern, question in patterns:
        if re.search(pattern, current) and sum(bool(re.search(pattern, row)) for row in comparisons) >= 2:
            yield "本篇和至少两篇对照稿都用" + question


def plain_language_notes(text):
    """Return contextual questions, never edits. Include headings and table cells."""
    visible = prose_only(text, keep_headings=True, skip_references=True, boundary="—")
    visible = re.sub(r'"[^"\n]*"|『[^』\n]*』', " ", visible)
    visible = re.sub(r"\*\*|__", "", visible)
    silence = re.search(r"咽(?:了)?回去|没(?:有)?说出口|没(?:有)?问出口|没(?:有)?发出去", visible)
    if silence:
        after = visible[silence.end():silence.end() + 170]
        reply = re.search(r"接(?:了|着|上|过)?一句|回(?:了|过)?一句|回答(?:道|说|了)|追问(?:道|说|了)", after)
        if reply and not re.search(r"说了|告诉|问了|发了|开口|听见|听到|看见|聊到|提起", after[:reply.start()]):
            yield (f"前面写“{silence[0]}”，后面却有“{reply[0]}”。对方听见或看见了什么，"
                   "能接上这句话？若已换了场景，让读者跟得上。")
    yield from article_context_notes(visible)
    yield from repeated_explanations(visible)
    rhythm = list(repeated_rhythm(visible))
    if rhythm:
        yield from rhythm
    else:
        yield from parallel_phrases(visible)
    yield from prose_findings(visible)

    if not re.search(r"([把被从将给在对向])\1", text):
        return
    # Keep the start of a quoted object visible without inspecting the words inside it.
    openings = "“‘「『\"'《〈"
    copy = re.sub(
        r"(`+)[^\n]*?\1|\]\(https?://[^)]+\)"
        r"""|“[^”]*”|‘[^’]*’|「[^」]*」|『[^』]*』|"[^"\n]*"|'[^'\n]*'|《[^》]*》|〈[^〉]*〉""",
        lambda match: match[0][0] if match[0][0] in openings else "—",
        prose_only(text, keep_inline=True),
    )
    for match in re.finditer(
        r"(?:^|[，。！？；,.!?;])[ \t]*(?P<word>[把被从将给在对向])(?P=word)[ \t]*"
        rf"(?:[{openings}]|(?P<amount>[0-9０-９零〇一二两三四五六七八九十百千万亿]+"
        r"(?:分钟|小时|个月|[个名位人份张本家场项次元条件册批节套辆台年月日点分秒局])))",
        copy,
        re.M,
    ):
        word = match["word"]
        tail = copy[match.end():]
        # In these constructions, 把把 can mean every round and 将将 can mean barely enough.
        if match["amount"] and (
            (word == "把" and re.match(r"(?:都|全|也)", tail))
            or (word == "将" and re.match(r"(?:就|才|而已|[，。！？；,.!?;]|$)|[^，。！？；,.!?;\n]{0,5}够", tail))
        ):
            continue
        yield f"这句开头的“{word * 2}”是有意重复，还是删接时多留了一个字？"


def headline_quote_notes(source, headline):
    """Read the words just before an excerpt, even in an otherwise accurate title."""
    if headline.startswith("#"):
        source = re.sub(r"\s+", "", source)
        title = re.sub(r"[\s*]", "", headline)
        qualifiers = r"可能|也许|或许|预计|有望|未必|暂时|不再|不一定|不能|不会|不打算"
        for quoted in re.finditer(r"“([^”]{3,32})”|「([^」]{3,32})」", title):
            phrase = quoted[1] or quoted[2]
            if re.search(qualifiers, title[max(0, quoted.start() - 10):quoted.end()]):
                continue
            original = re.search(rf"(?:{qualifiers})[^。！？；，：“”]{{0,6}}{re.escape(phrase)}", source)
            if original:
                yield (f"标题摘引“{phrase}”，原文有“{original[0]}”。"
                       "截短后有没有把可能性写成决定，或改变原意？")
                break


def personal_claim_notes(source, article):
    """Point out first-person claims to verify, including dates on a new action."""
    seen = set()
    first_person = "我" in article
    for line in re.split(r"(?<=[。！？])|\n", article):
        if re.search(r"假如|如果|要是|[？?]", line):
            continue
        for clause in re.split(r"[，；,;]", line):
            clause = clause.strip()
            if not clause or clause in source or clause in seen:
                continue
            reason = ""
            if re.search(r"我.{0,12}(?:故意|特意|有意|刻意|本想|打算|留了.{0,8}余地|没.{1,6}过)", clause):
                reason = "这是本人说过的打算或经历吗？没提到做过，不等于没做过。"
            elif first_person and re.search(
                r"(?:[一二三四五六七八九十0-9]{1,2}月|昨[天晚]|上周[一二三四五六日天]?).{0,5}"
                r"(?:报[名到]|加入|入[职学群队]|认识|见面|搬[家来]|签约|开业)", clause
            ):
                reason = "这个时间修饰哪件事？相邻的两件事未必发生在同一天。"
            if reason:
                yield f"“{clause[:72]}”{reason}"
                seen.add(clause)
                if len(seen) == 3:
                    return


def participation_notes(source, article):
    """An invitation or a reservation alone does not locate a participant."""
    pairs = (
        (r"(?:留|订|预留|安排).{0,14}(?:座位|位子|座席|位置|排的座)", r"(?:坐在|坐到|落座|入座)"),
        (r"(?:订|留|安排).{0,10}(?:住宿|酒店|房间|旅馆|宾馆)", r"(?:住进|入住|住在)"),
        (r"(?:受邀|获邀|邀请|获准参加|获得名额)", r"(?:出席了|参加了|到场了|去了现场)"),
    )
    for setup, action in pairs:
        if not re.search(setup, source):
            continue
        seen = set()
        for sentence in re.split(r"(?<=[。！？])|\n", article):
            if re.search(r"如果|要是|假如|假设|[？?]", sentence):
                continue
            for clause in re.split(r"[，；,;]", sentence):
                clause = clause.strip()
                match = re.search(action, clause)
                if not match or clause in source or clause in seen:
                    continue
                if re.search(r"可能|是否|未必|并未|尚未|[没未不](?:有|能|会)?$", clause[:match.start()]):
                    continue
                yield (f"“{clause[:72]}”写的是实际发生的动作。"
                       "材料里除了邀请或安排，有人确认当事人照做了吗？核对人和地点，不要替他补上这一步。")
                seen.add(clause)
                if len(seen) >= 3:
                    break
            if len(seen) >= 3:
                break


def source_notes(source, article):
    """Point the editor to changes in scope. Absence of a match is not proof."""
    def chunks(text):
        return set(re.findall(r"(?=([一-鿿]{3}))", text))

    source = re.sub(r"\s+", "", source)
    visible = prose_only(article, keep_headings=True, keep_inline=True, skip_references=True)
    rows = [s.strip() for s in visible.splitlines() if s.strip()]
    if not rows:
        return
    yield from participation_notes(source, visible)
    yield from personal_claim_notes(source, visible)
    yield from headline_quote_notes(source, rows[0])
    yield from quantity_notes(source, visible)
    for token in re.finditer(r"(?<=[一-鿿])\s+([a-z]{5,})\s+(?=[一-鿿])", visible):
        if token[1] not in source:
            yield f"正文突然换成了“{token[1]}”。是必要的外文用语，还是一句中文没写完？"
    for day in re.findall(r"\d{1,2}月\d{1,2}日", re.sub(r"\s+", "", rows[0])):
        if re.search(r"(?:暂定|预计|拟于|计划|或于).{0,6}" + day, source) and not re.search(
            r"暂定|预计|拟于|计划|或于|[?？]", rows[0]
        ):
            yield f"来源中的 {day} 还没定，标题有没有让人当成已经确定？"
    if re.search(r"只(?:带|有|用|剩|需|要)|唯一|一定|全靠|全都|离不开|来不及", rows[0]):
        yield f"题目“{rows[0][:50]}”说得很满。原文能排除其他可能吗？"
    if len(rows) > 2:
        last = chunks(rows[-1])
        common = last & chunks(" ".join(rows[1:-1]))
        if len(common) >= 5 and len(common) >= len(last) * .35:
            yield f"结尾“{rows[-1][:42]}”和前文有好几处相同。重提时多了什么？"
    for quote in re.findall(r'(?:说|表示|坦言|答道|问我)[：，]?\s*[“「"]([^”」"\n]{5,})[”」"]', visible):
        if re.sub(r"\s+", "", quote).rstrip("。！？") not in source:
            yield f"在材料里没找到整句“{quote[:48]}”。确认原话，转述请去掉引号。"
    for row in rows:
        if any(label in source for label in ("演示", "试验", "试点", "测试")) and re.search(
            r"也会|都会|只会|必然|保证|肯定|一定会|每次都", row
        ) and re.sub(r"\s+", "", row) not in source:
            yield f"“{row[-58:]}”是在复述一次观察，还是在保证下次也一样？"
            break
    # Compare continuous spans outside quotations, without quadratic full-text matching.
    narrative = prose_only(article, skip_references=True, boundary="—")
    runs = re.finditer(r'[^\s]{64,}', re.sub(r'["『][^"』\n]+["』]', " ", narrative))
    samples = (m[0][pos:pos + 64] for m in runs for pos in range(0, len(m[0]) - 63, 16))
    copied = next((part for part in samples if part in source), None)
    if copied:
        yield f"“{copied[:28]}…”有一长段与材料相同。是作者口述、必要引文，还是把别人的报道当成自己的话了？"
    # A last observation in first-person material can change the entire story.
    ending = re.split(r"[。！？\n]", source.rstrip("。！？"))[-1]
    if re.search(r"我|我们", ending) and len(chunks(ending)) >= 6 and not chunks(ending) & chunks(visible):
        yield f"原材料最后的“{ending[:48]}”在文中还看得出来吗？看看删掉后意思有没有变。"
