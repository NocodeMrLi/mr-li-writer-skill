import unittest
from unittest.mock import Mock

from scripts.final_read import proofread
from scripts.verified_edits import apply_edits
from scripts.writer import compose


class EditQuotesTests(unittest.TestCase):
    source = '我走了。她说：“再见。”后来下雨了。'
    article = '# 后来下雨了\n\n' + source

    def test_cuts_cannot_leave_a_quote_open(self):
        host = Mock(return_value='{"title":"后来下雨了","breaks":[]}')
        with self.assertRaisesRegex(ValueError, '截断引语'):
            compose('整理口述', self.source, host, cuts=['再见。”'])

    def test_proof_retries_a_partial_deletion_and_can_remove_the_whole_quote(self):
        host = Mock(side_effect=[
            '[{"old":"再见。”","new":""}]',
            '[{"old":"她说：“再见。”","new":""}]',
        ])
        result = proofread('整理口述', self.source, self.article, host)
        self.assertEqual(result, '# 后来下雨了\n\n我走了。后来下雨了。')
        self.assertEqual([call.args[0] for call in host.call_args_list], ['proof', 'proof-retry'])

    def test_can_replace_prose_around_an_unchanged_quote(self):
        edit = {'old': '她说：“再见。”', 'new': '她挥手说：“再见。”'}
        self.assertEqual(apply_edits(self.article, [edit]), self.article.replace('她说', '她挥手说'))

    def test_supported_quote_styles_cannot_be_partially_deleted(self):
        for quote in ('「再见。」', '『再见。』', '"再见。"', '‘再见。’', "'再见。'"):
            with self.subTest(quote=quote), self.assertRaisesRegex(ValueError, '截断引语'):
                apply_edits('# 告别\n\n她说：' + quote, [{'old': quote[1:], 'new': ''}])
