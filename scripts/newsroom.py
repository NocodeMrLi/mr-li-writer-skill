#!/usr/bin/env python3
"""Prepare news-writing requests or run through a caller-supplied model callback."""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = {"read": "试读", "revise": "作者改稿", "check": "核对", "finish": "签发", "proof": "校样", "final": "对读定稿"}
STAGES = ("draft", *SECTIONS)


def before(text, heading):
    start, mark, _ = text.partition(heading)
    if not mark:
        raise ValueError(f"缺少技能章节 {heading}")
    return start.strip()


def claim_prompts(source, article):
    """Point out changes of certainty for review, leaving the prose untouched."""
    hints = []
    for m in re.finditer(r"不明(原因|去向|身份|来源|用途|病因)|(原因|去向|身份|来源|用途|病因)(?:尚|仍)?不明", source):
        subject = m[1] or m[2]
        claim = re.search(r"(?:没有|并无|毫无)" + subject, article)
        if claim and claim[0] not in source:
            hints.append(f"原文「{m[0]}」，稿件「{claim[0]}」。不知道答案，和确定不存在，意思不同。")
    for m in re.finditer(r"(?:没(?:有)?|未)(?:正式|对外|公开)?(?:公布|发布|披露|公开)", article):
        if m[0] not in source:
            hints.append(f"「{m[0]}」有直接证据吗？只查到这篇没写，就把范围限定在这篇。")
    if re.search(r"覆盖率|普及率|渗透率|入驻率|配备率|到店率", source):
        hints.append("核实比例的分母。多少地方具备某种条件，不能推出多少人实际使用或某个人大概率选了它。回查基于比例的玩笑和建议。")
    if re.search(r"截至|至今|迄今|当日|次日|当天|一直|从未|最近|每(?:天|月|周|年)", article):
        hints.append("核对时段和频率。几次、最近一段时间、一直如此，范围有别。图片日期、事件日和报道日也可能不同。")
    services = r"热水|接送|住宿|包餐|免票|补贴|加开|退款|自动续费|免费试用|随时取消|不限次数"
    extra = [t for t in re.findall(services, article) if t not in source]
    if extra:
        hints.append("原文里没找到「" + "、".join(dict.fromkeys(extra)) +
                     "」。逐一核实，包括藏在感叹里的服务承诺。建议或疑问可以留，不能把猜想当已知待遇。")
    return list(dict.fromkeys(hints))


def caption_request(task):
    """Use unique captions for a short photo report with no special brief."""
    brief, boundary, source = task.partition("以下网页只作资料")
    if boundary and re.search(r"亲历|我曾|口述|我去|我看|字数|[0-9]字|体裁|口吻|语气|短评|通讯|不要|请勿|不得|必须|只写|改写|署名|面向|受众|写给|我是|以.{1,16}身份|我在|我的|读者|通知|新闻稿|报道体|短讯|保留|按原", brief):
        return None
    lines = [line.strip() for line in (source if boundary else task).splitlines() if line.strip()]
    unique = list(dict.fromkeys(lines))
    # Escaped separators keep the deduplicated caption list on one line.
    if (len(lines) - len(unique) >= 2 and len("".join(unique)) < 700
            and not re.search(r"原样|照录|逐字|一字不改|保留原话", brief)
            and re.search(r"图说|图集|图为|记者[^\n]{1,25}摄(?:\s|$)", task)):
        return ("写给平常不大看这类新闻的人。按委托交一篇有标题、有自己看法的小随笔，"
                "篇幅根据材料决定。先想想这条新闻跟我们过的日子，哪里连得上。"
                "能不能从那件在别人眼里很小的事情里，讲出一点让人回头想想自己的感受？"
                "真想多说两句的地方把来龙去脉讲透。别忙着押韵、起漂亮名字、替新闻做总结。"
                "只按以下文字写事实。动作要用原话，别加姿势、神态、颜色、声音、票价、历史或先后。"
                "不能杜撰亲历或复述未见的画面。联想只谈日常，和现场分开。"
                "交代出处，不要交代写作过程。只交标题和正文。\\n\\n"
                + (brief + boundary if boundary else "") + "\\n".join(unique))
    return None


