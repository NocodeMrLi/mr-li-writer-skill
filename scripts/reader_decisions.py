"""Questions for the editor, never automatic replacements or publication scores."""
import re


def decision_notes(source, article):
    # Attribute real reactions to participants, not to an imagined audience.
    for m in re.finditer(
        r"(?:不少|好多|很多|许多|一群|大批|有些|有位|有个|有读者|有人|大家|网友)"
        r"[\u4e00-\u9fff]{0,7}?(?:来问|留言|都说|反映|私信|吐槽|发来|问过|问了|问[：:])", article
    ):
        if m[0] not in source and not re.search(
            r"如果|假如|万一|可能|也许|会不会|要是|比如", article[max(0, m.start()-10):m.end()]
        ):
            yield (f"“{m[0]}”确有其事吗？委托说读者关心什么，不等于已经有人来问。"
                   "没有出处就把事情本身讲清楚，别加一群人的反应。")
            break

    if re.search(r"提前|推迟|延后|改为|改到|改成|调整|变更|试行", source):
        for m in re.finditer(
            r"[^。！？\n]{0,22}(?:按(?:照)?(?:原|以往|平时|往常|老)|照旧|照常|"
            r"(?:提前|晚到|留出|多等)[零〇一二两三四五六七八九十百\d到至]+(?:分钟|小时|天))[^。！？\n]{0,22}",
            article,
        ):
            if m[0] not in source:
                yield (f"把“{m[0]}”代入变更后的时间。按旧时间去，会不会已经来不及？"
                       "有何依据保证留的时间够用？未经证实的时间不要拿来指路。留意没变的项目。")
                break

    if re.search(r"成本|净赚|挣|收入|赚|利润|赔本", article) and re.search(
            r"抽成|手续费|营业额|流水|销售额|收款|营业收入", source):
        yield ("账上收了多少钱，能不能说明赚了多少？除去手续费还有没有别的开销？"
               "哪一项证据能支持建议，哪一项还得实际去查？别把销量当钱算，也别把实收当利润。")

    for m in re.finditer(r"([把将给向从对在让][一-鿿]{1,4})\1", article):
        if m[0] not in source:
            yield f"“{m[0]}”是接句时重复粘贴，还是作者有意这样说？"
            break

    for m in re.finditer(
        r"(?:^|[。！？\n])[ #*]*(?P<cue>[^。！？\n]{0,22}(?:"
        r"(?:数字|数|比例|数据|跑分|个字|几个字|这句话|[0-9]+%|分之[一二三四五六七八九十]+)"
        r"[^。！？\n]{0,9}(?:值得|看仔细|停一|留意|琢磨|掂量|拆开|细品)|"
        r"(?:材料|资料|原文)里(?:说清|只有|没有一句)|"
        r"(?:新闻|消息|事情)[^。！？\n]{0,5}(?:很小|爆点|几句话|不复杂|不算复杂)"
        r")[^。！？\n]{0,20})", article
    ):
        if m['cue'] not in source:
            yield (f"连着下文读“{m['cue']}”。是在解释这件事，还是在评价材料、安排读者怎么读？"
                   "标题可以直说谈什么。跳过去意思和语气都没变就删，真的有疑问就把问题讲明白。")
            break

    if re.search(r"平均|均值|人均|户均|中位数", article):
        for m in re.finditer(r"(?:每(?:一)?(?:个人|[人户家店个名位笔单])|人人|家家|全都|所有)[^。！？\n]{0,24}", article):
            if m[0] not in source and re.search(r"平均|均值|人均|户均|中位数", article[max(0,m.start()-90):m.start()]):
                yield (f"“{m[0]}”是在谈平均水平，还是断言每个人都这样？"
                       "哪怕平均数没变，有人多也有人少，跟记录矛盾吗？")
                break
