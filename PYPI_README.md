# beatapi-muse-video-2

Python client for the [Muse Video 2 API](https://beatapi.io/muse-video-2-api) on BeatAPI. Call Muse Video 2 generation endpoints from Python using a single `BEATAPI_API_KEY`.

Review request schemas in the [Muse Video 2 API Documentation](https://beatapi.io/docs/api-reference/video-api/muse-video-2), browse sample prompts in the [Muse Video 2 Prompt Gallery](https://beatapi.io/muse-video-2-prompts), and check pay-as-you-go rates on [BeatAPI Pricing](https://beatapi.io/pricing).

## Installation

```bash
python -m pip install beatapi-muse-video-2
export BEATAPI_API_KEY="your-api-key"
```

## Python

```python
from beatapi_muse_video_2 import BeatAPIMuseClient, estimate_video_cost

print(estimate_video_cost(10))
client = BeatAPIMuseClient()
task = client.create_video_task(
    "A red vintage tram climbs a steep hillside street at sunrise.",
    duration=10, aspect_ratio="16:9",
)
print(client.wait_for_task(task["id"]))
```

## Pricing snapshot

Video costs $0.01/s and images cost $0.008 each.

## Resources

- **Model Page**: [Muse Video 2 API](https://beatapi.io/muse-video-2-api)
- **Pricing**: [BeatAPI Pricing](https://beatapi.io/pricing)
- **API Reference**: [Muse Video 2 API Documentation](https://beatapi.io/docs/api-reference/video-api/muse-video-2)
- **Prompt Examples**: [Muse Video 2 Prompt Gallery](https://beatapi.io/muse-video-2-prompts)
- **Repository**: [BeatAPI/muse-video-2-api on GitHub](https://github.com/BeatAPI/muse-video-2-api)
- **Issues**: [BeatAPI/muse-video-2-api issues](https://github.com/BeatAPI/muse-video-2-api/issues)
