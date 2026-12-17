"""Comprehensive unit tests for beatapi-muse-video-2 (offline, mocked HTTP)."""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beatapi_muse_video_2 import (
    IMAGE_FORBIDDEN_FIELDS,
    VIDEO_FORBIDDEN_FIELDS,
    BeatAPIError,
    BeatAPIMuseClient,
    ValidationError,
    estimate_image_cost,
    estimate_video_cost,
    validate_image_payload,
    validate_video_payload,
)
from beatapi_muse_video_2.cli import main as cli_main


class FakeResponse:
    def __init__(self, body: dict, status: int = 200) -> None:
        self._raw = json.dumps(body).encode("utf-8")
        self.status = status

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


class TestValidation(unittest.TestCase):
    def test_video_valid_minimal_and_full(self) -> None:
        minimal = validate_video_payload({"model": "muse-video-2", "prompt": "A tram at sunrise"})
        self.assertEqual(minimal, {"model": "muse-video-2", "prompt": "A tram at sunrise"})

        full = validate_video_payload(
            {
                "model": "muse-video-2",
                "prompt": "Orbit the bottle",
                "reference_images": ["https://cdn.beatapi.io/samples/smart-bottle.png"],
                "duration": 30,
                "aspect_ratio": "21:9",
                "resolution": "720p",
                "callback_url": "https://example.com/webhooks/beatapi",
            }
        )
        self.assertEqual(full["duration"], 30)
        self.assertEqual(full["aspect_ratio"], "21:9")
        self.assertEqual(full["resolution"], "720p")

    def test_video_blocks_all_forbidden_fields(self) -> None:
        for field in VIDEO_FORBIDDEN_FIELDS:
            with self.subTest(field=field):
                with self.assertRaises(ValidationError) as ctx:
                    validate_video_payload(
                        {"model": "muse-video-2", "prompt": "Test", field: "bad"}
                    )
                self.assertIn(field, str(ctx.exception))

    def test_video_boundaries(self) -> None:
        for bad_dur in (3, 31, 10.5, True, "10"):
            with self.assertRaises(ValidationError):
                validate_video_payload({"model": "muse-video-2", "prompt": "Test", "duration": bad_dur})
        with self.assertRaises(ValidationError):
            validate_video_payload({"model": "muse-video-2", "prompt": "Test", "resolution": "1080p"})
        with self.assertRaises(ValidationError):
            validate_video_payload({"model": "muse-video-2", "prompt": "Test", "aspect_ratio": "auto"})
        with self.assertRaises(ValidationError):
            validate_video_payload({"model": "muse-video-2", "prompt": "Test", "reference_images": []})
        with self.assertRaises(ValidationError):
            validate_video_payload(
                {
                    "model": "muse-video-2",
                    "prompt": "Test",
                    "reference_images": [f"https://cdn.example.com/{i}.png" for i in range(11)],
                }
            )
        with self.assertRaises(ValidationError):
            validate_video_payload(
                {
                    "model": "muse-video-2",
                    "prompt": "Test",
                    "reference_images": ["http://cdn.example.com/a.png"],
                }
            )
        with self.assertRaises(ValidationError):
            validate_video_payload(
                {
                    "model": "muse-video-2",
                    "prompt": "Test",
                    "callback_url": "https://127.0.0.1/hook",
                }
            )
        with self.assertRaises(ValidationError):
            validate_video_payload({"model": "muse-video-2", "prompt": "x" * 5001})

    def test_image_valid_and_blocks_all_forbidden_fields(self) -> None:
        cleaned = validate_image_payload(
            {
                "model": "muse-image-2",
                "prompt": "Replace background with sunny kitchen",
                "images": ["https://cdn.beatapi.io/samples/smart-bottle.png"],
                "aspect_ratio": "auto",
            }
        )
        self.assertEqual(cleaned["images"], ["https://cdn.beatapi.io/samples/smart-bottle.png"])

        for field in IMAGE_FORBIDDEN_FIELDS:
            with self.subTest(field=field):
                with self.assertRaises(ValidationError) as ctx:
                    validate_image_payload(
                        {"model": "muse-image-2", "prompt": "Test", field: "bad"}
                    )
                self.assertIn(field, str(ctx.exception))

    def test_image_boundaries(self) -> None:
        with self.assertRaises(ValidationError):
            validate_image_payload({"model": "muse-image-2", "prompt": "Test", "aspect_ratio": "21:9"})
        with self.assertRaises(ValidationError):
            validate_image_payload({"model": "muse-image-2", "prompt": "Test", "images": []})
        with self.assertRaises(ValidationError):
            validate_image_payload(
                {
                    "model": "muse-image-2",
                    "prompt": "Test",
                    "images": [f"https://cdn.example.com/{i}.png" for i in range(11)],
                }
            )


class TestCostEstimate(unittest.TestCase):
    def test_video_cost_math(self) -> None:
        est = estimate_video_cost(10)
        self.assertEqual(est["beatapi_cost_usd"], 0.1)
        self.assertEqual(est["meta_official_cost_usd"], 0.8)
        self.assertEqual(est["savings_usd"], 0.7)
        self.assertEqual(est["savings_percent"], 87.5)
        self.assertEqual(est["cheaper_factor"], 8.0)

    def test_image_cost_math(self) -> None:
        est = estimate_image_cost(5)
        self.assertEqual(est["beatapi_cost_usd"], 0.04)
        self.assertEqual(est["meta_official_cost_usd"], 0.05)
        self.assertEqual(est["savings_percent"], 20.0)


