"""Upload a local image via POST /v1/files and animate it with Muse Video 2 (reference_images)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beatapi_muse_video_2 import BeatAPIMuseClient


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 python/upload_and_animate.py <local_image_path> [prompt] [duration]")

    local_path = Path(sys.argv[1])
    prompt = (
        sys.argv[2]
        if len(sys.argv) > 2
        else "The product from the reference image rotates slowly on a stone pedestal under soft studio light, gentle ambient music"
    )
    duration = int(sys.argv[3]) if len(sys.argv) > 3 else 8

    client = BeatAPIMuseClient()
    uploaded = client.upload_file(local_path)
    print(f"Uploaded {local_path.name} -> {uploaded['url']}")

    created = client.create_video_task(
        prompt,
        reference_images=[uploaded["url"]],
        duration=duration,
        aspect_ratio="16:9",
    )
    finished = client.wait_for_task(created["id"])
    print(json.dumps({"task_id": finished["id"], "video_url": finished["output"]["url"]}, indent=2))


if __name__ == "__main__":
    main()
