import base64
import datetime as dt
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from render_profile import flight_plan, calendar_days, planet_level, render, query_calendar, main, image_layer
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

    def test_query_calendar_rejects_missing_token_without_http(self):
        with patch("render_profile.urllib.request.urlopen") as request:
            with self.assertRaisesRegex(ValueError, "GitHub token required"):
                query_calendar(None)
            request.assert_not_called()

    def test_query_calendar_reads_requested_user(self):
        calendar = {"totalContributions": 2, "weeks": [{"contributionDays": [
            {"date": "2027-01-01", "contributionCount": 2}]}]}
        payload = {"data": {"user": {"contributionsCollection": {
            "contributionCalendar": calendar}}}}
        with patch("render_profile.urllib.request.urlopen", return_value=io.BytesIO(
            json.dumps(payload).encode())) as request:
            self.assertEqual(query_calendar("test-token", login="example"), calendar)
        req = request.call_args.args[0]
        self.assertEqual(req.full_url, "https://api.github.com/graphql")
        self.assertEqual(req.get_method(), "POST")
        self.assertEqual(json.loads(req.data)["variables"], {"login": "example"})
        self.assertEqual(req.get_header("Authorization"), "Bearer test-token")
        self.assertEqual(request.call_args.kwargs["timeout"], 25)

    def test_gap_duplicate_and_reversed_days_are_rejected(self):
        for dates in (("2027-01-01", "2027-01-03"),
                      ("2027-01-01", "2027-01-01"),
                      ("2027-01-02", "2027-01-01")):
            with self.subTest(dates=dates):
                calendar = {"totalContributions": 2, "weeks": [{"contributionDays": [
                    {"date": date, "contributionCount": 1} for date in dates]}]}
                with self.assertRaisesRegex(ValueError, "Missing, duplicated or unordered"):
                    calendar_days(calendar)

    def test_failed_refresh_preserves_last_published_svg(self):
        invalid_calendar = {"totalContributions": 9, "weeks": []}
        invalid_data = {"data": {"user": {"contributionsCollection": {
            "contributionCalendar": invalid_calendar}}}}
        for payload in ({"errors": [{"message": "Unavailable"}]},
                        {"data": {"user": None}}, invalid_data):
            with self.subTest(payload=payload), tempfile.TemporaryDirectory() as folder:
                assets = Path(folder)
                target = assets / "widgets" / "profile-grid.svg"
                target.parent.mkdir()
                target.write_bytes(b"<svg>last valid profile</svg>")
                with patch("render_profile.ASSETS", assets), \
                     patch("sys.argv", ["render_profile.py"]), \
                     patch.dict("os.environ", {"GITHUB_TOKEN": "test-token"}), \
                     patch("render_profile.urllib.request.urlopen", return_value=io.BytesIO(
                         json.dumps(payload).encode())):
                    with self.assertRaises(ValueError):
                        main()
                self.assertEqual(target.read_bytes(), b"<svg>last valid profile</svg>")
                self.assertEqual(list(target.parent.iterdir()), [target])

    def test_rendered_calendar_labels_and_shots_match_days(self):
        end = dt.date(2027, 1, 1)
        days = [(end - dt.timedelta(days=i), i % 6)
                for i in reversed(range(370))]
        svg = render(days)
        root = ET.fromstring(svg)
        planets = root.findall(".//{*}g[@class='planet']")
        self.assertEqual([p.find("{*}title").text for p in planets],
                         [f"{day.isoformat()}: {count} contributions"
                          for day, count in days])
        ids = [p.get("id") for p in planets]
        self.assertEqual(len(set(ids)), len(days))
        shots = re.findall(r"#(day\d+_\d+)\{animation:destroy\b", svg)
        self.assertCountEqual(shots, ids)

    def test_supported_backgrounds_are_embedded_with_matching_mime_type(self):
        # The renderer embeds bytes unchanged; use a tiny fixture for each extension.
        payload = b"background fixture"
        for extension, mime in (("png", "image/png"), ("jpg", "image/jpeg"),
                                ("jpeg", "image/jpeg"), ("webp", "image/webp")):
            with self.subTest(extension=extension), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                images = root / "images"
                images.mkdir()
                with patch("render_profile.ROOT", root):
                    self.assertEqual(image_layer(), "")
                    (images / f"background.{extension}").write_bytes(payload)
                    element = ET.fromstring("<svg>" + image_layer() + "</svg>").find("image")
                    uri = element.get("href")
                    prefix, encoded = uri.split(",", 1)
                    self.assertEqual(prefix, f"data:{mime};base64")
                    self.assertEqual(base64.b64decode(encoded), payload)
                    self.assertEqual(element.get("clip-path"), "url(#heroClip)")
                    self.assertEqual(element.get("preserveAspectRatio"), "xMidYMid slice")

    def test_oversized_background_cannot_replace_last_valid_svg(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            assets = root / "assets"
            images = root / "images"
            images.mkdir()
            (assets / "banners").mkdir(parents=True)
            (assets / "banners" / "frame.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><!-- BACKGROUND --></svg>',
                encoding="utf-8")
            target = assets / "widgets" / "profile-grid.svg"
            target.parent.mkdir()
            target.write_bytes(b"<svg>last valid profile</svg>")
            with (images / "background.png").open("wb") as image:
                image.truncate(5 * 1024 * 1024 + 1)
            with patch("render_profile.ROOT", root), patch("render_profile.ASSETS", assets), \
                 patch("sys.argv", ["render_profile.py", "--pending"]):
                with self.assertRaisesRegex(ValueError, "5 MiB or smaller"):
                    main()
            self.assertEqual(target.read_bytes(), b"<svg>last valid profile</svg>")
            self.assertEqual(list(target.parent.iterdir()), [target])

    def test_unchanged_calendar_renders_identical_svg(self):
        start = dt.date(2026, 12, 24)
        days = [(start + dt.timedelta(days=i), i % 3) for i in range(12)]
        self.assertEqual(render(days), render(days))

if __name__=="__main__": unittest.main()
