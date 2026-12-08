import json
from pathlib import Path
import unittest

from morning import canonical_url, decisions, plan


CONFIG = json.loads((Path(__file__).parents[3] / "examples/workspace/morning-tracks.json").read_text())


def role(**values):
    return dict({"id": "board:10", "employer": "Example Studio", "title": "AI Engineer",
                 "url": "https://example.com/job/10?utm_source=alert&job=10"}, **values)


class MorningWorkflowTests(unittest.TestCase):
    def test_search_order_and_shared_mail_cursor(self):
        searches = plan(CONFIG, {"mail:build+manage+design": "message-42"})
        self.assertEqual(len(searches), 4)
        self.assertEqual(searches[1]["tracks"], ["build", "manage", "design"])
        self.assertEqual(searches[1]["cursor"], "message-42")

    def test_verified_original_routes_only_to_matching_cv(self):
        for title, cv in (("AI Engineer", "builder"), ("Senior Engineering Manager", "manager"),
                          ("AI Solution Architect", "designer")):
            result = list(decisions(CONFIG, [role(title=title, originalVerified=True,
                                                  fit="eligible")], []))[0]
            self.assertEqual((result["action"], result["cv"]), ("prepare", cv))

    def test_exact_aliases_preserve_existing_state(self):
        for state, action in (("Submitted verified", "retain"), ("Blocked", "continue")):
            existing = role(id="ats:14", aliases=["board:10"], status=state)
            result = list(decisions(CONFIG, [role()], [existing]))[0]
            self.assertEqual((result["action"], result["matchedId"]), (action, "ats:14"))

    def test_url_keeps_requisition_parameter_and_dedups_current_run(self):
        self.assertEqual(canonical_url(role()["url"]), "https://example.com/job/10?job=10")
        hits = list(decisions(CONFIG, [role(), role(id="mail:alias")], []))
        self.assertEqual(hits[1]["matchedId"], "board:10")
        self.assertNotEqual(canonical_url(role()["url"]),
                            canonical_url("https://example.com/job/10?job=11"))

    def test_title_collision_requires_original_requisition_evidence(self):
        existing = role(id="board:90", url="https://example.com/job/90", status="Submitted")
        got = list(decisions(CONFIG, [role()], [existing]))[0]
        self.assertEqual(got["action"], "reconcile")
        got = list(decisions(CONFIG, [role(distinctRequisitionVerified=True)], [existing]))[0]
        self.assertEqual(got["action"], "review")

    def test_unverified_or_ambiguous_roles_do_not_prepare(self):
        self.assertEqual(list(decisions(CONFIG, [role(fit="eligible")], []))[0]["action"],
                         "review")
        candidate = role(title="AI Engineer / Engineering Manager", originalVerified=True,
                         fit="eligible")
        self.assertEqual(list(decisions(CONFIG, [candidate], []))[0]["action"], "review")


if __name__ == "__main__":
    unittest.main()
