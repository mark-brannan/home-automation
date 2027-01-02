#!/usr/bin/env python3
"""health-import against a stand-in for Google: python3 bridge/health-import.test.py"""
import datetime as dt
import http.client
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest
import unittest.mock
import urllib.parse

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("health_import", os.path.join(HERE, "health-import"))
hi = importlib.util.module_from_spec(importlib.util.spec_from_loader("health_import", loader))
loader.exec_module(hi)

TODAY = dt.date(2027, 1, 10)


def steps(day, minute=0, count="10", source="watch"):
    return {"dataSource": {"platform": source}, "steps": {"count": count, "interval": {
        "startTime": f"{day}T08:{minute:02d}:00Z", "endTime": f"{day}T08:{minute + 1:02d}:00Z"}}}


class Fake:
    """Serves pages in order; the token is the next page's number."""

    def __init__(self, pages, break_at=None, error="HTTP 503", rollup_break=None):
        self.rollup_break = rollup_break
        self.pages, self.break_at, self.error, self.asked = pages, break_at, error, []

    def call(self, path, body=None):
        if body is not None:
            self.asked.append(body)
            if len(self.asked) == self.rollup_break:
                raise hi.Refused(self.error)
            return {"rollupDataPoints": [{"civilStartTime": body["range"]["start"],
                                          "totalCalories": {"kcalSum": 2000}}]}
        token = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(path).query)).get("pageToken")
        n = int(token or 0)
        self.asked.append(token)
        if n == self.break_at:
            self.break_at = None
            raise hi.Refused(self.error)
        more = {"nextPageToken": str(n + 1)} if n + 1 < len(self.pages) else {}
        return {"dataPoints": self.pages[n], **more}


class Fetch(unittest.TestCase):
    def test_a_dropped_connection_is_a_refusal_not_a_crash(self):
        for broken in (http.client.RemoteDisconnected("gone"), http.client.IncompleteRead(b"")):
            with unittest.mock.patch.object(hi.urllib.request, "urlopen", side_effect=broken), \
                    unittest.mock.patch.object(hi.time, "sleep"), self.assertRaises(hi.Refused):
                hi.fetch("https://example.invalid")


