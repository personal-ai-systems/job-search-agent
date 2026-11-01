from copy import deepcopy
import unittest
from audit_tracker import audit


def row(day, role, status="Applied", link="https://employer.example/role"):
    return {"values": [{"userEnteredValue": {"numberValue": day}},
                       {"userEnteredValue": {"stringValue": role}},
                       {"userEnteredValue": {"stringValue": status}, "hyperlink": link}]}


def snapshot(rows):
    return {"sheets": [{"properties": {"sheetId": 1, "title": "Applications"},
                        "data": [{"startRow": 5, "rowData": [row(0, "header")] + rows}]}]}


class TrackerReadbackTests(unittest.TestCase):
    def test_sort_preserves_whole_records(self):
        old = snapshot([row(1, "old"), row(3, "new"), row(2, "middle", "Rejected")])
        new = snapshot([row(3, "new"), row(2, "middle", "Rejected"), row(1, "old")])
        self.assertTrue(audit(old, new)["valid"])

    def test_split_record_or_wrong_hyperlink_fails(self):
        old = snapshot([row(1, "old"), row(2, "new")])
        new = snapshot([row(2, "new", link="https://wrong.example"), row(1, "old")])
        self.assertFalse(audit(old, new)["valid"])

    def test_lost_or_duplicate_record_fails(self):
        old = snapshot([row(1, "old"), row(2, "new")])
        new = snapshot([row(2, "new"), row(2, "new")])
        self.assertFalse(audit(old, new)["valid"])

    def test_correct_records_wrong_order_fails(self):
        old = snapshot([row(1, "old"), row(2, "new")])
        self.assertFalse(audit(old, old)["valid"])

    def test_header_and_status_changes_are_detected(self):
        old = snapshot([row(1, "old", "Rejected")])
        new = deepcopy(old)
        new["sheets"][0]["data"][0]["rowData"][1] = row(1, "old", "Applied")
        self.assertFalse(audit(old, new)["valid"])
        new = deepcopy(old)
        new["sheets"][0]["data"][0]["rowData"][0] = row(9, "changed")
        self.assertFalse(audit(old, new)["valid"])

    def test_undated_records_stay_at_bottom_without_invented_dates(self):
        undated = row(1, "undated")
        undated["values"][0] = {}
        old = snapshot([undated, row(2, "dated")])
        new = snapshot([row(2, "dated"), undated])
        self.assertTrue(audit(old, new)["valid"])
        self.assertFalse(audit(new, old)["valid"])


if __name__ == "__main__":
    unittest.main()
