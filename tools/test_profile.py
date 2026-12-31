import datetime as dt
import unittest
import xml.etree.ElementTree as ET
from render_profile import flight_plan, calendar_days, planet_level, render, query_calendar
class ProfileTests(unittest.TestCase):
    def test_flight_order(self):
        cells = [(0, i, 80+i*20, 568, n) for i, n in enumerate([54, 0, 2, 1, 2, 32])]
        self.assertEqual([stop[2] for stop in flight_plan(cells)], [1, 3, 2, 4, 5, 0])

    def test_empty_days_are_shuffled_before_active_days(self):
        counts = [7, 0, 0, 1, 0, 0, 0, 4, 0, 0]
        cells = [(0, i, 80+i*20, 568, n) for i, n in enumerate(counts)]
        def order(seed):
            return [stop[2] for stop in flight_plan(cells, seed)]
        self.assertEqual(order(1), order(1))
        self.assertNotEqual(order(1)[:7], order(2)[:7])
        for seed in range(10):
            self.assertCountEqual(order(seed), range(len(cells)))
            self.assertEqual([counts[i] for i in order(seed)], sorted(counts))
        self.assertEqual(len(list(flight_plan([cells[1]]))), 1)

    def test_same_pace_for_empty_and_active_days(self):
        for count in (0, 1, 54):
            route = flight_plan([(0, 0, 974, 568, count), (0, 1, 24, 568, 55)])
            first, second = [stop[0] for stop in route]
            self.assertAlmostEqual(first - 12, 12 / 0.70)
            self.assertAlmostEqual(second - first - 5, 12 / 0.70)

    def test_month_labels_across_boundary_weeks(self):
        for end in (dt.date(2026, 12, 31), dt.date(2024, 3, 1)):
            days = [(end - dt.timedelta(days=i), 0) for i in reversed(range(369))]
            root = ET.fromstring(render(days))
            headings = root.findall(".//{*}text[@y='550']")
            labels = [t.text for t in headings]
            self.assertTrue(all(t.get("text-anchor") == "middle" for t in headings))
            xs = [float(t.get("x")) for t in headings]
            for left, right in zip(xs, xs[1:]):
                self.assertAlmostEqual(right - left, (xs[-1] - xs[0]) / 11, delta=.002)
            self.assertEqual(len(labels), 12)
            self.assertEqual(len(set(labels)), 12)
            self.assertEqual(labels[-1], end.strftime("%b").upper())
            self.assertEqual(len(root.findall(".//{*}g[@class='planet']")), len(days))

    def test_exact_thresholds(self):
        self.assertEqual([planet_level(x) for x in (0,1,3,4,7,8,12,13,20,21,100)], [0,1,1,2,2,3,3,4,4,5,5])
    def test_calendar_uses_real_dates(self):
        calendar={"totalContributions": 25, "weeks": [{"contributionDays": [{"date":"2026-12-27","contributionCount":0},{"date":"2026-12-28","contributionCount":4},{"date":"2026-12-29","contributionCount":21}]}]}
        days=calendar_days(calendar)
        self.assertEqual(days, [(dt.date(2026,12,27),0),(dt.date(2026,12,28),4),(dt.date(2026,12,29),21)])
        svg=render(days)
        root=ET.fromstring(svg)
        self.assertIn("2026-12-29: 21 contributions",svg)
        self.assertIn("25 CONTRIBUTIONS",svg)
        self.assertNotIn("DEMO",svg)
        self.assertEqual(len(root.findall(".//{http://www.w3.org/2000/svg}g[@class='planet']")),3)
    def test_complete_calendar_may_include_partial_boundary_weeks(self):
        start=dt.date(2025,12,28)
        raw=[{"date":(start+dt.timedelta(days=i)).isoformat(),"contributionCount":1 if i==367 else 0} for i in range(368)]
        calendar={"totalContributions":1,"weeks":[{"contributionDays":raw[i:i+7]} for i in range(0,len(raw),7)]}
        self.assertEqual(len(calendar_days(calendar)),368)
    def test_missing_data_is_not_shown_as_zero(self):
        self.assertIn("AWAITING GITHUB DATA", render(None))
        with self.assertRaises(ValueError): calendar_days({"weeks":[],"totalContributions":0})
    def test_rejects_malformed_or_inconsistent_data(self):
        with self.assertRaises(ValueError):
            calendar_days({"totalContributions":4,"weeks":[{"contributionDays":[{"date":"2026-12-29","contributionCount":3}]}]})
    def test_no_credentials_in_markup(self):
        self.assertNotIn("GITHUB_TOKEN",render(None))
if __name__=="__main__": unittest.main()
