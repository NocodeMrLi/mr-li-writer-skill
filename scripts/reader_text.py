"""Shared checks for editorial residue, distinct from the subject of an article."""
import re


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
