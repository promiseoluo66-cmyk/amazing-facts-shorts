# Amazing Facts Telegram approval bridge

The production pipeline remains in GitHub Actions. Make.com is a small Telegram callback and command bridge only. It must not receive MP4 files or run video production.

## Existing bot

Use the existing Telegram bot connection for @AmazingFactsDeliveryBot. Do not create another bot and do not use the Global Lead Automation bot.

## Daily cadence and supervised test

The GitHub daily workflow targets three Telegram deliveries each day in Nigeria time (WAT, UTC+1): 09:00, 15:00 and 20:00. Scheduled starts are 30 minutes earlier (08:30, 14:30 and 19:30 WAT) to leave room for production. GitHub may delay scheduled starts and each video can take a different amount of time, so delivery times are targets, not guarantees.

Keep owner approval enabled for the first seven days of real runs. After the test week, review run success, fact-check and quality outcomes, Telegram delivery and upload results. Do not switch to automatic publishing based only on the calendar. Automatic publishing must be enabled deliberately after the review. During a future automatic-publishing mode, a failed upload must generate an alert and leave the Telegram-delivered MP4 available for manual posting.

## Video approval

The video workflow creates a committed pending record and uploads an artifact named pending-video-JOB_ID with a three-day retention period before sending Telegram.

The MP4 is attached to the Telegram approval message. The PREVIEW button only needs to answer that the preview is already attached; do not download large MP4s through Telegram.

Button callback data formats:
- af:approve:JOB_ID:SOURCE_RUN_ID
- af:reject:JOB_ID:SOURCE_RUN_ID
- af:preview:JOB_ID:SOURCE_RUN_ID

The Make scenario must:
1. Receive callback_query updates from the existing bot.
2. Verify callback_query.from.id against the owner's exact Telegram user ID.
3. Verify callback_query.message.chat.id against the configured private owner chat ID.
4. Reject all other senders and chats.
5. Acknowledge with answerCallbackQuery.
6. For approve/reject, POST to:
   https://api.github.com/repos/promiseoluo66-cmyk/amazing-facts-shorts/actions/workflows/approve-video.yml/dispatches

Use headers:
- Accept: application/vnd.github+json
- Authorization: Bearer [fine-grained GitHub token stored securely in Make]
- X-GitHub-Api-Version: 2022-11-28
- Content-Type: application/json

Body:
{
  "ref": "main",
  "inputs": {
    "job_id": "parsed job ID",
    "source_run_id": "parsed source run ID",
    "decision": "approve or reject"
  }
}

For preview, do not dispatch a workflow. Answer the callback: "The video preview is attached above."

The GitHub token in Make needs Actions: write permission for this repository. Keep it out of Telegram messages, source files and scenario logs.

## Control panel

The menu buttons use callback data:
- afm:menu
- afm:stats
- afm:latest
- afm:performance
- afm:video:VIDEO_ID (from a video-details button)
- afm:pipeline
- afm:pending
- afm:refresh
- afm:pause
- afm:resume
- afm:help

For afm:video:VIDEO_ID dispatch action video and include the video_id input. For /start, dispatch action menu.

After applying the same owner user-ID and chat-ID checks, POST to:
https://api.github.com/repos/promiseoluo66-cmyk/amazing-facts-shorts/actions/workflows/bot-control.yml/dispatches

Body:
{
  "ref": "main",
  "inputs": {
    "action": "the action after afm: (use video for afm:video:VIDEO_ID)",
    "video_id": "include the YouTube ID when action is video",
    "requester_id": "Telegram callback_query.from.id as a string"
  }
}

For owner-authenticated text messages, support these command aliases:
- /start or /menu -> action menu
- /help -> action help
- /status or /pipeline -> action pipeline
- /stats -> action stats
- /latest -> action latest
- /performance -> action performance
- /pending -> action pending
- /refresh -> action refresh
- /pause -> action pause
- /resume -> action resume

For every text command, verify message.from.id and message.chat.id against the same owner user ID and private chat ID before dispatching. Ignore unsupported text and return the help/menu guidance only to the verified owner.

The workflow sends the response from the existing bot.

## Telegram webhook ownership

Telegram permits only one webhook destination per bot. Before activating the Make instant listener, inspect getWebhookInfo and confirm whether an existing webhook is configured. Do not delete or replace an existing webhook without confirming the migration. Do not use getUpdates polling while a webhook is active.

## Safety

- The Make listener must validate both the Telegram user ID and chat ID.
- Use a fine-grained GitHub token limited to this repository; store it as a protected Make connection/credential.
- The GitHub approval workflow checks the stored job ID, source run ID and pending state.
- The approval workflow uses one global upload concurrency group and `queue: max`, so different video jobs cannot update the shared upload history simultaneously; up to 100 runs can wait in the queue.
- The per-job approval state blocks repeated clicks from uploading the same job twice.
- The upload workflow explicitly sets privacyStatus to private.
- Missing or expired artifacts produce a failure notice.
