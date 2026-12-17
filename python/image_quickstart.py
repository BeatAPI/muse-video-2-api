"""Quickstart: generate a single image via Meta Muse Image 2 on BeatAPI ($0.008 flat)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beatapi_muse_video_2 import (
    IMAGE_POLL_INTERVAL_SECONDS,
    BeatAPIMuseClient,
    estimate_image_cost,
)


def main() -> None:
    prompt = (
        sys.argv[1]
        if len(sys.argv) > 1
        else 'A ceramic coffee mug on a wooden table with the words "BEATAPI" printed on it, soft morning light'
    )
    aspect_ratio = sys.argv[2] if len(sys.argv) > 2 else "16:9"

    print("Estimated cost:", json.dumps(estimate_image_cost(1)))
    client = BeatAPIMuseClient()
    created = client.create_image_task(prompt, aspect_ratio=aspect_ratio)
    print(f"Created task {created['id']} (status={created['status']})")
    finished = client.wait_for_task(created["id"], default_poll_seconds=IMAGE_POLL_INTERVAL_SECONDS)
    print("Image URL:", finished["output"]["url"])
    print("Usage:", json.dumps(finished.get("usage", {})))


if __name__ == "__main__":
    main()
