# Contributing to `muse-video-2-api`

Thanks for helping improve the BeatAPI starter kit and SDK for Meta Muse Video 2 and Muse Image 2.

## Development Checks

Run both test suites before opening a pull request:

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
npm test
```

## Contract Discipline
- Keep every request parameter aligned with BeatAPI's live API references:
  - [Muse Video 2 API Reference](https://beatapi.io/docs/api-reference/video-api/muse-video-2)
  - [Muse Image 2 API Reference](https://beatapi.io/docs/api-reference/image-api/muse-image-2)
- Never send unsupported fields (`images`, `reference_videos`, `reference_audios`, `generate_audio`, `seed`, `task_type` on `muse-video-2`; `resolution`, `size`, `output_format`, `quality`, `seed`, `background`, `enhance_prompt`, `n`, `reference_images` on `muse-image-2`).
- Never commit real API keys or generated output media files.
