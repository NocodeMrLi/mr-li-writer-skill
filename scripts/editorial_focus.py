"""Select a reading question for the material. No section plan or stock sentences."""

import re


_LIMITED = re.compile(
    r"口述|随笔|回忆|逐字|原样|只改|润色|摘录|摘要|简讯|快讯|转述|翻译|(?:不加|不要|无需).{0,4}(?:评价|观点|评论|分析)"
)


def release_context(brief, source):
    """Keep relevant history available before selecting a single news excerpt."""
    if _LIMITED.search(brief):
        return ""
    text = re.sub(r"https?://\S+", "", brief + "\n" + source)
    if not (re.search(r"更新|升级|新版本|新版|推出|发布|上线|首发|新增|首次支持|开放公测", text)
            and re.search(r"模型|软件|客户端|应用程序|数码产品|插件|系统版本|新功能|智能体|支持.{0,8}操作|\b(?:API|App|Agent|SDK)\b", text, re.I)):
        return ""
    return ("读者原来怎么做？已有先例会改变判断就说清它。这次到底替谁省了什么麻烦，哪一步仍得自己来？"
            "比较同一件事，分清是哪个环节、谁的条件。用不着把配置全讲一遍。不凭记忆补竞品，不凭演示断言首创或更好用。")


def news_judgment(brief, source):
    """Invite an inference only when the assignment leaves room for one."""
    if _LIMITED.search(brief):
        return ""
    if not (re.search(r"选题|尽调|解读|评论|分析|观点", brief)
            or (re.search(r"文章|公众号|报道|新闻", brief)
                and re.search(r"链接|https?://", brief + "\n" + source))):
        return ""
    return ("哪件事最能改变读者原有的看法？把它对具体的人有什么影响说清楚。"
            "讲理由时留下反例和条件。只有故事就讲好故事，别替当事人发感慨。")


