"""Tests for trimming stale tool results out of the prompt.

A prompt is billed on every call, so a page dump the worker read a hundred
calls ago is paid for again on each turn. `trim` cuts the oldest results once
the conversation is past `TRIM_CHARS`; these tests pin the budget, the order,
the untouched newest results and the pairing of tool calls.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for _var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
             "http_proxy", "https_proxy", "all_proxy", "no_proxy"):
    os.environ.pop(_var, None)  # the VM sets no_proxy=[::1], which httpx rejects
os.environ.setdefault("MODEL_NAME", "test-model")
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")

import asyncio  # noqa: E402

import serve  # noqa: E402


class Log:
    def __init__(self):
        self.lines = []

    async def log(self, line):
        self.lines.append(line)


def conversation(results, size=5000):
    """System, user, then alternating assistant calls and tool results."""
    messages = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
    for n, _ in enumerate(results):
        messages.append({
            "role": "assistant",
            "content": None,
            "tool_calls": [{"id": f"c{n}", "type": "function",
                            "function": {"name": "bash", "arguments": "{}"}}],
        })
        messages.append({"role": "tool", "tool_call_id": f"c{n}",
                         "content": "x" * size})
    return messages


class Trim(unittest.TestCase):
    def setUp(self):
        self.log = Log()
        self.saved = serve.TRIM_CHARS

    def tearDown(self):
        serve.TRIM_CHARS = self.saved

    def run_trim(self, messages):
        return asyncio.run(serve.trim(self.log, messages))

    def test_under_budget_is_untouched(self):
        serve.TRIM_CHARS = 10 ** 9
        messages = conversation(range(10))
        self.assertFalse(self.run_trim(messages))
        self.assertEqual(messages[3]["content"], "x" * 5000)
        self.assertEqual(self.log.lines, [])

    def test_cuts_the_oldest_first(self):
        serve.TRIM_CHARS = 12000  # room for about two of ten 5000-char results
        messages = conversation(range(10))
        self.assertTrue(self.run_trim(messages))
        self.assertIn("trimmed to save context", messages[3]["content"])
        self.assertEqual(messages[-1]["content"], "x" * 5000)  # newest kept

    def test_newest_results_stay_whole(self):
        serve.TRIM_CHARS = 2000
        messages = conversation(range(10))
        self.run_trim(messages)
        tools = [m["content"] for m in messages if m["role"] == "tool"]
        self.assertEqual(len(tools), 10)
        for body in tools[-serve.TRIM_FRESH:]:
            self.assertEqual(body, "x" * 5000)

    def test_pairing_survives(self):
        serve.TRIM_CHARS = 3000
        messages = conversation(range(8))
        before = len(messages)
        self.run_trim(messages)
        self.assertEqual(len(messages), before)
        ids = [m["tool_calls"][0]["id"] for m in messages if m["role"] == "assistant"]
        used = [m["tool_call_id"] for m in messages if m["role"] == "tool"]
        self.assertEqual(ids, used)

    def test_cut_result_keeps_its_head(self):
        serve.TRIM_CHARS = 3000
        messages = conversation(range(10), size=2000)
        messages[3]["content"] = "HEAD " + "y" * 2000
        self.run_trim(messages)
        self.assertTrue(messages[3]["content"].startswith("HEAD "))
        self.assertLessEqual(len(messages[3]["content"]),
                             serve.TRIM_KEEP + 200)

    def test_zero_disables(self):
        serve.TRIM_CHARS = 0
        messages = conversation(range(10))
        self.assertFalse(self.run_trim(messages))

    def test_short_results_are_left_alone(self):
        serve.TRIM_CHARS = 1000
        messages = conversation(range(10), size=50)
        self.assertFalse(self.run_trim(messages))


if __name__ == "__main__":
    unittest.main()
