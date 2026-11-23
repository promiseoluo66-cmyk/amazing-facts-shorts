"""Verify that the configured Groq key can access the required Qwen vision model."""
import os
import sys
import clip_judge

client = clip_judge.GroqJudge()
os.makedirs("output/footage", exist_ok=True)
if not client.key:
    client.note = "GROQ_API_KEY is missing from GitHub Actions secrets"
if not client.key or not client.check_model_access():
    detail = "Groq vision preflight failed\\nBLOCKED: " + client.note
    with open("output/footage/footage-status.txt", "w", encoding="utf-8") as report:
        report.write(detail + "\\n")
    print(detail)
    sys.exit(1)
print("GROQ_VISION_READY=true")
print("Groq vision model access confirmed: " + clip_judge.MODEL_ID)
