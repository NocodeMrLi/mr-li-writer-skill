"""Exercise text fidelity and the file boundaries of the publishing commands."""

import html
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from test_quality_gates import ROOT, confirmed_state

from scripts import build_gzh_html, build_html, validate_gzh_html
from scripts import validate_delivery_bundle as delivery


class RenderedCopy(unittest.TestCase):
    def test_dates_and_gate_numbers_are_not_renumbered(self):
        source = "2025、2026年两次延长。\n5、6号门都能进。\n1、查票\n2、进站"
        generic = build_html.md_to_html(source)
        plain = build_html.markdown_to_plain_text(source)
        self.assertIn("<ol><li>查票</li><li>进站</li></ol>", generic)
        for copy in (generic, plain, build_gzh_html.build_component_section(source, "进站", "red-white")):
            self.assertIn("2025、2026年两次延长。", copy)
            self.assertIn("5、6号门都能进。", copy)

    def test_plain_copy_keeps_underscores_within_filenames(self):
        source = "下载 my_notes_2026.docx 和 local__notes__v1.txt，_解压_ 后 __打开__。"
        expected = "下载 my_notes_2026.docx 和 local__notes__v1.txt，解压 后 打开。"
        self.assertEqual(build_html.markdown_to_plain_text(source).strip(), expected)

    def test_wechat_images_keep_alt_text_including_quotes(self):
        page = build_gzh_html.build_component_section('![图 "A" & B](one.png)\n\n![](two.png)', "插图", "moyu-ticket")
        self.assertRegex(page, r'<img [^>]*alt="图 &quot;A&quot; &amp; B"')
        self.assertRegex(page, r'<img [^>]*alt=""')

    def test_numeric_facts_are_not_list_markers(self):
        source = "12.5% 的涨幅。\n3.14 元一杯。\n1. 装杯\n2、打包"
        generic = build_html.md_to_html(source)
        plain = build_html.markdown_to_plain_text(source)
        self.assertIn("<ol><li>装杯</li><li>打包</li></ol>", generic)
        for copy in (generic, plain):
            self.assertIn("12.5%", copy)
            self.assertIn("3.14", copy)
        for theme in build_gzh_html.THEMES:
            with self.subTest(theme=theme):
                page = build_gzh_html.build_component_section(source, "饮品", theme)
                self.assertIn("12.5%", page)
                self.assertIn("3.14", page)

    def test_all_themes_keep_subheadings_image_context_and_inline_code(self):
        source = ('# 手记\n\n### 现场见闻\n\n![照片](station.jpg) 拍摄于周日。\n\n'
                  '原文是 `print("你好!")`。\n\n# 之后的变化\n\n新店开张了。')
        for theme in build_gzh_html.THEMES:
            with self.subTest(theme=theme):
                page = build_gzh_html.build_component_section(source, "", theme)
                text = html.unescape(re.sub(r"<[^>]+>", "", page))
                for part in ("现场见闻", "拍摄于周日。", 'print("你好!")', "之后的变化"):
                    self.assertEqual(text.count(part), 1, part)
                self.assertNotIn("写作", text)
                self.assertIn('src="station.jpg"', page)

    def test_code_fence_and_image_may_immediately_follow_a_paragraph(self):
        source = '举例\n```python\nprint("你好")\n```\n配图\n![车站](station.jpg) 雨后拍摄'
        page = build_html.md_to_html(source)
        self.assertIn('<pre><code>print(&quot;你好&quot;)</code></pre>', page)
        self.assertIn('<img src="station.jpg"', page)
        self.assertIn("雨后拍摄", page)

    def test_table_escape_does_not_split_or_truncate_a_cell(self):
        table = "| 城市 | 车次 |\n| --- | --- |\n| 深圳 | A\\|B |"
        for page in (build_html.md_to_html(table), build_gzh_html.build_component_section(table, "路线", "red-white")):
            self.assertEqual(len(re.findall(r"<td\b", page)), 2)
            self.assertIn("A|B", page)
        plain = build_html.markdown_to_plain_text(table + "\n\n运行 `cat file | sort`，进入 `__init__`。")
        self.assertIn("深圳 / A|B", plain)
        self.assertIn("运行 cat file | sort，进入 __init__。", plain)

    def test_css_examples_are_not_styles_on_the_rendered_page(self):
        code = '示例\n```css\n@media screen { p { display:grid; } }\n```'
        section = build_gzh_html.build_component_section(code, "前端", "moyu-green")
        errors, _, _ = validate_gzh_html.validate(section)
        self.assertEqual(errors, [])
        bad = '<section style="display:grid"><span leaf="">正文</span></section>'
        self.assertTrue(validate_gzh_html.validate(bad)[0])
        self.assertTrue(validate_gzh_html.validate("  \n")[0])

    def test_three_column_contents_only_appear_for_three_real_sections(self):
        headings = [("heading", 2, title) for title in ("如何预约", "注意时间", "已经预约过的人遇上天气变化需不需要取消预约重新登记？")]
        for theme in ("red-white", "graphite-minimal", "moyu-green"):
            components = build_gzh_html.load_theme_components(theme)
            with self.subTest(theme=theme):
                two = build_gzh_html.component_toc(theme, components, headings[:2])
                if theme == "moyu-green":
                    self.assertIn("注意时间", two)
                    self.assertNotIn("PART 03", two)
                else:
                    self.assertEqual(two, "")
                three = build_gzh_html.component_toc(theme, components, headings)
                for _, _, title in headings:
                    self.assertIn(title, three)

    def test_wechat_presents_the_source_and_printable_url_in_every_theme(self):
        url = "https://example.org/guide_(2026)?a=one&b=two"
        source = f"来源　[**周报**]({url})。"
        bodies = [build_gzh_html.build_component_section(source, "投递", theme)
                  for theme in build_gzh_html.THEMES]
        bodies.extend((build_gzh_html.html_text(source),
                       build_gzh_html.inline_html(source, build_gzh_html.THEMES["red-white"])))
        for body in bodies:
            plain = html.unescape(re.sub("<[^>]*>", "", body))
            self.assertIn("周报（" + url + "）。", plain)
            self.assertNotIn("](", plain)
            self.assertEqual(plain.count(url), 1)
        self.assertIn('href="' + html.escape(url) + '"', build_html.md_to_html(source))
        literal = "`[来源](" + url + ")`"
        for item in (build_gzh_html.inline_html(literal, build_gzh_html.THEMES["red-white"]),
                     build_gzh_html.html_text(literal)):
            self.assertIn(literal[1:-1], html.unescape(re.sub("<[^>]*>", "", item)))

    def test_code_is_literal_inside_emphasis_and_link_examples(self):
        source = "请用 **`__version__`**，例如 `[说明](https://example.org/)`。"
        expected = "请用 __version__，例如 [说明](https://example.org/)。"
        self.assertEqual(build_html.markdown_to_plain_text(source).strip(), expected)
        self.assertEqual(html.unescape(re.sub("<[^>]*>", "", build_html.md_to_html(source))), expected)
        self.assertEqual(html.unescape(build_gzh_html.html_text(source)), expected)


