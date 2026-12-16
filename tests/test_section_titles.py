import json
import unittest
from unittest.mock import Mock

from scripts.section_titles import retitle


class SectionTitlesTests(unittest.TestCase):
    article = "# 原题\n\n开门。\n\n## 时间\n\n早上。"

    def test_bad_or_missing_answers_retry_once_then_keep_article(self):
        for bad in (None, "无法提供", "{}", '["只有一个"]', '["", "时间"]',
                    '[null,"时间"]', '["主标题","# 小题"]', '["题目","上下\\n两行"]'):
            with self.subTest(bad=bad):
                host = Mock(return_value=bad)
                self.assertEqual(retitle(self.article, "", host), self.article)
                self.assertEqual([c.args[0] for c in host.call_args_list], ["titles", "titles-retry"])

    def test_no_headings_or_no_sections(self):
        for text in ("", "正文", "# 标题\n\n正文"):
            self.assertEqual(retitle(text, "", None), text)

    def test_retry_protects_each_condition_and_allows_unrelated_change(self):
        for old, proposed in (("预计周末试行", "预计周末开放"), ("仅限本校学生", "学生免费"),
                              ("尚未确定", "可能确定"), ("未满18岁", "年满18岁"),
                              ("周日不开放", "周日开放"), ("票价最多30元", "票价30元"),
                              ("从10元涨到20元", "从20元降到10元"),
                              ("“再等一天”", "再等一天"), ("原题", "新增20人")):
            with self.subTest(old=old):
                text = self.article.replace("原题", old)
                host = Mock(side_effect=["[]", json.dumps([proposed, "开门时间"])])
                self.assertEqual(retitle(text, "", host), text.replace("## 时间", "## 开门时间"))
                for call in host.call_args_list:
                    self.assertNotIn(old, call.args[1])
                    self.assertIn("条件", call.args[1])

    def test_preserve_crlf_and_multiline_keep(self):
        text = self.article.replace("\n", "\r\n")
        protected = "开门。\r\n\r\n## 时间"
        host = Mock(return_value='["几点开门？"]')
        self.assertEqual(retitle(text, "", host, (protected,)), text.replace("原题", "几点开门？"))

    def test_repeated_placeholder_is_not_a_title(self):
        host = Mock(side_effect=['["[0]","[1]"]', '["开门吗？","早上开门"]'])
        self.assertEqual(retitle(self.article, "", host), self.article.replace("原题", "开门吗？").replace("时间", "早上开门"))


class HeadlineChoiceTests(unittest.TestCase):
    def choose(self, rest, reply='A', brief='发短文', keep=()):
        from scripts.section_titles import trim_headline
        article = '# 小区南门恢复通行：' + rest + '\n\n南门重新开放了。'
        return trim_headline(article, brief, '', lambda *args: reply, keep)

    def test_topic_only_without_a_new_claim(self):
        self.assertEqual(self.choose('回来之前先看看'), '# 小区南门恢复通行\n\n南门重新开放了。')
        for reply in ['B', 'A或B', None, '标题改为其他']:
            self.assertIn('：', self.choose('回来之前先看看', reply=reply))

    def test_conditions_and_authorial_titles_win(self):
        for t in ['还需要注意出入风险', '注意机动车禁止进入', '请注意并不对外开放', '仅限行人请注意', '周末出行要留心', '先看清这只是试点',
                  '开车的请注意，暂不通行', '先看这次增加了30个车位', '有人说“先别急”']:
            self.assertIn('：', self.choose(t))
        self.assertIn('：', self.choose('回来之前先看看', brief='保留原标题'))
        self.assertIn('：', self.choose('回来之前先看看', keep=['先看看']))

    def test_choice_question_does_not_disable_scope_check(self):
        self.assertNotIn('：', self.choose('出门先想清楚去不去'))
        self.assertIn('：', self.choose('先想清楚去不去，仅限本区居民'))
        self.assertIn('：', self.choose('先问自己需不需要，取消后不能退'))