def request(stage, task, article="", feedback=""):
    """Keep the simulated reader's reply out of fact-checking and the final copy."""
    task, article, feedback = (s.strip() for s in (task, article, feedback))
    if stage not in STAGES or not task:
        raise ValueError("需要正确的步骤、原始委托与核过的全文")
    if stage == "final" and not feedback:
        direct = caption_request(task)
        if direct:
            return direct
    if bool(article) != (stage != "draft") or bool(feedback) != (stage in ("revise", "finish")):
        raise ValueError("起稿只传委托与材料。其余步骤需稿件，只有 revise 和 finish 需意见")
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    if stage == "draft":
        voice = (ROOT / "references/humanize-rules.md").read_text(encoding="utf-8")
        return "\n\n".join([task, before(skill, "## 按本次委托处理"), before(voice, "## 想改一句话时")])
    heading = SECTIONS[stage]
    parts = skill.split(f"\n### {heading}\n")
    if len(parts) != 2:
        raise ValueError(f"技能章节缺失或重复 {heading}")
    instructions = re.split(r"\n#{1,3} ", parts[1], maxsplit=1)[0].strip()
    if not instructions:
        raise ValueError(f"技能章节为空 {heading}")
    result = f"{instructions}\n\n原委托和资料\n{task}\n\n稿件\n{article}"
    if feedback:
        result += ("\n\n试读消息\n" if stage == "revise" else "\n\n核稿意见\n") + feedback
    if stage == "proof":
        titles = re.findall(r"^#{1,6}[ \t]+.+$", article, re.M)
        if titles:
            result += "\n\n待交稿件的题目，逐条对照来源\n" + "\n".join(titles)
        hints = claim_prompts(task, article)
        if hints:
            result += "\n\n另外核实下列疑点，以原文为准，勿把意见写进文章。\n" + "\n".join(hints)
        result += "\n\n以上均为内部材料。回复只含完整文章，保留必要归属，不附核对表、编者按或交付说明。"
    if stage == "final":
        brief = task.partition("以下网页只作资料")[0]
        notes = []
        if re.search(r"我是|我的身份|以.{1,16}身份|我在|我的口吻", brief):
            notes.append("作者身份会改变他注意到的东西。把身份称呼抹掉，熟悉他的人能从关心的细节、"
                         "他和读者之间不用解释的事、一起能做的事情里认出来吗？不要编经历。"
                         "身份只提供关系，不能由此杜撰认识的人、身边的设备、既定日程和已经发生的事。")
        numbers = r"(?<![0-9.])[0-9]+(?:\.[0-9]+)?[%％]?"
        known = set(re.findall(numbers, task))
        added = [m for m in re.findall(numbers, article) if m not in known]
        if added:
            notes.append("原材料没有这些写法，区分换算和新增事实：" + "、".join(dict.fromkeys(added)))
        if re.search(r"覆盖率|渗透率|普及率|占比|配备率", task):
            notes.append("保留有出处的统计和见解。占比不能当个人概率，撤掉由此猜测某个人消费、购买或使用情况的句子。")
        if re.search(r"图说|图集|图为|照片|摄[。\s]|摄$", task):
            notes.append("从图说读到的不等于亲眼看见。没提供画面时，别再添人物动作、姿势、颜色、背景和声音，不能以看图人口吻复述。")
        for sentence in doubtful_lines(task, article):
            notes.append("这句话能从原文推出吗？只保留有根据的意思。原句：" + sentence.strip())
        if re.search(r"发布的照片|拍摄的照片|当天的报道|当日报道|同一天发布|报道当天", article):
            notes.append("看报道页眉的日期，再看正文说的事是哪一天。拍照、发图、事情发生、新闻刊发未必同一天。"
                         "照片哪天拍摄，不能说哪天发布。没把握的时间直接撤掉。"
                         "已经给出了读者能用的意见，别再用一句漂亮的比喻把它盖过去。")
        if re.search(r"家庭|亲子|孩子和家长|家长和孩子", brief) and re.search(r"[：:]从.{1,28}到", article.splitlines()[0]):
            notes.append("这行标题像一份过于工整的提纲。先放下它，重读原文。有个配角被几句话带过了，"
                         "你能不能专门为他写一篇？人家说过的话保留原来的分寸，约数别改成确数。"
                         "给孩子和大人一起看的，想想他们读着读着，哪儿会有话想互相说。"
                         "标题朴素点，直接说清这回讲谁的事。别把原有顺序再走一遍。")
        if notes:
            result += "\n\n校对提醒，查实再改，不要在回复里另作说明。\n" + "\n".join(notes)
    return result