class PlatformFiles(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.source = self.folder / "article-source.md"
        self.source.write_text("# 路过\n\n街角开了一家店。", encoding="utf-8")
        self.state = self.folder / "state.json"
        self.clean = self.folder / "article.html"
        self.preview = self.folder / "article-preview.html"
        (self.folder / "title-strategy.md").write_text("主标题\n路过\n备选标题\n新店\n街角", encoding="utf-8")

    def test_failed_second_install_does_not_leave_a_mismatched_pair(self):
        from unittest.mock import patch
        from scripts.layout_support import write_layout

        original = Path.replace
        def fail_second(path, dest):
            if dest == self.preview:
                raise OSError("预览页正被占用")
            return original(path, dest)

        for existing in (False, True):
            with self.subTest(existing=existing), patch.object(Path, "replace", fail_second):
                if existing:
                    self.clean.write_text("原正文", encoding="utf-8")
                    self.preview.write_text("原预览", encoding="utf-8")
                initial = {p.name: p.read_bytes() for p in self.folder.iterdir()}
                with self.assertRaisesRegex(OSError, "占用"):
                    write_layout([self.source], [(self.clean, "新正文"), (self.preview, "新预览")])
                self.assertEqual(initial, {p.name: p.read_bytes() for p in self.folder.iterdir()})

    def set_task(self, platform, style):
        data = confirmed_state(platform, style, "写一篇生活随笔")
        data["content_goal"].update(value="普通传播", user_quote="普通传播")
        data["writing_direction"].update(value="生活随笔", user_quote="生活随笔")
        self.state.write_text(json.dumps(data), encoding="utf-8")
        return data

    def run_script(self, script, *args):
        return subprocess.run(
            [sys.executable, ROOT / "scripts" / script, *args, "--task-state", self.state],
            text=True, capture_output=True, cwd=self.folder, check=False,
        )

    def test_wechat_alias_and_omitted_platform_honor_the_confirmed_platform(self):
        self.set_task("公众号", "摸鱼绿")
        for options in (("--platform", "gzh"), ()):
            with self.subTest(options=options):
                result = self.run_script(
                    "build_html.py", self.source, "-o", self.clean, "-t", "moyu-green", "--theme-confirmed", *options,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("component-library-v1", self.clean.read_text(encoding="utf-8"))
                self.assertIn("gzh-preview-v2", self.preview.read_text(encoding="utf-8"))
                self.clean.unlink()
                self.preview.unlink()
        self.set_task("其他", "HTML")
        result = self.run_script("build_html.py", self.source, "-o", self.clean)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("copyArticle", self.clean.read_text(encoding="utf-8"))

    def test_automatic_theme_cannot_replace_a_specific_choice(self):
        self.set_task("公众号", "橄榄手记")
        result = self.run_script("build_gzh_html.py", self.source, "-o", self.clean, "--auto-theme-ok")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.clean.exists())

    def test_article_text_cannot_be_mistaken_for_preview_placeholders(self):
        self.set_task("小红书", "手机卡片预览")
        self.source.write_text("# 看代码\n\n保留 `__PLAIN_TEXT__`。", encoding="utf-8")
        result = self.run_script("build_html.py", self.source, "-o", self.clean, "--emit-pair")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("<code>__PLAIN_TEXT__</code>", self.clean.read_text(encoding="utf-8"))

    def test_confirmed_preview_is_required_without_repeating_layout_flag(self):
        for platform, style in (("知乎", "专栏 + HTML 预览"), ("小红书", "手机卡片预览"), ("个人博客", "静态 HTML")):
            with self.subTest(platform=platform):
                state = self.set_task(platform, style)
                roles, needed, errors = delivery.validate_bundle(self.folder, platform, task_state=state)
                self.assertTrue(needed)
                self.assertIn("复制预览 HTML", roles)
                self.assertTrue(errors)
        state = self.set_task("知乎", "回答")
        self.assertEqual(delivery.validate_bundle(self.folder, "知乎", task_state=state)[2], [])

    def test_another_platforms_manuscript_or_an_extra_preview_cannot_fill_a_missing_role(self):
        self.source.rename(self.folder / "note-source.txt")
        self.preview.write_text("<button>复制正文</button>", encoding="utf-8")
        (self.folder / "spare-preview.html").write_text("<button>复制正文</button>", encoding="utf-8")
        roles, _, errors = delivery.validate_bundle(self.folder, "官网/网页")
        self.assertTrue(errors)
        self.assertIsNone(roles["平台原生正文"])
        self.assertIsNone(roles["平台排版 HTML"])

    def test_rebuilding_cannot_overwrite_original_or_previous_pair_on_bad_input(self):
        for script, platform, style, args in (
            ("build_html.py", "知乎", "专栏", ["--emit-pair"]),
            ("build_gzh_html.py", "公众号", "摸鱼绿", ["-t", "moyu-green", "--theme-confirmed"]),
        ):
            with self.subTest(script=script):
                self.set_task(platform, style)
                old = "# 旧稿\n\n海棠开了。"
                self.source.write_text(old, encoding="utf-8")
                result = self.run_script(script, self.source, "-o", self.source, *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.source.read_text(encoding="utf-8"), old)
                self.clean.write_text("上次正文", encoding="utf-8")
                for bad in (b" \n", b"\xff", b"# Headline\n"):
                    self.source.write_bytes(bad)
                    result = self.run_script(script, self.source, "-o", self.clean, *args)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(self.clean.read_text(encoding="utf-8"), "上次正文")

    def test_wechat_invalid_rebuild_and_rewrap_do_not_replace_files(self):
        self.set_task("公众号", "摸鱼绿")
        args = [self.source, "-o", self.clean, "-t", "moyu-green", "--theme-confirmed"]
        result = self.run_script("build_gzh_html.py", *args)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        old_clean, old_preview = self.clean.read_bytes(), self.preview.read_bytes()
        invalid = self.clean.read_text(encoding="utf-8").replace("<section ", '<section class="wrong" ', 1)
        self.clean.write_text(invalid, encoding="utf-8")
        result = self.run_script("wrap_gzh_preview.py", self.clean)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.preview.read_bytes(), old_preview)
        self.clean.write_bytes(old_clean)
        result = self.run_script("wrap_gzh_preview.py", self.clean, self.clean)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.clean.read_bytes(), old_clean)
        self.preview.unlink()
        self.preview.mkdir()
        self.source.write_text("另一篇。", encoding="utf-8")
        result = self.run_script("build_gzh_html.py", *args)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.clean.read_bytes(), old_clean)

    def test_generated_pairs_track_the_source_and_copy_text(self):
        for platform, style, options in (("公众号", "摸鱼绿", ["-t", "moyu-green", "--theme-confirmed"]),
                                         ("小红书", "手机卡片预览", ["--emit-pair"]),
                                         ("官网/网页", "普通网页文章", ["--emit-pair"])):
            with self.subTest(platform=platform):
                state = self.set_task(platform, style)
                self.source.write_text("# 路过\n\n街角开了一家店。", encoding="utf-8")
                result = self.run_script("build_html.py", self.source, "-o", self.clean, "--platform", platform, *options)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

                def check(platform=platform, state=state):
                    return delivery.validate_bundle(self.folder, platform, layout=True, task_state=state)[2]

                self.assertEqual(check(), [])
                preview = self.preview.read_text(encoding="utf-8")
                # The last occurrence in the phone preview is the hidden clipboard payload.
                before, _, after = preview.rpartition("街角")
                self.preview.write_text(before + "街尾" + after, encoding="utf-8")
                self.assertTrue(check())
                self.preview.write_text(preview, encoding="utf-8")
                self.source.write_text("# 路过\n\n街角的店搬走了。", encoding="utf-8")
                self.assertTrue(check())

    def test_malformed_attachment_records_never_confirm_delivery(self):
        receipt = self.folder / "receipt.json"
        item = {
            "role": "平台原生正文", "path": str(self.source), "sha256": delivery.file_sha256(self.source),
            "status": "attached", "openable": True, "verification": "tool_success", "delivery_ref": "tool:card-1",
        }

        def check(**fields):
            data = {"schema_version": 1, "host": "tool", "artifacts": [item]}
            data.update(fields)
            receipt.write_text(json.dumps(data), encoding="utf-8")
            return delivery.validate_attachment_receipt(receipt, [(item["role"], self.source)])[1]

        self.assertFalse(check())
        for update in ({"host": None}, {"schema_version": True}, {"artifacts": [dict(item, verification=[])]}):
            with self.subTest(update=update):
                self.assertTrue(check(**update))
        for ref in (None, 42, {}, "delivery/article-source.md", "[查看](article-source.md)", "[卡片]()"):
            with self.subTest(ref=ref):
                self.assertTrue(check(artifacts=[dict(item, delivery_ref=ref)]))
