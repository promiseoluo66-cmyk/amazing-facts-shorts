# Amazing Facts Explained: YouTube Shorts automation

## Current architecture

The production pipeline runs in **GitHub Actions**. Make.com does not orchestrate video production and does not upload to YouTube. Its intended role is only the instant Telegram callback/command listener for the existing bot @AmazingFactsDeliveryBot.

The GitHub Actions pipeline discovers topics, researches claims, generates scripts, fact-checks them, and creates narration. Production video rendering now uses **Stickman Engine V2**: Wekoya Router (`deepseek-v4.1-flash`) creates a bounded visual-scene plan, then the local Pillow/FFmpeg renderer creates the vertical MP4 and runs the technical quality gate. The old Pixabay stock-footage renderer is paused and is not called by the production workflow. A completed video is sent to Telegram for owner review; YouTube upload remains behind the separate explicit approval workflow.

## Daily schedule and one-week supervised test

The daily workflow is scheduled three times every day for Nigeria time (WAT, UTC+1):
- Morning delivery target: 09:00 WAT (workflow starts at 08:30 WAT / 07:30 UTC).
- Afternoon delivery target: 15:00 WAT (workflow starts at 14:30 WAT / 13:30 UTC).
- Night delivery target: 20:00 WAT (workflow starts at 19:30 WAT / 18:30 UTC).

GitHub-hosted jobs can start late and video production time varies, so these are target delivery windows rather than guaranteed arrival times.

The scheduled daily workflow currently researches topics and creates scripts. It does not automatically start video rendering: the Script generator's `continue_to_video` option remains off by default. When explicitly enabled, the Stickman production workflow runs and sends the finished video to Telegram for owner review.

For the first seven days, every completed video remains in Telegram approval mode. No automatic YouTube publishing is enabled during this test. At the end of the seven days, review the actual runs, fact-check/quality results, Telegram delivery and upload outcomes before deciding whether to enable automatic publishing. The approval gate must not be removed just because seven days have passed. Any upload failure must leave the already-delivered Telegram video available for manual posting and send a clear failure notice.

## Upload safety

- A video must pass the fact-check and quality gates before an approval record is created.
- GitHub retains the exact MP4, script and quality report as a three-day workflow artifact.
- The Telegram message includes APPROVE & UPLOAD, REJECT VIDEO and PREVIEW VIDEO buttons.
- The production workflow does not upload to YouTube.
- Only the separate Telegram video approval workflow can upload after the owner's explicit approval, and it enforces private YouTube visibility.
- Make must verify the owner's Telegram user ID and private chat ID before dispatching approval or control workflows.
- Repeated approval presses are blocked by a persisted per-job state and GitHub Actions concurrency.
- If the artifact expires or cannot be downloaded, the job is marked failed and no upload occurs.

## Telegram control centre

The GitHub side includes workflows and scripts for:
- Approval, rejection, upload result and pending approval status.
- Channel lifetime statistics and processed 7-day / 28-day analytics.
- Latest videos and individual video details.
- Best-performing video summaries and pipeline run/step status.
- Pause and resume controls for new production starts.
- Daily and weekly analytics reports.

## Make listener setup still required

The Make.com instant Telegram listener is not connected by this repository change. Follow docs/telegram-approval-bridge.md to configure its callback routes and GitHub workflow-dispatch calls. Before setting the Make webhook, inspect the existing Telegram webhook and do not replace an active webhook without confirming its owner.

## Secrets

Never commit secrets, API keys, OAuth credentials or bot tokens. Existing GitHub Actions secrets are used:
- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID (the current fallback in the workflows is 8056941502)
- GOOGLE_CLIENT_ID
- GOOGLE_CLIENT_SECRET
- GOOGLE_REFRESH_TOKEN

The Make listener separately needs a fine-grained GitHub token restricted to this repository with Actions write access. Store it as a protected Make credential, never in scenario logs or Telegram messages.
