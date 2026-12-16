"""Select a reading question for the material. No section plan or stock sentences."""

import re


def release_context(brief, source):
    """Keep relevant history available before selecting a single news excerpt."""
    if re.search(r"口述|随笔|回忆|逐字|原样|只改|润色", brief):
        return ""
    text = re.sub(r"https?://\S+", "", brief + "\n" + source)
    if not (re.search(r"更新|升级|新版本|新版|推出|发布|上线|首发|新增|首次支持|开放公测", text)
            and re.search(r"模型|软件|客户端|应用程序|数码产品|插件|系统版本|新功能|智能体|支持.{0,8}操作|\b(?:API|App|Agent|SDK)\b", text, re.I)):
        return ""
    return ("假如读者早就用别的办法做过这件事，这次还有什么值得告诉他？有相关先例就把具体做法讲给他听。"
            "分清哪家产品、哪个版本、在什么条件下能用。不凭记忆补竞品，不凭演示断言首创或更好用。")


def focus(brief, source):
    if re.search(r"口述|随笔|回忆", brief) and "我" in source:
        return ("保留讲述人自己的话和原来的眼光。一个人后来怎么做，常能看出他改了主意。"
                "讲到这个动作就可以停。别替他补当时心里想什么，也别给笑话配解释。")
    context = release_context(brief, source)
    hints = [context] if context else []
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
    if not context and re.search(r"演示|试验|试点|试行", source):
        hints.append("这一次看见的过程能说明什么？以后是否都如此，要看有没有明确规定。")
    return "\n".join(hints[:2])


def strip_echo(article, guidance, source, keep=()):
    """Only remove literal complete internal instructions, never source language."""
    sentences = re.findall(r"[^。！？\n]+[。！？]", guidance)
    for sentence in sentences:
        if len(sentence) < 12 or sentence in source or any(s in sentence or sentence in s for s in keep):
            continue
        article = re.sub(r"(?m)(^|[。！？])[ \t]*" + re.escape(sentence), r"\1", article)
    return article.strip()
