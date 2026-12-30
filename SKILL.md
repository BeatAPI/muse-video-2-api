---
name: muse-video-2-api
description: Muse Video 2 API and Muse Image 2 examples in Python, Node.js, TypeScript and cURL, with a Python SDK and CLI.
---

# Muse Video 2 and Muse Image 2 API starter kit skill

Muse Video 2 is Meta's video generation model for 4–30 second 720p clips with synchronized audio and up to 10 reference images.

[Muse Video 2 API](https://beatapi.io/muse-video-2-api) · [Muse Video 2 video examples and prompts](https://beatapi.io/muse-video-2-prompts) · [API pricing](https://beatapi.io/pricing)

The Python SDK and CLI can generate a Muse Image 2 keyframe and pass its URL to Muse Video 2. The starter kit also includes Node.js, TypeScript and cURL examples.

## Authoritative Docs & Pricing
- Muse Video 2 API docs: https://beatapi.io/docs/api-reference/video-api/muse-video-2
- Muse Image 2 API docs: https://beatapi.io/docs/api-reference/image-api/muse-image-2
- Live pricing & API keys: https://beatapi.io/pricing · https://beatapi.io/dashboard
- **Muse Video 2**: `$0.01/s` (vs Meta official API `$0.08/s` · **87.5% off**; 4–30s 720p with native synced audio).
- **Muse Image 2**: `$0.008/img` flat across all aspect ratios (1 image per task).
- **Refunds & cancellation**: Failed tasks normally refund the reserved credits (subject to documented moderation-fee exceptions; reconcile via `data.usage.credits_charged` and `credits_settled`; queued tasks can be cancelled via `POST /v1/tasks/{task_id}/cancel`).

## Exact Parameter Contracts (Avoid HTTP 400)

### `POST https://api.beatapi.io/v1/videos/tasks` (`muse-video-2`)
- **Allowed**: `model` (`"muse-video-2"`), `prompt` (1–5000 chars), `reference_images` (1–10 public HTTPS URLs, ≤40 MB), `duration` (4–30 whole seconds, default `10`), `aspect_ratio` (`21:9|16:9|4:3|1:1|3:4|9:16`, default `16:9`), `resolution` (`720p` only), `callback_url` (≤2048 chars HTTPS).
- **Blocked (400 if sent)**: `images`, `reference_videos`, `reference_audios`, `generate_audio`, `seed`, `task_type`. Every video includes native synced audio automatically.

### `POST https://api.beatapi.io/v1/images/tasks` (`muse-image-2`)
- **Allowed**: `model` (`"muse-image-2"`), `prompt` (1–5000 chars), `images` (1–10 public HTTPS URLs, ≤40 MB · field is `images`, NOT `reference_images`), `aspect_ratio` (`auto|1:1|16:9|9:16|4:3|3:4`, default `auto`), `callback_url` (≤2048 chars HTTPS).
- **Blocked (400 if sent)**: `resolution`, `size`, `output_format`, `quality`, `seed`, `background`, `enhance_prompt`, `n`, `reference_images`.

### Async Task Helpers
- Poll: `GET https://api.beatapi.io/v1/tasks/{task_id}` (default `8s` video / `5s` image; honor `data.poll_after_seconds`).
- Cancel queued task: `POST https://api.beatapi.io/v1/tasks/{task_id}/cancel`.
- Upload local image: `POST https://api.beatapi.io/v1/files` (`multipart/form-data`, ≤40 MB) -> pass `data.url`.
- Always attach `Idempotency-Key` (≤255 chars) on task creation retries.

## Quick CLI & SDK Usage
```bash
# Offline cost check & payload validation
beatapi-muse-video-2 estimate --model muse-video-2 --duration 10
beatapi-muse-video-2 validate --model muse-image-2 --json '{"model":"muse-image-2","prompt":"Studio watch"}'

# Generate keyframe with Muse Image 2 ($0.008) then animate 10s video ($0.10)
beatapi-muse-video-2 chain \
  --image-prompt "Matte black espresso machine on walnut counter, studio rim light" \
  --video-prompt "The espresso machine from the reference image pulls a rich shot, steam rising, realistic audio" \
  --duration 10
```
