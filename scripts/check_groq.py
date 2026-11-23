"""Verify that the configured Groq key can access the required Qwen vision model."""
import sys
import clip_judge

client = clip_judge.GroqJudge()
if not client.key:
    print("BLOCKED: GROQ_API_KEY is missing from GitHub Actions secrets")
    sys.exit(1)
if not client.check_model_access():
    print("BLOCKED: " + client.note)
    sys.exit(1)
print("GROQ_VISION_READY=true")
print("Groq vision model access confirmed: " + clip_judge.MODEL_ID)
