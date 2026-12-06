"""Tests for the per-call timeout: no single model call may eat the task clock.

A stalled request once held a whole 2,400 s budget (the task ended with 48k
tokens spent and no deliverable). The cap keeps one wedged call from doing that
while staying well above the longest answered call seen on the dev set (241 s).
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for _var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
             "http_proxy", "https_proxy", "all_proxy", "no_proxy"):
    os.environ.pop(_var, None)  # the VM sets no_proxy=[::1], which httpx rejects
os.environ.setdefault("MODEL_NAME", "test-model")  # serve reads it at import
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")

import serve  # noqa: E402


class CallTimeout(unittest.TestCase):
    """`call_timeout` never returns more than the task has left or the cap."""

    def test_whole_task_left_is_capped(self):
        # 2,400 s task, wrap-up starts at 300 s left: 2,100 s of budget, but one
        # call may not hold all of it.
        self.assertEqual(serve.call_timeout(2400, 300, False), serve.CALL_SEC)

    def test_cap_is_above_the_longest_answered_call(self):
        # Longest gap between two answered calls across the dev-set runs: 241 s.
        self.assertGreater(serve.CALL_SEC, 241)

    def test_near_wrap_up_uses_what_is_left(self):
        self.assertEqual(serve.call_timeout(500, 300, False), 200)

    def test_wrap_up_is_short(self):
        self.assertLessEqual(serve.call_timeout(2400, 300, True), serve.WRAP_UP_SEC)
        self.assertEqual(serve.call_timeout(50, 300, True), 50)

    def test_no_task_limit_still_capped(self):
        self.assertEqual(serve.call_timeout(None, 300, False), serve.CALL_SEC)


if __name__ == "__main__":
    unittest.main()
