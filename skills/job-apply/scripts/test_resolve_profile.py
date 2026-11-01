import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from resolve_profile import BINDINGS, PROFILE_REF, load_context, select_context


class ProfileRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.as_of = date(2026, 11, 1)
        self.profile = {
            "version": 2, "profileRef": PROFILE_REF,
            "knownFacts": [{"key": "citizenship", "value": True, "scope": "AU work rights"},
                           {"key": "atsi", "value": False}],
            "batchScopedEvidence": [{"applicationIds": ["role-a", "role-b"],
                                     "date": "2026-11-01", "source": "batch-receipt.md",
                                     "answers": {"salary": 190000, "notice": 4}}],
            "roleScopedEvidence": [{"applicationId": "role-a", "date": "2026-11-01",
                                    "answers": {"adjustments": False,
                                                "id": {"disposition": "declined", "value": ""}}}],
            "consentFields": ["termsConsent"],
            "conflicts": [{"keys": ["employment"], "reason": "two original dates differ"}],
            "applicationEvidenceRefs": [{"applicationId": "role-a", "receipt": "receipt.md"}],
        }

    def select(self, fields, app):
        return select_context(self.profile, fields, app, self.as_of)

    def test_new_role_gets_standing_fact_but_not_batch_salary_or_notice(self):
        result = self.select(["citizenship", "salary", "notice"], "new-role")
        self.assertTrue(result["answers"]["citizenship"]["value"])
        self.assertEqual({x["key"] for x in result["needsReview"]}, {"salary", "notice"})
        self.assertEqual(result["needsReview"][0]["previousAnswers"][0]["value"], 190000)

    def test_original_batch_recovers_answers_and_explicit_blanks(self):
        result = self.select(["salary", "notice", "adjustments", "id"], "role-a")
        self.assertEqual(result["answers"]["salary"]["value"], 190000)
        self.assertEqual(result["answers"]["notice"]["value"], 4)
        self.assertIs(result["answers"]["adjustments"]["value"], False)
        self.assertEqual(result["answers"]["id"]["value"]["disposition"], "declined")
        self.assertFalse(result["submissionAuthorization"])
        self.assertEqual(result["applicationEvidenceRefs"][0]["receipt"], "receipt.md")

    def test_sensitive_answer_does_not_cross_employers(self):
        result = self.select(["adjustments", "atsi"], "role-b")
        self.assertNotIn("adjustments", result["answers"])
        self.assertIs(result["answers"]["atsi"]["value"], False)

    def test_past_consent_is_never_an_action_approval(self):
        self.profile["roleScopedEvidence"][0]["answers"]["termsConsent"] = True
        result = self.select(["termsConsent"], "role-a")
        self.assertEqual(result["answers"], {})
        self.assertEqual(result["needsReview"][0]["reason"], "fresh-action-approval-required")
        self.assertFalse(result["submissionAuthorization"])

    def test_conflicts_and_missing_facts_remain_unresolved(self):
        result = self.select(["employment", "unknown"], "new-role")
        self.assertEqual([r["reason"] for r in result["needsReview"]],
                         ["source-conflict", "not-recorded"])

    def test_multiple_scoped_values_do_not_silently_choose_latest(self):
        self.profile["roleScopedEvidence"].append(
            {"applicationId": "role-a", "date": "2026-11-01", "answers": {"salary": 200000}})
        result = self.select(["salary"], "role-a")
        self.assertNotIn("salary", result["answers"])
        self.assertEqual(result["needsReview"][0]["reason"], "conflicting-scoped-answers")

    def test_expired_and_noncurrent_facts_are_not_reused(self):
        self.profile["knownFacts"] += [
            {"key": "availability", "value": "tomorrow", "validUntil": "2026-10-31"},
            {"key": "old", "value": "present", "status": "historical"}]
        result = self.select(["availability", "old"], "new-role")
        self.assertEqual([r["reason"] for r in result["needsReview"]],
                         ["expired-fact", "noncurrent-fact"])

    def fixture(self, root, target="profile.json"):
        binding = root / BINDINGS
        binding.parent.mkdir(parents=True)
        binding.write_text(json.dumps({"version": 1, "profiles": {PROFILE_REF: {"path": target}}}))
        (root / "profile.json").write_text(json.dumps(self.profile))

    def test_binding_resolves_requested_fields_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            result = load_context(root, ["atsi"], "new-role", self.as_of)
            self.assertEqual(set(result["answers"]), {"atsi"})
            self.assertEqual(len(result["profileSha256"]), 64)
            self.assertNotIn("knownFacts", result)

    def test_binding_rejects_path_escape_and_identity_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root, "../outside.json")
            with self.assertRaisesRegex(ValueError, "escapes"):
                load_context(root, ["atsi"], None, self.as_of)
            binding = root / BINDINGS
            binding.write_text(json.dumps({"version": 1, "profiles": {PROFILE_REF: {"path": "profile.json"}}}))
            profile = {**self.profile, "profileRef": "wrong-profile"}
            (root / "profile.json").write_text(json.dumps(profile))
            with self.assertRaisesRegex(ValueError, "identity/version"):
                load_context(root, ["atsi"], None, self.as_of)

    def test_binding_rejects_symlink_outside_vault(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as other:
            root = Path(tmp)
            self.fixture(root, "linked.json")
            outside = Path(other) / "private.json"
            outside.write_text("{}")
            (root / "linked.json").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "escapes"):
                load_context(root, ["atsi"], None, self.as_of)


if __name__ == "__main__":
    unittest.main()
