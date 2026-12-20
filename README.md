# Muse Video 2 & Muse Image 2 API Validator & Explorer by BeatAPI

**Official BeatAPI Live Pages:** [Muse Video 2 API](https://beatapi.io/muse-video-2-api) (`$0.01/sec`) · [Muse Image 2 API](https://beatapi.io/muse-image-2-api) (`$0.008/image`) · [Video API Docs](https://docs.beatapi.io/api-reference/video-api/muse-video-2) · [Image API Docs](https://docs.beatapi.io/api-reference/image-api/muse-image-2)

Validate request payloads, generate compliant async JSON bodies, check public model availability, and calculate task unit costs for Meta Muse Video 2 (`muse-video-2`) and Muse Image 2 (`muse-image-2`) before writing production API calls.

## What this Actor solves

Muse Video 2 and Muse Image 2 use different endpoints and different reference-image field names. Sending an unsupported field causes an immediate HTTP 400 rejection:

- `muse-video-2` uses `POST https://api.beatapi.io/v1/videos/tasks` with `reference_images` (1 to 10 public HTTPS URLs), `duration` (4 to 30 whole seconds, default 10), `aspect_ratio` (`21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16`), and `resolution` (`720p`). Every video includes native synchronized audio. Fields such as `images`, `reference_videos`, `reference_audios`, `generate_audio`, `seed`, and `task_type` are rejected with HTTP 400.
- `muse-image-2` uses `POST https://api.beatapi.io/v1/images/tasks` with `images` (1 to 10 public HTTPS URLs) and `aspect_ratio` (`auto`, `1:1`, `16:9`, `9:16`, `4:3`, `3:4`). One task produces one image at model-native resolution. Fields such as `resolution`, `size`, `output_format`, `quality`, `seed`, `background`, `enhance_prompt`, `n`, and `reference_images` are rejected with HTTP 400.

## Available modes (no API key required)

This Actor runs strictly on public schema logic and public catalog metadata. It never asks for or proxies private API keys.

1. `validate_request` — Validates your `prompt` (1 to 5000 characters), `duration`, `aspectRatio`, and up to 10 public HTTPS `referenceUrls`, then outputs the ready-to-send BeatAPI JSON payload.
2. `estimate_cost` — Calculates transparent task totals using published BeatAPI rates (`$0.01/sec` for `muse-video-2` and `$0.008/image` for `muse-image-2`), including chained Image 2 to Video 2 pipelines.
3. `check_public_catalog` — Queries `GET https://api.beatapi.io/v1/models` to confirm live Muse model IDs.

## Parameter reference summary

| Field | muse-video-2 | muse-image-2 |
| --- | --- | --- |
| Endpoint | `POST /v1/videos/tasks` | `POST /v1/images/tasks` |
| Polling | `GET /v1/tasks/{task_id}` (8s hint) | `GET /v1/tasks/{task_id}` (5s hint) |
| Reference field | `reference_images` (1-10 HTTPS) | `images` (1-10 HTTPS) |
| Duration | 4 to 30 whole seconds (default 10) | Not applicable |
| Published rate | `$0.01 / sec` | `$0.008 / image` |

## Official documentation and open-source SDKs

- Muse Video 2 API (Live Specs & Pricing): https://beatapi.io/muse-video-2-api
- Muse Image 2 API (Live Specs & Pricing): https://beatapi.io/muse-image-2-api
- Muse Video 2 API Reference: https://docs.beatapi.io/api-reference/video-api/muse-video-2
- Muse Image 2 API Reference: https://docs.beatapi.io/api-reference/image-api/muse-image-2
- Python, Node.js, TypeScript and cURL Starter: https://github.com/BeatAPI/muse-video-2-api
- MCP Server for Claude Code, Cursor and Windsurf: https://github.com/BeatAPI/muse-video-2-mcp
- ComfyUI Custom Nodes: https://github.com/BeatAPI/comfyui-muse-video-2
- n8n Community Node and Workflows: https://github.com/BeatAPI/n8n-nodes-muse-video-2
- Curated Prompt Gallery: https://github.com/BeatAPI/awesome-muse-video-2-prompts
