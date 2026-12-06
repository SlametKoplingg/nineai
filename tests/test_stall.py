"""Tests for stall containment: a call that never answers must not eat the run.

dev18 and dev19 each made their last useful call, then sat re-sending the same
request through 420 s timeouts until the task clock ended -- 20 minutes of a
2,400 s budget spent on one unanswered call, with nothing logged. A stalled
call now earns one shorter, plainer re-ask and then ends the step.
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


class StallAction(unittest.TestCase):
    """`stall_action` counts up, shortens the cap, and gives up at the limit."""

    def test_first_stall_only_retries(self):
        stalls, cap, notice, stop = serve.stall_action(0, 32000)
        self.assertEqual(stalls, 1)
        self.assertEqual(cap, 32000)
        self.assertIsNone(notice)
        self.assertFalse(stop)

    def test_second_stall_asks_for_a_short_answer(self):
        stalls, cap, notice, stop = serve.stall_action(1, 32000)
        self.assertEqual(stalls, 2)
        self.assertEqual(cap, serve.STALL_OUT)
        self.assertEqual(notice, serve.STALL)
        self.assertFalse(stop)

    def test_cap_never_rises(self):
        _, cap, _, _ = serve.stall_action(1, 4000)
        self.assertEqual(cap, 4000)

    def test_third_stall_ends_the_step(self):
        stalls, _, notice, stop = serve.stall_action(2, serve.STALL_OUT)
        self.assertEqual(stalls, serve.MAX_STALLS)
        self.assertIsNone(notice)
        self.assertTrue(stop)

    def test_step_ends_well_inside_the_budget(self):
        """Three stalls cost 3 CALL_SEC, not the remaining task time."""
        self.assertLess(serve.MAX_STALLS * serve.CALL_SEC, 1500)

    def test_the_notice_says_what_to_do(self):
        text = serve.STALL["content"].lower()
        self.assertIn("tool call", text)
        self.assertIn("400 words", text)


if __name__ == "__main__":
    unittest.main()
