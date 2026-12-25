<a href="https://beatapi.io/muse-video-2-api?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api"><img src="./assets/readme-hero.webp" width="100%" alt="Meta Muse Video 2 and Muse Image 2 API starter kit on BeatAPI"></a>

[**Try Muse Video 2**](https://beatapi.io/muse-video-2-api?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api) · [Prompt gallery](https://beatapi.io/muse-video-2-prompts?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api) · [API docs](https://beatapi.io/docs/api-reference/video-api/muse-video-2?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api)

[YouTube · REST](https://www.youtube.com/watch?v=hC2K2Mi1SKA) · [日本語](https://www.youtube.com/watch?v=NMXSH49ry20) · [한국어](https://www.youtube.com/watch?v=XeqUflSUJVY) · [Русский](https://www.youtube.com/watch?v=ZuYoNF8W6_s)\
[vs Seedance 2.6](https://www.youtube.com/watch?v=3VsSGC-UBGY) · [日本語](https://www.youtube.com/watch?v=j4DKXfq4Mqg) · [한국어](https://www.youtube.com/watch?v=I5EDhvlm8tw) · [Русский](https://www.youtube.com/watch?v=hZEbmk3MnJY)\
[Spotify · EP09](https://open.spotify.com/episode/0BfkxP916YtdZ44YA953vz)

**Watch Walkthrough (YouTube):** [Muse Video 2 API + Muse Image 2 API: Pricing & Live Test](https://www.youtube.com/watch?v=2aDvG3wCizQ) · [Muse Image 2 API: $0.008 Pricing, Text & 10-Image Edit Live Test](https://www.youtube.com/watch?v=APan4yUcGqQ) (`00:00` Live Test · `00:35` Image 2 Prompts · `01:12` `reference_images` JSON · `03:00` Pricing & Retries)

**Watch Budget & Pricing Test (YouTube):** [Muse Video 2 API Pricing: 125 Clips for $10? Real Costs at $0.01/s](https://www.youtube.com/watch?v=l9SFnLskI_A) · [Muse Video 2 API — 125 роликов за 833,20 ₽? (RU)](https://www.youtube.com/watch?v=Ugxzk2jEmuI)

**[Muse Video 2 API](https://beatapi.io/muse-video-2-api?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api)** · **[Muse Image 2 API](https://beatapi.io/muse-image-2-api?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api)** · [Muse Video 2 Docs](https://beatapi.io/docs/api-reference/video-api/muse-video-2?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api) · [Muse Image 2 Docs](https://beatapi.io/docs/api-reference/image-api/muse-image-2?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api) · [Pricing](https://beatapi.io/pricing?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api) · [API Docs](https://beatapi.io/docs?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api) · [Dashboard](https://beatapi.io/dashboard?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api)

# Meta Muse Video 2 & Muse Image 2 API Starter Kit (Python, Node.js, TypeScript & cURL)

[![Try on RapidAPI](https://img.shields.io/badge/Try%20on-RapidAPI-0055DA?style=flat-square)](https://rapidapi.com/kh844257437/api/muse-video-2-muse-image-2-api-by-beatapi)

Zero-dependency Python SDK (`beatapi-muse-video-2`), CLI, TypeScript client, Node.js scripts, and cURL examples for **Meta Muse Video 2** (`muse-video-2`) and **Meta Muse Image 2** (`muse-image-2`) on **BeatAPI**.

- **Muse Video 2**: 4–30s 720p videos with **native synced audio**, from text or **1–10 reference images**, at **`$0.01/s`** (vs Meta official API `$0.08/s` — **87.5% off / 8x cheaper**).
- **Muse Image 2**: Text-to-image and multi-reference editing (1–10 images) at **`$0.008/img` flat** across all aspect ratios (20% below Meta official ~$0.01/img).
- **Billing & retry safeguards**: Failed tasks normally refund the reserved credits (subject to documented moderation-fee exceptions; reconcile via `data.usage.credits_charged` and `credits_settled`; queued tasks can be cancelled via `POST /v1/tasks/{task_id}/cancel`), and `Idempotency-Key` prevents accidental duplicate charges across retries.
- **Built-in 400 guard**: Client-side validators actively reject unsupported fields before any HTTP request is sent.

## Pricing Snapshot (BeatAPI vs Meta Official API)

| Model | Endpoint | BeatAPI Rate | Meta Official API List Rate | Savings | Failed Task Settlement |
| --- | --- | --- | --- | --- | --- |
| **`muse-video-2`** (720p + native audio) | `POST /v1/videos/tasks` | **`$0.01 / sec`** (10s = `$0.10`, 30s = `$0.30`) | `$0.08 / sec` (10s = `$0.80`, 30s = `$2.40`) | **87.5% off (8x cheaper)** | Normally refunded (subject to moderation-fee exceptions; check `usage.credits_charged` / `credits_settled`) |
| **`muse-image-2`** (1 image/task, all ratios) | `POST /v1/images/tasks` | **`$0.008 / image`** | `~$0.01 / image` | **20% off** | Normally refunded (subject to moderation-fee exceptions; check `usage.credits_charged` / `credits_settled`) |

Verify live rates anytime on [beatapi.io/pricing](https://beatapi.io/pricing?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api).

## Exact API Contracts & 400-Prevention Guardrails

### 1. Muse Video 2 (`POST https://api.beatapi.io/v1/videos/tasks`)
- **Required**: `model: "muse-video-2"`, `prompt` (1–5000 chars)
- **Optional**:
  - `reference_images`: 1–10 public `https://` URLs (each ≤40 MB; upload local files first via `POST /v1/files`)
  - `duration`: whole integer `4`–`30` seconds (default `10`)
  - `aspect_ratio`: `21:9` | `16:9` (default) | `4:3` | `1:1` | `3:4` | `9:16`
  - `resolution`: `"720p"` only (default, may be omitted)
  - `callback_url`: public `https://` webhook URL (≤2048 chars)
- **Blocked locally & by gateway (HTTP 400)**: `images`, `reference_videos`, `reference_audios`, `generate_audio`, `seed`, `task_type`. Every Muse Video 2 clip includes native synced audio automatically.

### 2. Muse Image 2 (`POST https://api.beatapi.io/v1/images/tasks`)
- **Required**: `model: "muse-image-2"`, `prompt` (1–5000 chars)
- **Optional**:
  - `images`: 1–10 public `https://` URLs (each ≤40 MB; **field name is `images`, not `reference_images`**)
  - `aspect_ratio`: `auto` (default) | `1:1` | `16:9` | `9:16` | `4:3` | `3:4`
  - `callback_url`: public `https://` webhook URL (≤2048 chars)
- **Blocked locally & by gateway (HTTP 400)**: `resolution`, `size`, `output_format`, `quality`, `seed`, `background`, `enhance_prompt`, `n`, `reference_images`. One task always generates one image at native size.

### 3. Shared Async Endpoints
- **Poll task**: `GET https://api.beatapi.io/v1/tasks/{task_id}` (default poll hint: `8s` video, `5s` image; output files retained ≥72h)
- **Cancel queued task**: `POST https://api.beatapi.io/v1/tasks/{task_id}/cancel`
- **Upload local file**: `POST https://api.beatapi.io/v1/files` (`multipart/form-data`, returns `data.url`)
- **Idempotency**: send `Idempotency-Key` header (≤255 chars) to safely retry without double billing

## Quickstart

### 1. Set your API key
Create a key in the [BeatAPI Dashboard](https://beatapi.io/dashboard?utm_source=github&utm_medium=referral&utm_campaign=muse-video-2-api):

```bash
export BEATAPI_API_KEY="sk-your-beatapi-key"
```

### 2. Python SDK & CLI (zero external dependencies)

```bash
pip install -e .

# Offline cost estimator & strict payload validator
beatapi-muse-video-2 estimate --model muse-video-2 --duration 10
beatapi-muse-video-2 validate --model muse-video-2 --json '{"model":"muse-video-2","prompt":"Sunset tram","duration":8}'

# Generate a 10s video ($0.10)
beatapi-muse-video-2 video "A red vintage tram climbs a hillside street at sunrise, bells ringing" --duration 10 --aspect-ratio 16:9

# Generate a single image ($0.008)
beatapi-muse-video-2 image 'A ceramic mug on warm oak wood, morning sunlight' --aspect-ratio 16:9

# Chain Muse Image 2 ($0.008) -> Muse Video 2 ($0.10)
beatapi-muse-video-2 chain \
  --image-prompt "Matte-black espresso machine on a walnut counter, studio rim light" \
  --video-prompt "The espresso machine from the reference image pulls a rich shot, steam rising, realistic audio" \
  --duration 10
```

Or run the standalone scripts in `python/`:
- `python3 python/video_quickstart.py`
- `python3 python/image_quickstart.py`
- `python3 python/image_to_video_chain.py`
- `python3 python/upload_and_animate.py ./product.png`

### 3. Node.js, TypeScript & cURL

```bash
# Node.js 22+ (native fetch, zero runtime dependencies)
node node/video.mjs "A coastal train gliding past cliffs at golden hour, ocean surf audio" 10 16:9
node node/image.mjs "Studio editorial portrait of a glass perfume bottle on basalt rock" 4:3
node node/chain.mjs

# TypeScript client (compiled to dist/client.js)
npm install
npm test

# cURL
bash curl/examples.sh video
bash curl/examples.sh video-ref
bash curl/examples.sh image
bash curl/examples.sh image-edit
bash curl/examples.sh upload ./sample.png
bash curl/examples.sh status task_xxx
bash curl/examples.sh cancel task_xxx
```

## AI IDE Rules & Agent Skill
- **Agent Skill (`SKILL.md`)**: Native `name: muse-video-2-api` frontmatter for automated skill discovery.
- **Claude Code**: `source configs/claude-code.sh`
- **Cursor**: `configs/cursor.txt`
- **Windsurf**: `configs/windsurf.txt`

## Running Tests Locally

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
npm test
```

## Also Available On

[![Try on RapidAPI](https://img.shields.io/badge/Try%20on-RapidAPI-0055DA?style=flat-square)](https://rapidapi.com/kh844257437/api/muse-video-2-muse-image-2-api-by-beatapi)

- **RapidAPI Hub:** [Muse Video 2 & Muse Image 2 API on RapidAPI](https://rapidapi.com/kh844257437/api/muse-video-2-muse-image-2-api-by-beatapi) — official BeatAPI access channel on RapidAPI Hub

## License
MIT — see [LICENSE](./LICENSE).
