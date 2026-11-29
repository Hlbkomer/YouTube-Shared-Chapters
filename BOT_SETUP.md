# Bot publishing setup

The app reads this public library. Bot generation runs separately. No GitHub token belongs in the extension or public files.

## Change the bot's workflow

1. Before generating, check whether `chapters/<videoId>.json` already exists in this repository's `main` branch. Reuse it unless you intentionally want to refresh the chapters. Use the authenticated GitHub Contents API from the bot when immediate consistency matters; the Pages copy appears after deployment and may be cached.
2. Keep the current search-grounded generation step when no shared result exists.
3. Validate and publish the generated chapter text using `scripts/publish.py` below, or write the equivalent JSON using your current GitHub client. A successful publication commits the record; Actions then validates and deploys it.
4. Treat publication failure as a retry of the saved output, not a reason to call the model again. Keep the generated text and original generation metadata in the bot's existing job output until publication succeeds.
5. Posting a YouTube comment is now optional, for viewers without the extension. App discovery no longer reads comments.

The bot's code and scheduler have not been changed by this setup. Integrate the publishing call where your generation currently finishes. Serialize simultaneous updates to the same video's file. Batch commits if you publish many videos together.

## Publisher credential

Create a fine-grained GitHub personal access token owned by `Hlbkomer`, restricted to **YouTube-Shared-Chapters**, with **Contents: read and write**. Store it as the bot's secret environment variable `SHARED_CHAPTERS_TOKEN`. It needs no permission to edit workflows or app code. If the bot runs in another GitHub repository, its built-in `GITHUB_TOKEN` does not grant write access here; supply the restricted publisher token or a GitHub App installation token instead.

The checked-in scripts require Python 3.10 or newer and no third-party packages. Clone or download this repository into the bot's existing environment, then call:

```sh
python3 scripts/publish.py \
  --video-id '9mFfyMWGKiw' \
  --input '/path/to/generated-chapters.txt' \
  --model 'ACTUAL_MODEL_ID' \
  --generated-at '2026-11-29T12:00:00Z' \
  --search-grounded
```

Add `--dry-run` to print validated JSON without a token or network access. Omit `--search-grounded` if the particular generation did not use search grounding. Pass the original `--generated-at` when retrying or importing older output; it defaults to the current time for a new generation. The publisher creates or updates the file on `main` and leaves an identical record unchanged. A commit conflict should be retried with the same saved input and metadata.

Example Python integration after generation, using a process environment that already contains the secret:

```python
subprocess.run([
    "python3", "/path/to/YouTube-Shared-Chapters/scripts/publish.py",
    "--video-id", video_id,
    "--input", chapter_output_path,
    "--model", actual_model_id,
    "--generated-at", actual_generation_time_iso8601,
    "--search-grounded",
], check=True)
```

## Import existing results

Backfill the bot's saved chapter output so previously generated videos are available through the library too. Do not regenerate just to move storage. If the only copy is in an existing comment, import that text once outside the extension. Use the publisher when the original model and generation time are known. If provenance is unknown, prepare the minimal JSON below with only the three required fields (optionally `sourceCommentId`), validate it and commit it directly to `chapters/<videoId>.json`. Omit unknown metadata rather than substituting the current model, date or a guessed grounding claim.

## Record format

```json
{
  "schemaVersion": 1,
  "videoId": "9mFfyMWGKiw",
  "chapters": [
    { "startSeconds": 1, "title": "Introduction" },
    { "startSeconds": 171, "title": "Next topic" }
  ],
  "generatedAt": "2026-11-29T12:00:00Z",
  "model": "ACTUAL_MODEL_ID",
  "searchGrounded": true
}
```

Required fields are `schemaVersion`, `videoId` and `chapters`. Optional provenance fields are `generatedAt`, `model`, `searchGrounded` and `sourceCommentId`. Omit unknown provenance instead of inventing it. Only these fields are accepted. Do not publish transcripts, prompts, browsing history, credentials or private-video data.

The filename must match `videoId`. Use 2 to 300 chapter entries with integer, strictly increasing `startSeconds` from 0 to 359999 and one-line titles of 1 to 300 characters. Starting at `00:00`, `00:01` or later is accepted without shifting times. Files must fit within 128 KiB. The text publisher ignores headings and attribution lines, preserves times, and rejects malformed timestamp rows.

## Validation and deployment

```sh
python3 -m unittest discover -s tests
python3 scripts/build.py
```

Only validated chapter JSON, the schema and a small index page enter `_site`. A push to `main` runs the pinned official Pages workflow. Watch its result in Actions before expecting a new file to be live. Existing app results remain stable for their page session; the native client caches successful reads for an hour, missing files for five minutes and transient failures for 15 seconds.

GitHub Pages logs request IP addresses for security. The app's lookup contains the video ID in the file path and does not send a transcript or provider credential. Hosting remains subject to GitHub Pages size and traffic limits.
