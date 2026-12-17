"""Quickstart: generate a 10s 720p video with native synced audio via Meta Muse Video 2 on BeatAPI ($0.10)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beatapi_muse_video_2 import BeatAPIMuseClient, estimate_video_cost


def main() -> None:
    prompt = (
        sys.argv[1]
        if len(sys.argv) > 1
        else (
            "A red vintage tram climbs a steep hillside street at sunrise, the camera follows it "
            "from the side, bells ringing and seagulls calling"
        )
    )
    duration = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    aspect_ratio = sys.argv[3] if len(sys.argv) > 3 else "16:9"

    print("Estimated cost:", json.dumps(estimate_video_cost(duration)))
    client = BeatAPIMuseClient()
    created = client.create_video_task(prompt, duration=duration, aspect_ratio=aspect_ratio)
    print(f"Created task {created['id']} (status={created['status']})")
    finished = client.wait_for_task(created["id"])
    print("Video URL:", finished["output"]["url"])
    print("Usage:", json.dumps(finished.get("usage", {})))


if __name__ == "__main__":
    main()