def focus(brief, source):
    if re.search(r"口述|随笔|回忆", brief) and "我" in source:
        return ("保留讲述人自己的话和原来的眼光。一个人后来怎么做，常能看出他改了主意。"
                "讲到这个动作就可以停。别替他补当时心里想什么，也别给笑话配解释。")
    # An explicit audience or form outranks an incidental price or time in the notes.
    form = re.sub(r"(?:不要|无需|避免|别用|不用|禁止)[^。！？\n，,；;]*", "", brief)
    if re.search(r"致辞|致词|发言稿|直接念|上台讲|祝酒词|台上说", form):
        return ("照着念给在场的听众。称呼和打趣要合彼此的关系，"
                "祝愿也能接上前面那件小事吗？作者只私下告诉你的缘由，不可在台上替他公开。")
    if re.search(r"人物特写|写人物|人物短文|人物稿|人物小传|人物通讯", form):
        return ("人物自己哪句话能让人听出他的脾气？把说这话的缘由讲清楚。"
                "记者的观察和当事人的原话各有来处，别替他想，也不把履历挨个抄完。")
    if re.search(r"文化版|文艺版|体育版|文艺评论|文化报道|体育报道|现场特写", form):
        return ("这篇稿子让没在场的人也能看懂哪一刻？用现场的一个难处或一次选择讲清来龙去脉。"
                "读者能从那句话听出什么？只有核实过的动作才写进现场。")
    if re.search(r"新闻短[文稿]|本地新闻|消息稿|新闻消息|快讯|简讯", form):
        return ("看清这次新闻更新了什么。办事消息先写影响选择的变化。报道一件事，就把最值得听的那一段讲清楚。"
                "把时间、适用范围和原话放到对应的事情旁边。采访日、见报日和引语中的相对日期分开算。"
                "现场细节能解释为什么有人在乎，就把它和这个人说的话接在一起。")
    if re.search(r"通知|公告|客户提醒|店铺动态|办事指南", form) and not re.search(r"分析|评论|解读", form):
        return ("读者只看头两行能判断要不要做点什么吗？分别写清谁在什么时候做、费用按什么算。"
                "把不同选项和各自的条件放在一起，未知的安排留待确认。")
    if "我" in source and re.search(r"原作者|第一人称|亲历|趣事|好笑|幽默|家书|回信|来信|写封信|专栏|复盘|我的经历", form):
        return ("想想自己会怎样把这件事讲给对方听。保留讲述人承认自己没弄明白、说漏嘴或偏心的原话。"
                "现在回想起来的判断可以直说。当时的打算、问过谁或没做过什么，都得是本人说过的。"
                "同一段里有几件事，日期只跟着材料里那件事走。")
    context = release_context(brief, source)
    if context:
        # Extra sources often contain unrelated hours, fees and sign-up links.
        # An actual comparison requested by the user still gets its own cue.
        if re.search(r"测试|跑分|实测|评测", brief):
            return context + "别把单项测试当作整件事的效果。"
        if re.search(r"费用|价[格钱]|成本|计费", brief):
            return context + "单价之外还得看做完同一件事实际用了多少。"
        return context
    angle = news_judgment(brief, source)
    if angle and len(re.findall(r"https?://", source)) > 1:
        return angle
    hints = []
    if re.search(r"时刻|提前|延后|改到|推迟|改成|改为|调整|截至|截止|关闭", source) and re.search(
            r"[零〇一二三四五六七八九十两0-9]+(?:点|时(?!间)|分钟)|[0-9][:：][0-9]|上午|下午|首班|末班", source):
        hints.append("把每个时间放回它对应的动作。最早和最晚两种情况都走一遍，"
                     "按原先的安排还能赶上吗？一环改了，下一环会不会跟着变？"
                     "时间没定时别建议读者靠碰运气去验证，提醒他出门前具体向谁确认什么。")
    if re.search(r"抽成|佣金|手续费|服务费|每单|每笔", source) and re.search(
            r"售|卖|销量|销售额|收入|收款|营业|利润|成本", source):
        hints.append("同一个人能买好几次，一笔交易也可能有好几件货。总共卖出多少和比以前多卖多少，"
                     "哪个才包含这部分销量？钱从收入里扣，利润还要看成本。"
                     "想查清原因，现有记录能查出什么，哪些得以后另记再比？")
    if re.search(r"测试|测得|实测|测了", source) and re.search(r"支持|版本|新版|旧版|升级|兼容|更新", source):
        hints.append("只测了哪个环节，使用者在意的又是哪一步？想一个他常做的操作，"
                     "把实际选择和理由放到那次操作里讲。别按发布说明逐项报幕。")

    if re.search(r"单价|每百万|每公斤|每千瓦时|每人次|每小时|按量", source):
        hints.append("价目表只告诉你每单位多少钱。比较同一件事最后花多少，要知道各自实际用了多少。"
                     "不同付费方式各自解决什么问题？想想拿一件常做的事分别试过，才能看出什么。")
    if re.search(r"同一|一起|合计|总额|共用|平均", source) and re.search(r"成本|收款|营业|分摊|营收|支出|收入", source):
        hints.append("总数能不能看出其中一个人或一道工序的变化？把你建议的办法实际算给自己看，"
                     "留意本来就会发生的收入和支出，混在一起量看不出的部分不要硬分。")
    if re.search(r"工时|上班|加班|一周|工作时间|花在|耗在", source) and re.search(r"工作(?!室)|工时|上班|加班|同事|员工|下属", source):
        hints.append("谈一个人的工作，看看他花在每件事上的时间有没有算进去。"
                     "别替当事人安排一场谈话，别替同事猜心思。读者在做同样的事时能怎样判断？")
    if re.search(r"报名|办理|预约|入场|到场|开放时间|活动通知|活动地点|参加活动", source):
        hints.append("读者照着这篇文章出门，最可能在哪一步白跑？想清他那天能办什么，哪件事还没确定。")
    if re.search(r"演示|试验|试点|试行", source):
        hints.append("这一次看见的过程能说明什么？以后是否都如此，要看有没有明确规定。")
    return "\n".join(hints[:2]) or angle


def strip_echo(article, guidance, source, keep=()):
    """Only remove literal complete internal instructions, never source language."""
    sentences = re.findall(r"[^。！？\n]+[。！？]", guidance)
    for sentence in sentences:
        if len(sentence) < 12 or sentence in source or any(s in sentence or sentence in s for s in keep):
            continue
        article = re.sub(r"(?m)(^|[。！？])[ \t]*" + re.escape(sentence), r"\1", article)
    return article.strip()