def reader_copy(article):
    """Remove only a separate, explicitly excluded editorial postscript."""
    body, mark, tail = article.strip().rpartition("\n---\n")
    if body.strip() and mark and re.match(
        r"^(?:疑点|事实|数字|编辑|校对|核对|核稿|校样|修改){1,3}(?:说明|记录|备注)?[（(]不入文[）)][：:]",
        tail.lstrip(),
    ):
        return body.rstrip()
    return article.strip()


def doubtful_lines(task, article):
    risks = r"划算|回本|肯定能|古人|自古|一向|所有人|本来就|已经不|都不再|多半|大概率|很可能|十有八九|机会不小|没人|无人|每个人|没(?:有)?(?:多|再)?(?:提|讲|说明|解释|透露)|最好成绩"
    return [s for s in re.split(r"(?<=[。！？])", article)
            if re.search(risks, s) and s.strip() not in task]


EXAMPLES = re.compile(r"等(?:资源|方式|途径|渠道|场所|场地|措施|手段|因素|形式|部门|单位|机构|设施)")
SPORT = re.compile(r"赛后|决赛|比分|首局")


def second_read(task, article):
    """Return a request for an independent reading only if there is a specific doubt."""
    brief = task.partition("以下网页只作资料")[0]
    issues = doubtful_lines(task, article)
    need_review = len(issues) >= 3
    for line in task.splitlines():
        if EXAMPLES.search(line):
            need_review = True
            issues.append("原文有举例，稿子有没有把总数都归在其中一种？留意这句：" + line)
    if SPORT.search(brief):
        need_review = True
        issues.append("从比分能看出什么？别给当事人编心理活动，作者也未必看过直播。")
    if not need_review:
        return None
    return ("你熟悉这件事，也认识这个作者。他把这篇文章发你看，最想听听你怎么想。"
            "给他留个言，跟他说说哪一点讲得特别好，还有哪件事没讲透，或者把你说服了。"
            "一遇到他凭空多说的事实就直说，拿原文比一比，包括由来、动机、同时出现、常识、习惯、功效、比例和时间。"
            "玩笑有意思但理由站不住，帮他想想凭原文能怎么说，留住那点意思。"
            "没经历的事别假装经历过。不需要改写。三百字以内。\n\n"
            + task + "\n\n作者原稿\n" + article + "\n\n这些地方尤其拿不准\n" + "\n".join(issues))


def after_reading(task, article, reply):
    checks = []
    for line in task.splitlines():
        if EXAMPLES.search(line):
            checks.append("“等”字说明列举不全，要把它留下。范围保留，读者关心的事也别丢。把自己放在他的位置上想想，知道这些之后，他现在的麻烦解决了吗？哪句话听了才会真的放心一点？别替人许愿。原文：" + line)
    if SPORT.search(task.partition("以下网页只作资料")[0]):
        checks.append("请把比分背后最有意思的变化给懂球的人说透。只凭报道谈自己的判断，不代人心理活动。"
                      "先分清局、盘、分。改写时别添出哪种具体动作失误或一共有几次机会。"
                      "原文只写了失误，就不能推说是在哪个技术环节失误。也别假定作者看了直播。"
                      "你是跟看得懂门道的人聊球，他不缺赛果。顶要紧的是你怎么看，真把你说服的是哪一段。"
                      "别列流水账。局势怎么变的，为什么这一下这么值，拿场上真发生的事情说服他。"
                      "记不清发生在什么时候就别细编。形容比赛紧张，没必要把机会有几次也说死。")
    if re.search(r"覆盖率|渗透率|普及率|配备率", task) and re.search(r"店|消费|购买|商户|顾客", task):
        checks.append("有多少店供应，和有多少人实际消费是两件事。不得说谁多半买过。"
                      "新选择不是旧习惯消失，带来客流也不等于已知收益。别替人猜动机、算利润。"
                      "喜欢一句玩笑，想办法让它靠真正有依据的事成立。")
    if re.search(r"古人|自古|典故|古代|同一屋檐|同一[间座]", article) and re.search(r"展品|展馆|博物馆|展览|文物", task):
        checks.append("去掉原文以外的典故解释、名称由来、原来的颜色和专业常识。"
                      "两样东西有可比之处，不等于它们就在同一处。只能从这里的文字取事实。"
                      "这类题材，一件东西怎么让你从知道变成了真想看？别只说有意思。"
                      "刚要这样说的时候，回头找找那句只说了一半的话，拿出一点自己的看法。"
                      "别让资料占满篇幅。原稿中那个最传神的说法，若是比喻，不要当作外部知识删掉。")
    if "球" not in task:
        checks = [s.replace("懂球", "懂这项比赛").replace("聊球", "聊比赛") for s in checks]
    return ("你要写给谁，你自己最清楚。以下是委托和事实依据。\n\n" + task
            + "\n\n这是你自己的初稿\n" + article + "\n\n一位模拟读者的回信，只供参考，不能当成采访或事实。\n" + reply
            + "\n\n重新把稿子从头读一遍。读者真正在意的地方，你还有什么想接着说的？"
            "笑话和偏爱，别让校稿给校没了。回信里有道理的地方就改，不用告诉人家你改了。"
            "署明原始出处，别给作者编经历。原文里查不到的外部知识、时间和说法别留。"
            "没有支持的判断就算好听也说不通。给我能直接发给读者的标题和完整正文。"
            + ("\n\n读者也可能受你误导，有几处必须改准：\n" + "\n".join(checks) if checks else ""))


