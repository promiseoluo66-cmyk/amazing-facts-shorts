import unittest

from scripts.footage_policy import validate_footage_entries


class FootagePolicyTests(unittest.TestCase):
    def test_accepts_complete_strictly_tag_matched_footage(self):
        entries = [
            {"found": True, "tag_checked": True, "judge_status": "tag_matched"},
            {"found": True, "tag_checked": True, "judge_status": "tag_matched"},
        ]
        self.assertTrue(validate_footage_entries(entries))

    def test_rejects_scene_without_matching_clip(self):
        entries = [
            {"found": True, "tag_checked": True, "judge_status": "tag_matched"},
            {"found": False, "tag_checked": False, "judge_status": "none"},
        ]
        with self.assertRaisesRegex(ValueError, "scene 1 has no matching clip"):
            validate_footage_entries(entries)

    def test_rejects_clip_without_strict_tag_check(self):
        entries = [{"found": True, "tag_checked": False, "judge_status": "tag_matched"}]
        with self.assertRaisesRegex(ValueError, "strict subject-tag matching"):
            validate_footage_entries(entries)

    def test_rejects_legacy_visual_judge_status(self):
        entries = [{"found": True, "tag_checked": True, "judge_status": "picked"}]
        with self.assertRaisesRegex(ValueError, "strict subject-tag matching"):
            validate_footage_entries(entries)

    def test_rejects_empty_footage_list(self):
        with self.assertRaisesRegex(ValueError, "empty or invalid"):
            validate_footage_entries([])


if __name__ == "__main__":
    unittest.main()
