# Amazing Facts Explained: status and handoff

Written 21 November 2026 by Claude (chat with Promise) so another AI can continue from here.
It adds to the earlier handoff of 14 November, which Promise has. Nothing below contains secret values.

## 0. Read this first: possible problem found on 21 November

- On 14-15 November the whole chain worked: schedule or manual start -> picker -> script generator -> video -> Telegram. A banana video arrived on Telegram.
- On 17 November Claude pushed large changes (section 3). The last job-result commit in the repo is `run-29` (17 November, 09:10 UTC), which ran the OLD footage code.
- Since then the scheduled picker has kept running (topic-list and script-generator commits on 19, 20 and 21 November), but **there is no job-result commit and no new folder under `output/jobs` after run-29**. So the video workflow (`make-video.yml`) is either not starting or stopping before it saves.
- Not diagnosed. Claude's GitHub connector in that chat could read files and commits but not Actions logs. First job for whoever continues: open https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions, look at the newest "Make video" runs, and read the failing step. Candidates, none confirmed: a mistake in `make-video.yml` (commit c926ac1), an error in `scripts/footage.py` or `scripts/clip_judge.py` (never run before 21 November), Actions minutes, or the chain from the script generator no longer starting the video workflow.
- Also ask Promise whether any video arrived on Telegram since 17 November.

## 1. Goal and rules

Three fact Shorts a day, made automatically, delivered to Promise on Telegram. He checks the facts and posts by hand. Budget is zero. Tone: entertaining and curiosity-driven, deep male voice, not a documentary feel.

## 2. How it runs (GitHub Actions, repo promiseoluo66-cmyk/amazing-facts-shorts, private, branch main)

- `daily.yml`: 08:30, 14:30, 19:30 UTC, or when `data/run-now.txt` changes (a way to start a run without the Actions page). Runs `scripts/pick_topic.py`: takes the next Ready topic from `data/topics.json`, researches it with Tavily (reputable sites first), starts `script-generator.yml`. Input `drops` counts topics dropped in a row.
- `script-generator.yml`: DeepSeek via the Wekoya Bridge writes the script JSON from the sources (title, hook, narration, scenes, topic_word, emphasis, claims_to_verify, used_sources).
- `make-video.yml`: starts after a successful script run. Fact-check (`factcheck.py`), voice (`voice.py`, Piper `en_US-joe-medium`), footage and render and quality gate (`make_gate.sh` -> `footage.py`, `render.py`, `video_check.py`), then `telegram_send.py`. Files are saved under `output/jobs/<job id>/`.
- `analytics.yml`: daily 06:00 UTC, or when `data/run-analytics.txt` changes. Read-only YouTube numbers into `data/analytics/`.
- Old test workflows (deepseek-test, footage, voiceover, Stage A to F) can be deleted.
- DeepSeek via Wekoya Bridge: uses the OpenAI-compatible chat-completions endpoint, `deepseek-v4.1-flash`, an 8000-token response budget and bounded retries for transient failures.

Workflow secrets include WEKOYA_API_KEY, PIXABAY_API_KEY, TELEGRAM_BOT_TOKEN, GEMINI_API_KEY, TAVILY_API_KEY, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET and GOOGLE_REFRESH_TOKEN. Telegram chat ID 8056941502 is written into the workflows as a fallback (not a secret). Bot: @AmazingFactsDeliveryBot.

## 3. Built on 17 November (NOT yet verified by a real run)

1. **Gemini clip check before rendering** (`scripts/clip_judge.py`, `scripts/footage.py`). For each scene, up to 4 Pixabay candidates are shown to Gemini as one preview frame each. Gemini picks the clip that fits the sentence and topic, or says none fits and why. If none fits, DeepSeek writes new search phrases using Gemini's reason, and the search is repeated up to 2 more times. If Gemini is unavailable, the old tag-based pick is used and nothing is dropped.
2. **Drop the topic when no clip fits.** More than 1 failed scene (`MAX_FAILED_SCENES`) writes `output/footage/drop.json` and exits with code 3. `make_gate.sh` then runs `scripts/drop_topic.py mark` (topic marked "No good footage" in `data/topics.json`, Telegram message) and the workflow's last step runs `drop_topic.py next`, which starts `daily.yml` again with `drops` + 1. After 3 drops in a row it stops and says so. Push-triggered runs never mark, message or restart.
3. `pick_topic.py` now writes `output/pick-context.json` (topic id, topic, drops) so later steps know which topic a video belongs to. The refill prompt now prefers topics a camera can film.
4. **Analytics** (`scripts/analytics.py`, `analytics.yml`). Verified working on 17 November: it signed in and read the channel. The channel is called FactShock and had 0 videos then. The summary is saved in `data/analytics/summary.md`. It is not yet used to steer topics or script prompts (Promise wants this once videos have data).

