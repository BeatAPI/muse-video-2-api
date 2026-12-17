"""CLI entrypoint for beatapi-muse-video-2."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .client import (
    IMAGE_ASPECT_RATIOS,
    IMAGE_POLL_INTERVAL_SECONDS,
    VIDEO_ASPECT_RATIOS,
    VIDEO_POLL_INTERVAL_SECONDS,
    BeatAPIError,
    BeatAPIMuseClient,
    ValidationError,
    estimate_image_cost,
    estimate_video_cost,
    validate_image_payload,
    validate_video_payload,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="beatapi-muse-video-2",
        description="CLI for Meta Muse Video 2 ($0.01/s) & Muse Image 2 ($0.008/img) via BeatAPI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_est = sub.add_parser("estimate", help="Estimate BeatAPI vs Meta official list cost (offline).")
    p_est.add_argument("--model", choices=["muse-video-2", "muse-image-2"], default="muse-video-2")
    p_est.add_argument("--duration", type=int, default=10, help="Video duration in whole seconds (4-30).")
    p_est.add_argument("--count", type=int, default=1, help="Number of Muse Image 2 tasks.")

    p_val = sub.add_parser("validate", help="Validate a JSON payload file or inline JSON against BeatAPI rules.")
    p_val.add_argument("--model", choices=["muse-video-2", "muse-image-2"], required=True)
    p_val.add_argument("--file", help="Path to a JSON payload file.")
    p_val.add_argument("--json", dest="raw_json", help="Inline JSON payload string.")

    p_vid = sub.add_parser("video", help="Create (and optionally poll) a muse-video-2 task.")
    p_vid.add_argument("prompt", help="Video prompt (1-5000 chars).")
    p_vid.add_argument("--duration", type=int, default=10, help="Whole seconds from 4 to 30 (default 10).")
    p_vid.add_argument("--aspect-ratio", choices=list(VIDEO_ASPECT_RATIOS), default="16:9")
    p_vid.add_argument("--ref", action="append", default=[], help="Reference HTTPS URL (repeat up to 10).")
    p_vid.add_argument("--upload", action="append", default=[], help="Local image path to upload via /v1/files.")
    p_vid.add_argument("--callback-url", default=None)
    p_vid.add_argument("--idempotency-key", default=None)
    p_vid.add_argument("--no-wait", action="store_true", help="Return immediately after task creation.")

    p_img = sub.add_parser("image", help="Create (and optionally poll) a muse-image-2 task.")
    p_img.add_argument("prompt", help="Image prompt (1-5000 chars).")
    p_img.add_argument("--aspect-ratio", choices=list(IMAGE_ASPECT_RATIOS), default="auto")
    p_img.add_argument("--image", action="append", default=[], help="Reference HTTPS URL (repeat up to 10).")
    p_img.add_argument("--upload", action="append", default=[], help="Local image path to upload via /v1/files.")
    p_img.add_argument("--callback-url", default=None)
    p_img.add_argument("--idempotency-key", default=None)
    p_img.add_argument("--no-wait", action="store_true", help="Return immediately after task creation.")

    p_chain = sub.add_parser("chain", help="Generate a Muse Image 2 keyframe, then animate with Muse Video 2.")
    p_chain.add_argument("--image-prompt", required=True)
    p_chain.add_argument("--video-prompt", required=True)
    p_chain.add_argument("--image-aspect-ratio", choices=list(IMAGE_ASPECT_RATIOS), default="16:9")
    p_chain.add_argument("--video-aspect-ratio", choices=list(VIDEO_ASPECT_RATIOS), default="16:9")
    p_chain.add_argument("--duration", type=int, default=10)

    p_status = sub.add_parser("status", help="Check GET /v1/tasks/{task_id}.")
    p_status.add_argument("task_id")

    p_cancel = sub.add_parser("cancel", help="Cancel a queued task via POST /v1/tasks/{task_id}/cancel.")
    p_cancel.add_argument("task_id")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "estimate":
            result = (
                estimate_video_cost(args.duration)
                if args.model == "muse-video-2"
                else estimate_image_cost(args.count)
            )
            print(json.dumps(result, indent=2))
            return 0

        if args.command == "validate":
            if bool(args.file) == bool(args.raw_json):
                raise ValidationError("Pass exactly one of --file or --json.")
            raw = Path(args.file).read_text(encoding="utf-8") if args.file else args.raw_json
            payload = json.loads(raw)
            cleaned = (
                validate_video_payload(payload)
                if args.model == "muse-video-2"
                else validate_image_payload(payload)
            )
            print(json.dumps({"valid": True, "payload": cleaned}, indent=2))
            return 0

        client = BeatAPIMuseClient()

        if args.command == "video":
            refs = list(args.ref)
            for local_path in args.upload:
                uploaded = client.upload_file(local_path)
                refs.append(uploaded["url"])
            task = client.create_video_task(
                args.prompt,
                reference_images=refs or None,
                duration=args.duration,
                aspect_ratio=args.aspect_ratio,
                callback_url=args.callback_url,
                idempotency_key=args.idempotency_key,
            )
            if not args.no_wait:
                task = client.wait_for_task(task["id"], default_poll_seconds=VIDEO_POLL_INTERVAL_SECONDS)
            print(json.dumps(task, indent=2))
            return 0

        if args.command == "image":
            imgs = list(args.image)
            for local_path in args.upload:
                uploaded = client.upload_file(local_path)
                imgs.append(uploaded["url"])
            task = client.create_image_task(
                args.prompt,
                images=imgs or None,
                aspect_ratio=args.aspect_ratio,
                callback_url=args.callback_url,
                idempotency_key=args.idempotency_key,
            )
            if not args.no_wait:
                task = client.wait_for_task(task["id"], default_poll_seconds=IMAGE_POLL_INTERVAL_SECONDS)
            print(json.dumps(task, indent=2))
            return 0

        if args.command == "chain":
            result = client.chain_image_to_video(
                args.image_prompt,
                args.video_prompt,
                image_aspect_ratio=args.image_aspect_ratio,
                video_aspect_ratio=args.video_aspect_ratio,
                duration=args.duration,
            )
            print(json.dumps(result, indent=2))
            return 0

        if args.command == "status":
            print(json.dumps(client.get_task(args.task_id), indent=2))
            return 0

        if args.command == "cancel":
            print(json.dumps(client.cancel_task(args.task_id), indent=2))
            return 0

        return 1
    except (ValidationError, BeatAPIError, ValueError, TimeoutError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
