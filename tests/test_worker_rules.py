"""Tests for the opt-in worker prompt rules.

Each arm costs a full run (~5 M tokens), so the wiring is worth pinning: the
shipped harness adds nothing unless a flag is set, and a flag adds exactly its
own rule.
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


class WorkerRules(unittest.TestCase):
    """`worker_rules` is empty by default and composes one addendum per flag."""

    def test_off_by_default(self):
        self.assertEqual(serve.worker_rules({}), "")

    def test_cite_alone(self):
        rules = serve.worker_rules({"PLE_CITE": "1"})
        self.assertIn("named source", rules)
        self.assertNotIn("count them yourself", rules)

    def test_count_alone(self):
        rules = serve.worker_rules({"PLE_COUNT": "1"})
        self.assertIn("count them yourself", rules)
        self.assertNotIn("named source", rules)

    def test_both_compose(self):
        rules = serve.worker_rules({"PLE_CITE": "1", "PLE_COUNT": "1"})
        self.assertIn("named source", rules)
        self.assertIn("count them yourself", rules)
        self.assertEqual(rules, serve.CITE_RULE + serve.COUNT_RULE)

    def test_a_flag_must_be_exactly_one(self):
        self.assertEqual(serve.worker_rules({"PLE_CITE": "true"}), "")

    def test_every_rule_is_registered(self):
        flags = {flag for flag, _ in serve.RULES}
        self.assertEqual(flags, {"PLE_CITE", "PLE_COUNT", "PLE_EARLY"})


if __name__ == "__main__":
    unittest.main()
