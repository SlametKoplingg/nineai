"""Tests for the draft nudge: a run that never writes its file scores zero.

Six dev runs on the data-center task spent their whole budget reading and were
graded on the untouched stub. The worker is therefore asked once, with 55% of
the budget still left, to write what it has before doing any more research.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for _var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
             "http_proxy", "https_proxy", "all_proxy", "no_proxy"):
    os.environ.pop(_var, None)
os.environ.setdefault("MODEL_NAME", "test-model")
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")

import serve  # noqa: E402


class DraftNudge(unittest.TestCase):
    """`due_draft` fires once, at the right point, and never without a budget."""

    def test_fires_after_the_share_is_spent(self):
        self.assertTrue(serve.due_draft(1000, 2400, []))
        self.assertTrue(serve.due_draft(int(serve.DRAFT_SHARE * 2400) - 1, 2400, []))

    def test_does_not_fire_with_time_to_spare(self):
        self.assertFalse(serve.due_draft(2400, 2400, []))
        self.assertFalse(serve.due_draft(int(serve.DRAFT_SHARE * 2400) + 1, 2400, []))

    def test_asks_once(self):
        asked = [serve.DRAFT]
        self.assertFalse(serve.due_draft(1000, 2400, asked))

    def test_no_budget_means_nothing_to_share(self):
        self.assertFalse(serve.due_draft(1000, None, []))
        self.assertFalse(serve.due_draft(None, 2400, []))

    def test_leaves_room_to_write_and_check(self):
        # A draft asked for this late leaves no time to check it.
        self.assertGreater(serve.DRAFT_SHARE, serve.CHECK_SHARE + 0.2)


if __name__ == "__main__":
    unittest.main()