class TestClientLifecycle(unittest.TestCase):
    def test_chain_image_to_video_and_cancel_and_upload(self) -> None:
        calls = []

        def fake_opener(req, timeout=60):
            body_bytes = req.data or b""
            calls.append((req.get_method(), req.full_url, dict(req.header_items()), body_bytes))
            if req.full_url.endswith("/v1/files"):
                return FakeResponse({"data": {"id": "file_123", "url": "https://media.beatapi.io/uploads/1.png"}})
            if req.full_url.endswith("/v1/images/tasks"):
                sent = json.loads(body_bytes.decode("utf-8"))
                self.assertEqual(sent["model"], "muse-image-2")
                self.assertNotIn("reference_images", sent)
                return FakeResponse({"data": {"id": "task_img_1", "status": "queued", "poll_after_seconds": 5}}, 201)
            if req.full_url.endswith("/v1/tasks/task_img_1"):
                return FakeResponse(
                    {
                        "data": {
                            "id": "task_img_1",
                            "status": "succeeded",
                            "output": {"url": "https://media.beatapi.io/outputs/img_1.webp"},
                        }
                    }
                )
            if req.full_url.endswith("/v1/videos/tasks"):
                sent = json.loads(body_bytes.decode("utf-8"))
                self.assertEqual(sent["model"], "muse-video-2")
                self.assertEqual(sent["reference_images"], ["https://media.beatapi.io/outputs/img_1.webp"])
                self.assertNotIn("images", sent)
                self.assertNotIn("generate_audio", sent)
                return FakeResponse({"data": {"id": "task_vid_1", "status": "queued", "poll_after_seconds": 8}}, 201)
            if req.full_url.endswith("/v1/tasks/task_vid_1"):
                return FakeResponse(
                    {
                        "data": {
                            "id": "task_vid_1",
                            "status": "succeeded",
                            "output": {"url": "https://media.beatapi.io/outputs/vid_1.mp4"},
                        }
                    }
                )
            if req.full_url.endswith("/v1/tasks/task_queued/cancel"):
                return FakeResponse({"data": {"id": "task_queued", "status": "failed", "error_code": "task_cancelled"}})
            raise AssertionError(f"Unexpected URL: {req.full_url}")

        sleeps = []
        client = BeatAPIMuseClient(api_key="sk-test", opener=fake_opener, sleep_fn=sleeps.append)

        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "test.png"
            sample.write_bytes(b"\x89PNG\r\n\x1a\n1234")
            up = client.upload_file(sample)
            self.assertEqual(up["url"], "https://media.beatapi.io/uploads/1.png")

        chained = client.chain_image_to_video("A bottle", "Orbit the bottle", duration=8)
        self.assertEqual(chained["image_url"], "https://media.beatapi.io/outputs/img_1.webp")
        self.assertEqual(chained["video_url"], "https://media.beatapi.io/outputs/vid_1.mp4")
        self.assertEqual(chained["estimated_total_cost_usd"], 0.088)

        cancelled = client.cancel_task("task_queued")
        self.assertEqual(cancelled["error_code"], "task_cancelled")

    def test_retry_on_429_then_succeed(self) -> None:
        attempts = {"n": 0}
        sleeps = []

        def fake_opener(req, timeout=60):
            attempts["n"] += 1
            if attempts["n"] == 1:
                raise urllib.error.HTTPError(
                    req.full_url,
                    429,
                    "Too Many Requests",
                    {"Retry-After": "1"},
                    io.BytesIO(b'{"error":{"code":"rate_limit_exceeded","message":"slow down"}}'),
                )
            return FakeResponse({"data": {"id": "task_ok", "status": "queued"}}, 201)

        client = BeatAPIMuseClient(api_key="sk-test", opener=fake_opener, sleep_fn=sleeps.append)
        task = client.create_video_task("A sunset train")
        self.assertEqual(task["id"], "task_ok")
        self.assertEqual(attempts["n"], 2)
        self.assertEqual(sleeps, [1.0])

    def test_failed_task_raises_beatapi_error(self) -> None:
        def fake_opener(req, timeout=60):
            return FakeResponse(
                {
                    "data": {
                        "id": "task_fail",
                        "status": "failed",
                        "error_code": "processing_failed",
                        "error_message": "Refunded in full.",
                        "retryable": True,
                    }
                }
            )

        client = BeatAPIMuseClient(api_key="sk-test", opener=fake_opener, sleep_fn=lambda _: None)
        with self.assertRaises(BeatAPIError) as ctx:
            client.wait_for_task("task_fail")
        self.assertEqual(ctx.exception.code, "processing_failed")
        self.assertTrue(ctx.exception.retryable)


class TestCLI(unittest.TestCase):
    def test_cli_estimate_and_validate(self) -> None:
        self.assertEqual(cli_main(["estimate", "--model", "muse-video-2", "--duration", "10"]), 0)
        self.assertEqual(cli_main(["estimate", "--model", "muse-image-2", "--count", "3"]), 0)
        self.assertEqual(
            cli_main(
                [
                    "validate",
                    "--model",
                    "muse-video-2",
                    "--json",
                    '{"model":"muse-video-2","prompt":"Ocean waves","duration":8,"aspect_ratio":"16:9"}',
                ]
            ),
            0,
        )
        self.assertEqual(
            cli_main(
                [
                    "validate",
                    "--model",
                    "muse-image-2",
                    "--json",
                    '{"model":"muse-image-2","prompt":"Ocean waves","reference_images":["https://cdn.example.com/a.png"]}',
                ]
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main()
