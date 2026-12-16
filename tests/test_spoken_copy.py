import unittest
from unittest.mock import Mock
from scripts.writer import compose, intact_narrative


class SourcePreservationTests(unittest.TestCase):
    brief = '整理这段口述，写成个人随笔。'
    source = '我姐回来了。她说：“别急。等一等。”窗外下起了雪。'

    def test_only_choose_boundaries(self):
        reply = Mock(return_value='{"title":"我姐回来了","breaks":[1,2]}')
        article = compose(self.brief, self.source, reply)
        self.assertEqual(reply.call_args.args[0], 'arrange')
        self.assertEqual(article, '# 我姐回来了\n\n我姐回来了。\n\n她说：“别急。等一等。”\n\n窗外下起了雪。')

    def test_keep_crosses_suggested_boundary(self):
        reply = Mock(return_value='{"title":"我姐哭了","breaks":[1]}')
        result = compose(self.brief, self.source, reply, keep=['回来了。她'])
        self.assertNotIn('哭', result)
        self.assertEqual(result.partition('\n\n')[2], self.source)

    def test_do_not_treat_notes_as_finished_story(self):
        for brief in ['第三人称改写', '整理采访', '精简内容', '写成正文至少600字']:
            self.assertFalse(intact_narrative(self.brief + brief, self.source))
        self.assertFalse(intact_narrative(self.brief, '记者：'+self.source))

    def test_fallback_to_verified_layout(self):
        reply = Mock(side_effect=['{"title":"雪","breaks":[10]}','# 雪\n\n我姐哭了。'])
        result = compose(self.brief, self.source, reply)
        self.assertEqual(result.partition('\n\n')[2], self.source)

    def test_requested_heading_takes_priority(self):
        reply = Mock(return_value='{"title":"我姐回来了","breaks":[]}')
        result = compose(self.brief+'标题用《冬天》', self.source, reply)
        self.assertTrue(result.startswith('# 冬天\n'))

    def test_separate_cuts_do_not_force_regeneration(self):
        reply = Mock(return_value='{"title":"“别急。等一等。”","breaks":[1]}')
        result = compose(self.brief, self.source, reply, cuts=['窗外下起了雪。'])
        self.assertEqual(result, '# 我姐回来了\n\n我姐回来了。\n\n她说：“别急。等一等。”')
        self.assertEqual(reply.call_count, 1)

    def test_layout_failure_with_cut_only_uses_transcript(self):
        reply = Mock(side_effect=['bad', '# 雪\n\n我回家了。'])
        result = compose(self.brief+'标题用《来客》', self.source, reply, cuts=['窗外下起了雪。'])
        self.assertEqual(result, '# 来客\n\n我姐回来了。她说：“别急。等一等。”')
        self.assertEqual([c.args[0] for c in reply.call_args_list], ['arrange', 'layout'])