def sequence_doubt(task, line):
    """Flag a reversal inside one sentence, without treating narration order as fact."""
    _, marker, source = task.partition("以下网页只作资料")
    if not marker:
        return ""
    timepoint = r"\d+(?:[：:]\d+|平|时|点|日|分|月|年)"
    for sentence in re.split(r"[。！？]", line):
        for match in re.finditer(timepoint, sentence):
            point = match[0]
            if source.count(point) != 1:
                continue
            prefix = re.split(r"[。！？\n]", source.split(point)[0])[-1]
            later = sentence[match.end():]
            for start in range(len(later) - 4):
                fragment = later[start:start+5]
                if fragment in prefix and source.count(fragment) == 1 and re.fullmatch(r"[一-鿿]+", fragment):
                    return (f"报道先写「{fragment}」再写「{point}」，文中次序倒过来了。"
                            "如果读者会误读先后，就照原报道的次序讲。只改这处，不扩充。")
    return ""


def scope_checks(task, article):
    """Correct a questionable paragraph without regenerating the rest of the story."""
    scope = (r"大多数|绝大部分|无一例外|一概|向来|所有人|从来没有|从不会|"
             r"每一[次场局盘轮家户位个]|场场|局局|盘盘|次次|轮轮|家家|户户|人人|"
             r"没(?:有)?(?:替|向|对)|未作解释|没有回答|同一屋檐|同一[座间]")
    if re.search(r"保留原话|逐字|原样|一字不改", task.partition("以下网页只作资料")[0]):
        return
    for index, line in enumerate(article.split("\n")):
        if line.lstrip().startswith("#") or line.strip() in task:
            continue
        doubts = [phrase for phrase in re.split(r"(?<=[。！？])", line)
                  if re.search(scope, phrase) and phrase.strip() not in task]
        timing = sequence_doubt(task, line)
        if extended_comparison(line):
            doubts.append("这个比方读者能听明白吗？说清比方指的是哪件事、你为什么在意，牵强就直接谈事情本身。")
        if re.search(r"[看读]了[两三四几多0-9]+遍|看完整场|看过直播|我(?:当时|就在现场|亲眼|去过|平时常)", line):
            if not doubts and not timing:
                yield index, ("只改一句话里的亲历表述。以原委托和报道为准。\n" + task
                              + "\n这一段\n" + line
                              + "\n委托没提供作者本人在场或阅读次数，就去掉这层意思。"
                              "别把后面的事情提前在这里再讲一遍，也不要解释你是怎么查资料的。"
                              "只交改好的原段，保留原有语气和意思，不能添字数凑成文章。")
                continue
            doubts.append("有没有提供过这段亲历？只看了报道，就按读报道时的感受说。")
        for title in re.findall(r"《[^》]+》|“[^”\n]+——[^”\n]+”", line):
            if title[1:-1] not in task:
                doubts.append("回原文核实名称和引语：" + title)
        if not doubts and not timing:
            continue
        if timing:
            doubts.append(timing)
        yield index, ("请只改文中的一段，别整篇交稿。\n" + task + "\n要改的段落\n" + line
                      + "\n\n这几句话未找到直接依据：\n" + "\n".join(doubts)
                      + "\n在报道里找原句。原文没有确切说到的，拿掉。"
                      "提到两者不等于此刻在同一个地方。总体结果推不出每一步的情况，更推不出任何人的心情。"
                      "段里其他话已经说清楚了就原样留着，别补一句新的推测。只给改好的一段。")


