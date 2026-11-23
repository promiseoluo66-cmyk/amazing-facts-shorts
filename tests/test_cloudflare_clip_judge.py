import unittest
from unittest.mock import patch

from scripts.cloudflare_clip_judge import CloudflareJudge, MODEL_ID, first_json


class CloudflareJudgeTests(unittest.TestCase):
    def test_requires_both_account_id_and_api_token(self):
        with patch.dict("os.environ", {"CLOUDFLARE_ACCOUNT_ID": "", "CLOUDFLARE_API_TOKEN": ""}, clear=False):
            judge = CloudflareJudge()
        self.assertFalse(judge.available)
        self.assertIn("missing", judge.note)

    def test_model_is_vision_capable_llama(self):
        self.assertEqual(MODEL_ID, "@cf/meta/llama-3.2-11b-vision-instruct")

    def test_parses_json_object_from_model_response(self):
        self.assertEqual(first_json('Result: {"best": 2, "reason": "same subject"}'),
                         {"best": 2, "reason": "same subject"})


if __name__ == "__main__":
    unittest.main()