## 4. YouTube and Google Cloud

- Google Cloud project `amazing-facts-analytics`, YouTube Analytics API and YouTube Data API v3 enabled, OAuth client `analytics-client`, scopes read-only (`yt-analytics.readonly`, `youtube.readonly`). The app is in **Testing** mode, so the refresh token **expires 7 days after it was issued** (new token saved 17 November, so around 24 November). When it expires, the analytics workflow sends "Google sign-in has expired" to Telegram. Fix: redo the sign-in in https://developers.google.com/oauthplayground (own credentials, Access type Offline, the two scopes) and update the secret GOOGLE_REFRESH_TOKEN. The Publish app button was greyed out; the cause was never found.
- Promise's old client secret was pasted into a chat on 17 November. He was asked to delete the older secret in Google Cloud; not confirmed.
- **Auto-posting is not possible yet.** Per Google's documentation, uploads through the YouTube API from an unaudited project are restricted to private. The audit application has not been started. Plan: keep Telegram as the main route; once the audit passes, add auto-post with Telegram as the fallback; keep a human check before anything goes public.
- Monetization risk was explained to Promise: YouTube's rule on mass-produced, repetitive content. Suggestion: start with one video a day and vary scripts and scene looks.
- Promise asked whether a second niche (a stickman JSON-to-video explainer channel on history and business) can share the channel. Advice given: possible, but mixed niches confuse recommendations; separate channels or a clear format split are safer. Waiting for him to say whether the stickman videos are Shorts or long videos.

## 5. ChatGPT's work (branch `video-enhancement-preview`, draft PR #1, not merged)

Claude reviewed commit 48ff2ba on 21 November by reading the code. Nothing has been run or merged.
- `scripts/render.py`: optional enhancement (env `VIDEO_ENHANCEMENT`, default on): `hqdn3d` denoise on the source before resize, `eq` (contrast 1.03, saturation 1.05) after the final crop, `unsharp` sharpening at the end, a retry loop on CRF to stay under 48 MB, and a check that the output is 1080x1920 at 30 fps. This matches what Claude advised.
- `scripts/footage.py`: prefers sources of 1080p or better (+20 score), built on top of the Gemini version above.
- `.github/workflows/video-enhancement-ab-test.yml` and `scripts/video_ab_test.py`: a manual A/B comparison on archived job S18. Not read in full by Claude. A `workflow_dispatch` workflow that exists only on a branch may not be startable until it is on `main`; unverified.
- Real-ESRGAN and RIFE were judged not practical on free GitHub runners (no GPU); this is an estimate, not a measurement.
- Do not merge before the main video workflow is confirmed working again (section 0), because the branch is built on the same unverified code.

## 6. Next steps in order

1. Diagnose why no video jobs have been saved since 17 November (section 0) and fix it.
2. Confirm the Gemini clip check works on a real run: look for "Gemini clip check: on" in `output/jobs/<id>/footage-status.txt`, and check what it accepted and rejected.
3. Confirm a dropped topic restarts the next one and stops after 3.
4. Merge or discard the enhancement branch after an A/B result.
5. Make analytics feed the picker and script prompts (after videos have data). Write job status back to the Google Sheet only if Promise still wants it (nothing updates the Sheet now).
6. Upload-audit application, then optional auto-post with Telegram as the fallback.
7. Decide on the second niche.

## 7. Working with Promise

He is 18, a beginner, on an Android phone (Chrome). One phone step at a time, short and tap by tap, wait for his reply. He says things like "check", "done", "added". Do things through connectors yourself when you can. Never ask for keys in chat: secrets go in through https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/settings/secrets/actions/new. He dictates by voice, so messages can contain misheard words ("ignition mode" meant Chrome's incognito mode). He is often signed out of GitHub in incognito, which shows 404 on private pages. Be plain about what is unverified; several earlier guesses about causes were wrong. Avoid common AI-writing signs.
