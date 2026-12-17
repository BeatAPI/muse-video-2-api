"""Chain workflow: generate a keyframe with Muse Image 2 ($0.008) then animate it with Muse Video 2 ($0.01/s)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beatapi_muse_video_2 import BeatAPIMuseClient


def main() -> None:
    image_prompt = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "Minimalist matte-black espresso machine on a warm walnut counter, crisp studio rim light, 35mm photography"
    )
    video_prompt = (
        sys.argv[2]
        if len(sys.argv) > 2
        else (
            "The matte-black espresso machine from the reference image pulls a rich crema shot into a glass cup, "
            "slow push-in camera move, steam rising, realistic espresso extraction audio"
        )
    )
    duration = int(sys.argv[3]) if len(sys.argv) > 3 else 10

    client = BeatAPIMuseClient()
    result = client.chain_image_to_video(
        image_prompt,
        video_prompt,
        image_aspect_ratio="16:9",
        video_aspect_ratio="16:9",
        duration=duration,
    )
    print(
        json.dumps(
            {
                "image_url": result["image_url"],
                "video_url": result["video_url"],
                "estimated_total_cost_usd": result["estimated_total_cost_usd"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
