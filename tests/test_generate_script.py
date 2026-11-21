import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from generate_script import first_json, validate_script


def valid_script():
    texts = [
        "Octopuses have a surprising trick hidden inside their bodies.",
        "Their blood uses a copper based molecule called hemocyanin.",
        "That molecule carries oxygen through the animal's body.",
        "It works differently from the iron based hemoglobin in humans.",
        "An octopus also has three separate hearts.",
        "Two hearts move blood toward the gills for oxygen.",
        "The third heart sends oxygenated blood around the rest of the body.",
    ]
    return {
        "title": "The Octopus Has Three Hearts",
        "hook": "Octopuses have a surprising trick hidden inside their bodies.",
        "narration": " ".join(texts),
        "topic_word": "octopus",
        "emphasis": ["three separate hearts", "copper based molecule", "oxygenated blood", "toward the gills"],
        "scenes": [{"text": t, "visual": "octopus underwater"} for t in texts],
        "hashtags": ["octopus", "animals", "#ScienceFacts", "#Ocean"],
        "claims_to_verify": ["An octopus has three hearts."],
        "used_sources": ["Source one describes octopus circulation."],
    }


class GenerateScriptValidationTests(unittest.TestCase):
    def test_extracts_json_with_code_fence(self):
        fence = chr(96) * 3
        obj = first_json(fence + "json\n" + '{"title":"Test"}' + "\n" + fence)
        self.assertEqual(obj["title"], "Test")

    def test_rejects_non_json(self):
        with self.assertRaises(ValueError):
            first_json("The model did not return JSON.")

    def test_valid_script_is_normalised(self):
        obj = validate_script(valid_script())
        self.assertEqual(len(obj["scenes"]), 7)
        self.assertTrue(all(tag.startswith("#") for tag in obj["hashtags"]))
        self.assertEqual(obj["visual_terms"][0], "octopus underwater")

    def test_rejects_visual_search_without_topic_word(self):
        obj = valid_script()
        obj["scenes"][3]["visual"] = "underwater animal"
        with self.assertRaisesRegex(ValueError, "must start with topic_word"):
            validate_script(obj)

    def test_rejects_missing_source_paraphrases(self):
        obj = valid_script()
        obj["used_sources"] = []
        with self.assertRaisesRegex(ValueError, "used_sources"):
            validate_script(obj)


if __name__ == "__main__":
    unittest.main()
