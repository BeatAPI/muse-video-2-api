# beatapi-muse-video-2

Muse Video 2 is Meta's video generation model for 4–30 second 720p clips with synchronized audio and up to 10 reference images.

The Python client reads `BEATAPI_API_KEY` to submit and track generation tasks.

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

Muse Video 2 costs $0.01 per second. Muse Image 2 costs $0.008 per image.

## Resources

- **Model Page**: [Muse Video 2 API](https://beatapi.io/muse-video-2-api)
- **Pricing**: [API pricing](https://beatapi.io/pricing)
- **API Reference**: [Muse Video 2 API Documentation](https://beatapi.io/docs/api-reference/video-api/muse-video-2)
- **Prompt Examples**: [Muse Video 2 video examples and prompts](https://beatapi.io/muse-video-2-prompts)
- **Repository**: [muse-video-2-api on GitHub](https://github.com/BeatAPI/muse-video-2-api)
- **Issues**: [muse-video-2-api issues](https://github.com/BeatAPI/muse-video-2-api/issues)