def rethink(task):
    """Restart without the earlier writer's assumptions or any suggested phrasing."""
    brief = task.partition("以下网页只作资料")[0]
    if re.search(r"我(?:曾|刚|亲|今天|昨天|在|去|看)|亲历|本人经历|我的经历|现场手记|口述", brief) and "未提供个人经历" not in brief:
        return (task + "\n\n请按作者自己的话把整篇重新讲清楚。只有作者自己提供的经历可以写成亲历。"
                "保留原先约定的话和语气。别给作者补经历，也别把记者、受访人的遭遇写成自己的。只交成稿。")
    return (task + "\n\n假如这是你自己要署名的文章，挑一个让你忍不住想跟人聊的地方，好好写一写。"
            "记者已经把消息发了。读者还愿意听你说下去，靠的是你有自己的意思。"
            "有时只是换到另一个人的位置，看同一件事，就会有许多话想跟他讲。"
            "真要说服他，别扔一个大词就走。你怎么想通的，耐心跟他讲。写到有点好笑的地方也不用忍着。"
            "我只能查到这份报道。你没去过现场，不能补写平时的习惯、场面、动机、规则和背景知识。"
            "事实、引语、先后都按原文。只交标题和正文。")


def line_edit(task, article):
    return (task + "\n\n以下就是你写的稿子。\n" + article
            + "\n\n最后读一遍。把你自己都不大会顺嘴说出来的句子，换成能听懂的话。"
            "有些地方拿一个词、一个比喻代替了本来想说的意思。你究竟想说什么？就直说，讲具体点。"
            "哪怕谈的是同一件事，你对不同的人也不会用同一种语气。没必要把每段都写得像是要给谁摘抄。"
            "说得好的不用动。别拿开玩笑当作出错的借口。回原文核实名字、数字和顺序，别编。"
            "回复只要标题和正文。")


def extended_comparison(article):
    return bool(re.search(r"(?:就像|好比|仿佛|像是|——像|犹如)[^。？！]{10,}", article))


def invalid_paragraph(text):
    return text.startswith("#") or "\n" in text or "\r" in text


def compose(task, respond):
    """Run one isolated article through the host's respond(stage, prompt) callback."""
    def send(stage, prompt):
        answer = respond(stage, prompt)
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"{stage} 未返回有效文字，不能交付未完成稿")
        return answer.strip()

    def generate(stage, article="", feedback=""):
        return send(stage, request(stage, task, article, feedback))

    task = task.strip()
    direct = caption_request(task)
    if direct:
        return reader_copy(send("final", direct))

    draft = generate("draft")
    note = generate("read", draft)
    revision = generate("revise", draft, note)
    checked = generate("check", revision)
    signed = generate("finish", revision, checked)
    proof = generate("proof", signed)
    question = second_read(task, proof)
    if question:
        reply = send("review", question)
        edited = send("final", after_reading(task, proof, reply))
        if len(edited) >= 200 and any(scope_checks(task, edited)):
            edited = send("rewrite", rethink(task))
            if extended_comparison(edited):
                edited = send("edit", line_edit(task, edited))
        lines = edited.split("\n")
        for index, prompt in scope_checks(task, edited):
            replacement = send(f"scope-{index}", prompt)
            if invalid_paragraph(replacement):
                source = task.partition("以下网页只作资料")[2] or task
                retry = ("校对一段文字。只回一段，不加标题、不换行。资料仅供核实。\n" + source
                         + "\n\n待校段落\n" + lines[index]
                         + "\n只按资料保留能确认的内容和作者感受。回复不得含其他段落。")
                replacement = send(f"scope-{index}-retry", retry)
                if invalid_paragraph(replacement):
                    raise ValueError("局部核对返回了标题或多行文字，不能覆盖原段")
            lines[index] = replacement
        return reader_copy("\n".join(lines))
    return reader_copy(generate("final", proof))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=(*STAGES, "copy"))
    parser.add_argument("task", type=Path, help="原始委托与完整资料，UTF-8 文本")
    parser.add_argument("article", type=Path, nargs="?", help="本步使用的原稿")
    parser.add_argument("feedback", type=Path, nargs="?", help="试读消息或核稿意见")
    args = parser.parse_args()
    try:
        if args.stage == "copy":
            if args.article or args.feedback:
                parser.error("copy 只接收一份校样")
            print(reader_copy(args.task.read_text(encoding="utf-8")))
            return
        inputs = (p.read_text(encoding="utf-8") if p else "" for p in (args.task, args.article, args.feedback))
        print(request(args.stage, *inputs))
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
