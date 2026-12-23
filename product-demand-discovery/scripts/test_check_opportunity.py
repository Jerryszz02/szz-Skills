import unittest
from check_opportunity import check


class OpportunityTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(key="demo", competitors=5,
                        demand=[20, 15, 15, 10, 10], market=[20, 15, 15, 10, 10],
                        gap=[20, 20, 15, 10, 5],
                        evidence=[dict(author=str(i), material=str(i),
                                       url=f"https://example.org/{i}", source_type=str(i % 3))
                                  for i in range(8)])

    def test_boundary(self):
        self.assertEqual(check(self.row)["failed_checks"], [])
        self.row["gap"][-1] -= 1
        self.assertEqual(check(self.row)["overall"], 69.75)
        self.assertEqual(check(self.row)["failed_checks"], ["overall"])

    def test_high_average_cannot_mask_low_component(self):
        self.row.update(demand=[20, 15, 15, 10, 4], market=[30, 20, 20, 20, 10])
        self.assertEqual(check(self.row)["failed_checks"], ["demand"])

    def test_invalid_factors(self):
        for values in ([25], [26, 0, 0, 0, 0], [True]*5, [-1]*5):
            with self.assertRaises(ValueError):
                check(dict(self.row, demand=values))

    def test_evidence_shortfall(self):
        self.row["evidence"].pop()
        for i, row in enumerate(self.row["evidence"]):
            row["source_type"] = str(i % 2)
        self.assertEqual(check(self.row)["failed_checks"], ["evidence", "source_types"])

    def test_distinct_comments_in_one_thread(self):
        for i, row in enumerate(self.row["evidence"][:2]):
            row["url"] = f"https://example.org/thread#comment-{i}"
        self.assertEqual(check(self.row)["failed_checks"], [])
        self.row["evidence"][1]["url"] = self.row["evidence"][0]["url"]
        with self.assertRaisesRegex(ValueError, "Duplicate url"):
            check(self.row)

    def test_duplicates(self):
        for field, value in [("url", "https://example.org/1"),
                             ("author", " 1 "), ("material", "1")]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Duplicate"):
                rows = [dict(row) for row in self.row["evidence"]]
                rows[0][field] = value
                check(dict(self.row, evidence=rows))

    def test_competitors(self):
        for count in (6, 10):
            self.row["competitors"] = count
            self.assertEqual(check(self.row)["failed_checks"], ["shared_gap"])
            self.assertEqual(check(dict(self.row, shared_gap_verified=True))["failed_checks"], [])
        self.assertEqual(check(dict(self.row, competitors=11))["failed_checks"], ["competition"])

    def test_index(self):
        self.assertEqual(check(self.row)["history"], "unchecked")
        index = {"opportunities": [{"key": "DEMO"}]}
        self.assertEqual(check(self.row, index)["history"], "known")
        self.assertEqual(check(dict(self.row, key="new"), index)["history"], "unlisted")
        index["opportunities"].append({"key": "demo"})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            check(self.row, index)