class Store(unittest.TestCase):
    def setUp(self):
        self.db = hi.sqlite3.connect(":memory:")
        self.db.executescript("CREATE TABLE days(type,day,points,gz,PRIMARY KEY(type,day));"
                              "CREATE TABLE progress(type PRIMARY KEY,page,started,done);")

    def days(self, kind="steps"):
        return [r[0] for r in self.db.execute("SELECT day FROM days WHERE type=? ORDER BY day", (kind,))]

    def test_history_is_walked_to_the_first_day(self):
        fake = Fake([[steps("2027-01-09")], [steps("2020-05-01")], [steps("2016-02-03")]])
        self.assertEqual(hi.sync_pages(self.db, fake, "steps", False, TODAY), 3)
        self.assertEqual(self.days(), ["2016-02-03", "2020-05-01", "2027-01-09"])

    def test_a_stopped_backfill_resumes_where_it_was(self):
        fake = Fake([[steps("2027-01-09")], [steps("2020-05-01")]], break_at=1)
        with self.assertRaises(hi.Refused):
            hi.sync_pages(self.db, fake, "steps", False, TODAY)
        hi.sync_pages(self.db, fake, "steps", False, TODAY)
        self.assertEqual(fake.asked, [None, "1", "1"])
        self.assertEqual(len(self.days()), 2)

    def test_an_expired_page_starts_over(self):
        self.db.execute("INSERT INTO progress VALUES('steps','1','2027-01-01',NULL)")
        fake = Fake([[steps("2027-01-09")], [steps("2020-05-01")]], break_at=1, error="HTTP 400 bad token")
        hi.sync_pages(self.db, fake, "steps", False, TODAY)
        self.assertEqual(fake.asked, ["1", None, "1"])

    def test_a_later_sync_stops_after_the_overlap(self):
        self.db.execute("INSERT INTO progress VALUES('steps',NULL,'2027-01-09','2027-01-09')")
        fake = Fake([[steps("2027-01-10"), steps("2026-12-01")], [steps("2020-05-01")]])
        hi.sync_pages(self.db, fake, "steps", False, TODAY)
        self.assertEqual(fake.asked, [None])

    def test_full_walks_it_all_again(self):
        self.db.execute("INSERT INTO progress VALUES('steps',NULL,'2027-01-09','2027-01-09')")
        fake = Fake([[steps("2026-12-01")], [steps("2020-05-01")]])
        hi.sync_pages(self.db, fake, "steps", True, TODAY)
        self.assertEqual(fake.asked, [None, "1"])

    def test_a_revised_point_replaces_and_others_stay(self):
        hi.store(self.db, "steps", [steps("2027-01-09"), steps("2027-01-09", 5), steps("2027-01-09", source="phone")])
        hi.store(self.db, "steps", [steps("2027-01-09", count="99")])
        held = hi.read_day(self.db, "steps", "2027-01-09")
        self.assertEqual(sorted(p["steps"]["count"] for p in held), ["10", "10", "99"])

    def test_a_night_revised_across_midnight_is_held_once(self):
        def night(name, start):
            return {"name": name, "sleep": {"interval": {"startTime": start, "endTime": "2027-01-10T07:00:00Z"}}}
        hi.store(self.db, "sleep", [night("a", "2027-01-09T23:50:00Z"), night("b", "2027-01-09T14:00:00Z")])
        hi.store(self.db, "sleep", [night("a", "2027-01-10T00:10:00Z")])
        self.assertEqual([p["name"] for p in hi.read_day(self.db, "sleep", "2027-01-09")], ["b"])
        self.assertEqual([p["name"] for p in hi.read_day(self.db, "sleep", "2027-01-10")], ["a"])
        hi.store(self.db, "sleep", [night("a", "2027-01-09T23:55:00Z")])
        self.assertEqual(self.days("sleep"), ["2027-01-09"])

    def test_points_whose_name_has_no_id_stay_apart(self):
        def night(when):
            return {"name": "users/1/dataTypes/respiratory-rate-sleep-summary/dataPoints/",
                    "respiratoryRateSleepSummary": {"sampleTime": {"physicalTime": when}}}
        nights = [night("2026-12-01T06:00:00Z"), night("2026-12-02T06:00:00Z"), night("2026-12-02T14:00:00Z")]
        for n in nights:
            hi.store(self.db, "respiratory-rate-sleep-summary", [n])
        held = [hi.read_day(self.db, "respiratory-rate-sleep-summary", d) for d in ("2026-12-01", "2026-12-02")]
        self.assertEqual([len(h) for h in held], [1, 2])

    def test_a_look_at_the_data_does_not_stop_a_sync(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "health.db")
            writer = hi.open_db(path)
            hi.store(writer, "steps", [steps("2026-12-01")])
            writer.commit()
            hi.store(writer, "steps", [steps("2026-12-02")])
            reader = hi.open_db(path)
            reader.execute("BEGIN")
            self.assertEqual(reader.execute("SELECT day FROM days").fetchall(), [("2026-12-01",)])
            writer.commit()
            writer.close()
            reader.close()

    def test_own_foods_are_kept_and_the_public_catalogue_is_not_walked(self):
        def food(n, level):
            return {"name": f"users/1/dataTypes/food/dataPoints/{n}",
                    "food": {"displayName": "x", "accessLevel": "FOOD_ACCESS_LEVEL_" + level}}
        fake = Fake([[food(1, "PRIVATE"), food(2, "PUBLIC")], [food(3, "PUBLIC")], [food(4, "PUBLIC")]])
        for _ in range(2):   # the second sync starts from the top again
            fake.asked.clear()
            self.assertEqual(hi.sync_pages(self.db, fake, "food", False, TODAY), 1)
            self.assertEqual(fake.asked, [None, "1"])
        self.assertEqual([p["name"][-2:] for p in hi.read_day(self.db, "food", "undated")], ["/1"])
        within = [[food(5, "PUBLIC"), food(6, "PRIVATE")], [food(7, "PUBLIC")]]
        across = [[food(1, "PRIVATE"), food(5, "PUBLIC")], [food(8, "PRIVATE")], [food(7, "PUBLIC")]]
        for pages, held in ((within, 2), (across, 3)):   # what it saw is kept
            with self.assertRaisesRegex(hi.Refused, "no longer listed before"):
                hi.sync_pages(self.db, Fake(pages), "food", False, TODAY)
            self.assertEqual(len(hi.read_day(self.db, "food", "undated")), held)

    def test_labels_at_one_time_stay_apart(self):
        def zone(name):
            return {"timeInHeartRateZone": {"heartRateZoneType": name, "interval": {
                "startTime": "2027-01-09T08:00:00Z", "endTime": "2027-01-09T08:01:00Z"}}}
        hi.store(self.db, "z", [zone("PEAK"), zone("CARDIO")])
        self.assertEqual(len(hi.read_day(self.db, "z", "2027-01-09")), 2)

    def test_each_kind_of_record_finds_its_day(self):
        date = {"year": 2027, "month": 1, "day": 9}
        for point, day in (
                (steps("2027-01-09"), "2027-01-09"),
                ({"heartRate": {"sampleTime": {"physicalTime": "2027-01-09T01:02:03Z"}}}, "2027-01-09"),
                ({"dailyRestingHeartRate": {"date": date}}, "2027-01-09"),
                ({"civilStartTime": {"date": date}, "totalCalories": {"kcalSum": 1}}, "2027-01-09"),
                ({"name": "users/1/dataTypes/food/dataPoints/2", "food": {"displayName": "rice"}}, "undated")):
            self.assertEqual(hi.day_of(point), day)

    def test_rollups_cover_every_day_since_the_first_steps(self):
        hi.sync_pages(self.db, Fake([[steps("2026-12-01")]]), "steps", False, TODAY)
        fake = Fake([])
        hi.sync_rollup(self.db, fake, "total-calories", False, TODAY)
        self.assertEqual(hi.iso(fake.asked[0]["range"]["start"]["date"]), "2026-12-01")
        self.assertEqual(hi.iso(fake.asked[-1]["range"]["end"]["date"]), "2027-01-11")
        for a, b in zip(fake.asked, fake.asked[1:]):
            self.assertEqual(a["range"]["end"], b["range"]["start"])

    def test_rollups_wait_until_the_steps_walk_has_finished(self):
        walk, totals = Fake([[steps("2027-01-09")], [steps("2019-01-01")]], break_at=1), Fake([])
        with self.assertRaises(hi.Refused):
            hi.sync_pages(self.db, walk, "steps", False, TODAY)
        with self.assertRaises(hi.Refused):
            hi.sync_rollup(self.db, totals, "total-calories", False, TODAY)
        self.assertEqual(totals.asked, [])
        hi.sync_pages(self.db, walk, "steps", False, TODAY)
        hi.sync_rollup(self.db, totals, "total-calories", False, TODAY)
        self.assertEqual(hi.iso(totals.asked[0]["range"]["start"]["date"]), "2019-01-01")

    def test_a_stopped_rollup_resumes_near_where_it_was(self):
        hi.sync_pages(self.db, Fake([[steps("2026-01-01")]]), "steps", False, TODAY)
        with self.assertRaises(hi.Refused):
            hi.sync_rollup(self.db, Fake([], rollup_break=4), "total-calories", False, TODAY)
        fake = Fake([])
        hi.sync_rollup(self.db, fake, "total-calories", False, TODAY)
        # three windows of 14 days held, less the overlap
        self.assertEqual(hi.iso(fake.asked[0]["range"]["start"]["date"]), "2026-01-29")
        self.assertEqual(hi.iso(fake.asked[-1]["range"]["end"]["date"]), "2027-01-11")


if __name__ == "__main__":
    unittest.main()
