#!/usr/bin/env python3
"""Extract an inspectable article from an already fetched page. No network access."""
import argparse
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


class Article(HTMLParser):
    """Prefer explicit article bodies. Keep paragraph order, text and attributions."""

    VOID = set("area base br col embed hr img input link meta param source track wbr".split())
    OMIT = set("script style template nav aside footer form iframe noscript svg".split())
    BLOCK = set("h1 h2 h3 h4 h5 h6 p section li blockquote div figcaption br table caption tr dt dd".split())
    HIDDEN = re.compile(r"(?:^|;)\s*display\s*:\s*none\s*(?:!\s*important\s*)?(?:;|$)", re.I)

    def __init__(self):
        super().__init__()
        self.stack = []
        self.sections = []
        self.closed = set()
        self.meta = {}
        self.title = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and (not self.stack or self.stack[-1][1] is not False):
            key = (a.get("property") or a.get("name") or "").lower()
            self.meta[key] = (a.get("content") or "").strip()
        if tag == "br":
            self.handle_data("\n")
        if tag in self.VOID:
            return
        parent = self.stack[-1][1] if self.stack else None
        if (tag in self.OMIT or parent is False or "hidden" in a
                or (a.get("aria-hidden") or "").strip().lower() == "true" or self.HIDDEN.search(a.get("style") or "")):
            group = False
        elif tag == "title":
            group = self.title
        else:
            group = parent
            rank = 0
            if tag == "article":
                rank = 1
            if a.get("itemprop") == "articleBody" or a.get("id") in ("js_content", "detailContent", "articleContent"):
                rank = 2
            if rank:
                group = []
                self.sections.append((rank, group))
        if tag in self.BLOCK and isinstance(group, list):
            group.append("\n")
        if tag in ("td", "th") and isinstance(group, list):
            # Keep empty cells too. Joining adjacent numbers changes the facts.
            group.append(" | ")
        row_start = len(group) if tag == "tr" and isinstance(group, list) else None
        self.stack.append((tag, group, row_start))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                _, group, row_start = self.stack[i]
                if row_start is not None:
                    # Nested paragraphs and line breaks stay within their row.
                    row = " ".join("".join(group[row_start:]).split())
                    group[row_start:] = [row + " |"] if row else []
                if tag in self.BLOCK:
                    self.handle_data("\n")
                if isinstance(group, list) and (not i or self.stack[i - 1][1] is not group):
                    self.closed.add(id(group))
                del self.stack[i:]
                return

    def handle_data(self, data):
        # Inline spans may split a word. Keep deliberate block boundaries only.
        if self.stack and isinstance(self.stack[-1][1], list):
            self.stack[-1][1].append(data if data == "\n" else re.sub(r"\s+", " ", data))


def extract(raw, url):
    parsed = urlsplit(url)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username is not None or parsed.port == 0 or re.search(r"\s", url)):
        raise ValueError("须提供正文对应的公开网页 URL")
    if len(raw) > 8_000_000:
        raise ValueError("请先在浏览器中单独保存文章正文")
    page = Article()
    page.feed(raw.decode("utf-8-sig"))
    page.close()
    ranked = []
    for rank, parts in page.sections:
        lines = [s.strip() for s in "".join(parts).splitlines() if s.strip() and s.strip() != "pagebreak"]
        if lines:
            body = "\n".join(lines)
            ranked.append((rank, len(body), body, id(parts) in page.closed))
    if not ranked:
        raise ValueError("未识别正文，请查看原页面，不能根据标题或摘要写稿")
    rank, _, body, closed = max(ranked)
    if sum(r == rank for r, *_ in ranked) > 1:
        raise ValueError("有多个候选正文，需核对所选文章")
    title = page.meta.get("og:title") or "".join(page.title).strip()
    date = page.meta.get("article:published_time") or page.meta.get("publishdate", "")
    publisher = page.meta.get("og:site_name") or page.meta.get("source", "")
    # Complete bulletins can be shorter than a typical article. Require a
    # closed, explicit body and a full sentence, independent of any caption.
    bulletin = (rank == 2 and closed and title and date and publisher
                and any(len(line) >= 40 and line.endswith(("。", "！", "？"))
                        and not re.match(r"图[注说]|资料图|图片", line)
                        for line in body.splitlines()))
    if (len(body) < 100 and not bulletin) or re.search("登录后阅读|订阅后可|验证后继续|剩余内容需|仅展示部分|付费阅读全文", body):
        raise ValueError("正文过短或可能被截断，请核对原页面")
    return dict(url=url, title=title, date=date, publisher=publisher,
                sha256=hashlib.sha256(raw).hexdigest(), paragraphs=body.splitlines())


def select_paragraphs(paragraphs, selection):
    """Use exact passages or none. Ignore malformed model replies in their entirety."""
    selection = selection.strip()
    if not re.fullmatch(r"[0-9]{1,6}(?:[ ,，、\n]+[0-9]{1,6}){0,2}", selection):
        return []
    indices = dict.fromkeys(map(int, re.findall(r"[0-9]+", selection)))
    if not all(1 <= i <= len(paragraphs) for i in indices):
        return []
    return [paragraphs[i - 1] for i in indices]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path, help="浏览器或宿主已取得的 UTF-8 HTML")
    cli.add_argument("--url", required=True, help="核对过的文章地址，仅作出处")
    cli.add_argument("--focus", default="", help="可选的原文段号，从 1 开始，至多三个，空格分隔")
    args = cli.parse_args()
    try:
        with args.html.open("rb") as stream:
            data = extract(stream.read(8_000_001), args.url)
        if args.focus:
            data["focus"] = select_paragraphs(data["paragraphs"], args.focus)
    except (OSError, ValueError) as e:
        print(f"无法可靠提取：{e}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
