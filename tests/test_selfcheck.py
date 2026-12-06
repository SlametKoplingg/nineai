"""Tests for the mechanical checks: arithmetic and item coverage.

The point of these checks is to fire only when the document is provably wrong,
so most of the cases below are the ones that must stay quiet.
"""

import unittest

import selfcheck


class Sums(unittest.TestCase):

    def test_wrong_total_is_a_finding(self):
        text = ("Item A $1,200.00 and item B $800.00, total $2,100.00 for the "
                "week.")
        found = selfcheck.sum_errors(text)
        self.assertEqual(len(found), 1)
        self.assertIn("$2,100.00", found[0])
        self.assertIn("2,000.00", found[0])

    def test_right_total_is_quiet(self):
        text = "Item A $1,200.00 and item B $800.00, total $2,000.00 for the week."
        self.assertEqual(selfcheck.sum_errors(text), [])

    def test_rounding_within_half_a_percent_is_quiet(self):
        text = "Lines of $1,200.00 and $800.00, total $2,004.00 invoiced."
        self.assertEqual(selfcheck.sum_errors(text), [])

    def test_rate_arithmetic_is_not_a_sum(self):
        # $95/hr x 12 hr is not "total does not equal the sum of the figures"
        text = "Labour at $95.00/hr for 12 hr, total $1,140.00 at the quoted rate."
        self.assertEqual(selfcheck.sum_errors(text), [])

    def test_percentage_line_is_skipped(self):
        text = ("Contingency $5,000.00 and escalation $2,000.00, total $10,000.00 "
                "at 10 % contingency.")
        self.assertEqual(selfcheck.sum_errors(text), [])

    def test_two_totals_in_one_paragraph_are_skipped(self):
        text = ("Phase 1 $1,000.00 subtotal, phase 2 $2,000.00 subtotal, and the "
                "grand total $4,000.00 with tax.")
        self.assertEqual(selfcheck.sum_errors(text), [])

    def test_single_figure_under_a_total_is_not_checkable(self):
        text = "Allowance $12,000.00, total $12,000.00 for the scope."
        self.assertEqual(selfcheck.sum_errors(text), [])

    def test_years_and_clause_numbers_are_not_figures(self):
        tokens = [t for _, t in selfcheck.figures("See 2025 and clause 4.2, "
                                                  "budget $18,500.00")]
        self.assertNotIn("2025", tokens)

    def test_money_figures_only_dollar_amounts(self):
        found = selfcheck.money_figures("12 hr at $95.00/hr, 1,400 ft of pipe")
        self.assertEqual([t for _, t in found], ["$95.00"])


class Coverage(unittest.TestCase):

    BRIEF = """Please address the following:

1. The 480 V feeder schedule must be reconciled with panel LP-2.
2. Provide the arc-flash label text for each panel rated above 240 V.
3. State the disposition of RFI-1187 and give its close-out date.
"""

    def test_every_item_has_an_anchor(self):
        items = selfcheck.brief_items(self.BRIEF)
        self.assertEqual(len(items), 3)
        anchors = [a for a, _ in items]
        # A code the item names beats a number: it is what the document has to
        # quote back.
        self.assertEqual(anchors, ["LP-2", "240", "RFI-1187"])

    def test_item_without_a_code_falls_back_to_its_first_figure(self):
        items = selfcheck.brief_items("1. Confirm the 1,800 ft run is derated "
                                      "for the ambient temperature.")
        self.assertEqual([a for a, _ in items], ["1,800"])

    def test_item_addressed_by_its_anchor_is_not_missing(self):
        delivered = ("Reconciled the 480 V feeder with LP-2; labels issued for "
                     "every panel over 240 V; RFI-1187 closed 2025-03-04.")
        gaps = selfcheck.missing_items(selfcheck.brief_items(self.BRIEF), delivered)
        self.assertEqual(gaps, [])

    def test_item_with_no_mention_is_missing(self):
        delivered = "Reconciled the 480 V feeder schedule with panel LP-2."
        gaps = selfcheck.missing_items(selfcheck.brief_items(self.BRIEF), delivered)
        self.assertEqual([a for a, _ in gaps], ["240", "RFI-1187"])

    def test_thousands_separator_does_not_hide_a_match(self):
        items = [("$18,500", "Allowance of $18,500")]
        self.assertEqual(selfcheck.missing_items(items, "allowance $18,500 total"), [])

    def test_prose_sentences_are_not_items(self):
        prose = ("This memo responds to your request of 12 March. It covers the "
                 "feeder work only.")
        self.assertEqual(selfcheck.brief_items(prose), [])

    def test_short_fragments_are_not_items(self):
        self.assertEqual(selfcheck.brief_items("1. Yes\n2. No"), [])


class Message(unittest.TestCase):

    def test_no_findings_no_message(self):
        self.assertEqual(selfcheck.message([], []), "")

    def test_both_kinds_named(self):
        text = selfcheck.message(["the total $2,100.00 does not equal"],
                                 ['"RFI-1187" — State the disposition'])
        self.assertIn("figures do not agree", text)
        self.assertIn("items and your document does not name", text)
        self.assertIn("reply with your updated summary", text)


if __name__ == "__main__":
    unittest.main()
