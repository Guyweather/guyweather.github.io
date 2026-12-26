from datetime import date, timedelta, datetime
import unittest
import weekly_eto as w


class ExplicitCycle(unittest.TestCase):
    def test_exact_targets(self):
        rows = list(w.compare(w.load()))
        expected = {(site, (date(2026,6,2)+timedelta(days=i)).isoformat())
                    for site in w.NAMES for i in range(176)}
        self.assertEqual({(r['site'],r['day']) for r in rows},expected)
        self.assertEqual(len(rows),1056)
        self.assertEqual(len({r['issue_utc'] for r in rows}),26)
        for row in rows:
            self.assertFalse(row["publication_allowed"] or row["availability_verified"])
            t=datetime.fromisoformat(row['issue_utc'])
            d=date.fromisoformat(row['day'])
            self.assertGreater(datetime.fromisoformat(row['retrieved_utc']).date(),d)
            self.assertIn((d-t.date()).days,range(1,8))
            self.assertEqual(row['day_after_issue'],(d-t.date()).days)
        print("26 explicit archived cycles, 1,056 distinct site-days, retrospective only")

    def test_wrong_run_missing_issue_or_changed_body(self):
        records = w.load()
        for case in [records[:-1], records[::-1],
                     [dict(records[0],body=records[0]['body']+' ')]+records[1:]]:
            with self.assertRaises(ValueError):
                list(w.compare(case))
