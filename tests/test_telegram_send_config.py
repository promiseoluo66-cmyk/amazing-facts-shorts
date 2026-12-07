"""Telegram sender configuration must not poll a bot with an active webhook."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TelegramSenderConfigTests(unittest.TestCase):
    def test_missing_chat_id_fails_closed_without_polling(self):
        repo = Path(__file__).resolve().parents[1]
        script = repo / "scripts" / "telegram_send.py"
        env = os.environ.copy()
        env.update({
            "TELEGRAM_BOT_TOKEN": "test-token-not-used",
            "TELEGRAM_CHAT_ID": "",
            "EVENT_NAME": "workflow_dispatch",
            "JOB_ID": "telegram-config-test",
        })
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, str(script), "fail"],
                cwd=folder, env=env, capture_output=True, text=True, timeout=10,
            )
        self.assertEqual(result.returncode, 0)
        self.assertIn("TELEGRAM_CHAT_ID secret is missing", result.stdout)
        self.assertNotIn("getUpdates", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
