# [INPUT]: 标准库与 BeatAPI 请求参数
# [OUTPUT]: 请求构造与响应处理
# [POS]: beatapi-muse-video-2 的 HTTP 客户端
# [PROTOCOL]: 变更时更新此头部，然后检查 AGENTS.md
"""Zero-dependency Python client for Meta Muse Video 2 & Muse Image 2 on BeatAPI."""
from __future__ import annotations

import ipaddress
import json
import mimetypes
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

BEATAPI_BASE_URL = "https://api.beatapi.io"

VIDEO_MODEL = "muse-video-2"
IMAGE_MODEL = "muse-image-2"

VIDEO_MIN_DURATION = 4
VIDEO_MAX_DURATION = 30
VIDEO_DEFAULT_DURATION = 10
VIDEO_ASPECT_RATIOS: Tuple[str, ...] = ("21:9", "16:9", "4:3", "1:1", "3:4", "9:16")
VIDEO_DEFAULT_ASPECT_RATIO = "16:9"
VIDEO_RESOLUTIONS: Tuple[str, ...] = ("720p",)
VIDEO_POLL_INTERVAL_SECONDS = 8

IMAGE_ASPECT_RATIOS: Tuple[str, ...] = ("auto", "1:1", "16:9", "9:16", "4:3", "3:4")
IMAGE_DEFAULT_ASPECT_RATIO = "auto"
IMAGE_POLL_INTERVAL_SECONDS = 5

MAX_PROMPT_LENGTH = 5000
MAX_REFERENCE_IMAGES = 10
MAX_FILE_SIZE_BYTES = 40 * 1024 * 1024
MAX_CALLBACK_URL_LENGTH = 2048
MAX_IDEMPOTENCY_KEY_LENGTH = 255

VIDEO_RATE_PER_SEC_USD = 0.01
META_OFFICIAL_VIDEO_RATE_PER_SEC_USD = 0.08
IMAGE_RATE_USD = 0.008
META_OFFICIAL_IMAGE_RATE_USD = 0.01

VIDEO_ALLOWED_FIELDS = frozenset(
    {
        "model",
        "prompt",
        "reference_images",
        "duration",
        "aspect_ratio",
        "resolution",
        "callback_url",
    }
)
VIDEO_FORBIDDEN_FIELDS = frozenset(
    {
        "images",
        "reference_videos",
        "reference_audios",
        "generate_audio",
        "seed",
        "task_type",
    }
)

IMAGE_ALLOWED_FIELDS = frozenset(
    {
        "model",
        "prompt",
        "images",
        "aspect_ratio",
        "callback_url",
    }
)
IMAGE_FORBIDDEN_FIELDS = frozenset(
    {
        "resolution",
        "size",
        "output_format",
        "quality",
        "seed",
        "background",
        "enhance_prompt",
        "n",
        "reference_images",
    }
)


class BeatAPIError(RuntimeError):
    """Raised when BeatAPI returns an HTTP error or task failure."""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        code: Optional[str] = None,
        request_id: Optional[str] = None,
        retryable: Optional[bool] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.request_id = request_id
        self.retryable = retryable


class ValidationError(ValueError):
    """Raised when a payload violates Muse Video 2 or Muse Image 2 constraints."""


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_public_https_url(url: Any, field_name: str, max_len: Optional[int] = None) -> str:
    if not isinstance(url, str):
        raise ValidationError(f'"{field_name}" must be a string.')
    cleaned = url.strip()
    if not cleaned:
        raise ValidationError(f'"{field_name}" must be a public HTTPS URL.')
    if max_len is not None and len(cleaned) > max_len:
        raise ValidationError(f'"{field_name}" must be at most {max_len} characters.')
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme != "https" or not parsed.netloc or not parsed.hostname:
        raise ValidationError(f'"{field_name}" must be a public HTTPS URL.')
    host = parsed.hostname.lower()
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        raise ValidationError(f'"{field_name}" must be a public HTTPS URL (local hosts are rejected).')
    parsed_ip = None
    try:
        parsed_ip = ipaddress.ip_address(host)
    except ValueError:
        parsed_ip = None

    if parsed_ip is not None:
        if (
            parsed_ip.is_private
            or parsed_ip.is_loopback
            or parsed_ip.is_link_local
            or parsed_ip.is_reserved
            or parsed_ip.is_multicast
            or parsed_ip.is_unspecified
        ):
            raise ValidationError(f'"{field_name}" must be a public HTTPS URL (non-public IP rejected).')
    elif "." not in host:
        raise ValidationError(f'"{field_name}" must be a public HTTPS URL.')
    return cleaned


def _validate_image_url_list(items: Any, field_name: str) -> List[str]:
    if not isinstance(items, (list, tuple)):
        raise ValidationError(f'"{field_name}" must be an array of 1 to {MAX_REFERENCE_IMAGES} public HTTPS URLs.')
    if len(items) == 0:
        raise ValidationError(f'"{field_name}" requires at least 1 item (omit the field for text-only generation).')
    if len(items) > MAX_REFERENCE_IMAGES:
        raise ValidationError(f'"{field_name}" accepts at most {MAX_REFERENCE_IMAGES} items.')
    validated: List[str] = []
    for idx, item in enumerate(items):
        validated.append(_validate_public_https_url(item, f"{field_name}[{idx}]"))
    return validated


def _validate_idempotency_key(key: Optional[str]) -> Optional[str]:
    if key is None:
        return None
    if not isinstance(key, str) or not key.strip():
        raise ValidationError('"Idempotency-Key" must be a non-empty string.')
    if len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise ValidationError(
            f'"Idempotency-Key" must be at most {MAX_IDEMPOTENCY_KEY_LENGTH} characters.'
        )
    return key


def validate_video_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize a POST /v1/videos/tasks payload for muse-video-2.

    Actively blocks forbidden fields that trigger 400 errors on BeatAPI before any network call.
    """
    if not isinstance(payload, dict):
        raise ValidationError("Payload must be a JSON object (dict).")

    for key in payload:
        if key in VIDEO_FORBIDDEN_FIELDS:
            if key == "images":
                raise ValidationError(
                    'field "images" is not supported by model muse-video-2; use "reference_images" instead.'
                )
            if key == "generate_audio":
                raise ValidationError(
                    'field "generate_audio" is not supported by model muse-video-2 '
                    "(every Muse Video 2 clip includes native synced audio with no switch)."
                )
            raise ValidationError(f'field "{key}" is not supported by model muse-video-2.')
        if key not in VIDEO_ALLOWED_FIELDS:
            raise ValidationError(f"unknown field for muse-video-2: {key}")

    model = payload.get("model")
    if model != VIDEO_MODEL:
        raise ValidationError(f'"model" must be "{VIDEO_MODEL}".')

    prompt = payload.get("prompt")
    if not isinstance(prompt, str):
        raise ValidationError('"prompt" must be a string.')
    if len(prompt) < 1 or len(prompt) > MAX_PROMPT_LENGTH:
        raise ValidationError(f'"prompt" must be 1 to {MAX_PROMPT_LENGTH} characters.')

    cleaned: Dict[str, Any] = {
        "model": VIDEO_MODEL,
        "prompt": prompt,
    }

    if "reference_images" in payload and payload["reference_images"] is not None:
        cleaned["reference_images"] = _validate_image_url_list(
            payload["reference_images"], "reference_images"
        )

    if "duration" in payload and payload["duration"] is not None:
        duration = payload["duration"]
        if not _is_strict_int(duration) or not (VIDEO_MIN_DURATION <= duration <= VIDEO_MAX_DURATION):
            raise ValidationError(
                f'"duration" must be a whole integer between {VIDEO_MIN_DURATION} and {VIDEO_MAX_DURATION}.'
            )
        cleaned["duration"] = duration

    if "aspect_ratio" in payload and payload["aspect_ratio"] is not None:
        aspect_ratio = payload["aspect_ratio"]
        if aspect_ratio not in VIDEO_ASPECT_RATIOS:
            raise ValidationError(
                f'"aspect_ratio" must be one of: {list(VIDEO_ASPECT_RATIOS)}.'
            )
        cleaned["aspect_ratio"] = aspect_ratio

    if "resolution" in payload and payload["resolution"] is not None:
        resolution = payload["resolution"]
        if resolution not in VIDEO_RESOLUTIONS:
            raise ValidationError(f'"resolution" must be one of: {list(VIDEO_RESOLUTIONS)}.')
        cleaned["resolution"] = resolution

    if "callback_url" in payload and payload["callback_url"] is not None:
        cleaned["callback_url"] = _validate_public_https_url(
            payload["callback_url"], "callback_url", max_len=MAX_CALLBACK_URL_LENGTH
        )

    return cleaned


def validate_image_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize a POST /v1/images/tasks payload for muse-image-2.

    Actively blocks forbidden fields (including reference_images, resolution, size, n, etc.).
    """
    if not isinstance(payload, dict):
        raise ValidationError("Payload must be a JSON object (dict).")

    for key in payload:
        if key in IMAGE_FORBIDDEN_FIELDS:
            if key == "reference_images":
                raise ValidationError(
                    'field "reference_images" is not supported by model muse-image-2; use "images" instead.'
                )
            if key == "n":
                raise ValidationError(
                    'field "n" is not supported by model muse-image-2 (one task always generates one image).'
                )
            raise ValidationError(f'field "{key}" is not supported by model muse-image-2.')
        if key not in IMAGE_ALLOWED_FIELDS:
            raise ValidationError(f"unknown field for muse-image-2: {key}")

    model = payload.get("model")
    if model != IMAGE_MODEL:
        raise ValidationError(f'"model" must be "{IMAGE_MODEL}".')

    prompt = payload.get("prompt")
    if not isinstance(prompt, str):
        raise ValidationError('"prompt" must be a string.')
    if len(prompt) < 1 or len(prompt) > MAX_PROMPT_LENGTH:
        raise ValidationError(f'"prompt" must be 1 to {MAX_PROMPT_LENGTH} characters.')

    cleaned: Dict[str, Any] = {
        "model": IMAGE_MODEL,
        "prompt": prompt,
    }

    if "images" in payload and payload["images"] is not None:
        cleaned["images"] = _validate_image_url_list(payload["images"], "images")

    if "aspect_ratio" in payload and payload["aspect_ratio"] is not None:
        aspect_ratio = payload["aspect_ratio"]
        if aspect_ratio not in IMAGE_ASPECT_RATIOS:
            raise ValidationError(
                f'"aspect_ratio" must be one of: {list(IMAGE_ASPECT_RATIOS)}.'
            )
        cleaned["aspect_ratio"] = aspect_ratio

    if "callback_url" in payload and payload["callback_url"] is not None:
        cleaned["callback_url"] = _validate_public_https_url(
            payload["callback_url"], "callback_url", max_len=MAX_CALLBACK_URL_LENGTH
        )

    return cleaned


def estimate_video_cost(duration: int = VIDEO_DEFAULT_DURATION) -> Dict[str, Any]:
    """Estimate BeatAPI vs Meta official API list cost for Muse Video 2 ($0.01/s vs $0.08/s)."""
    if not _is_strict_int(duration) or not (VIDEO_MIN_DURATION <= duration <= VIDEO_MAX_DURATION):
        raise ValidationError(
            f'"duration" must be a whole integer between {VIDEO_MIN_DURATION} and {VIDEO_MAX_DURATION}.'
        )
    beatapi_cost = round(duration * VIDEO_RATE_PER_SEC_USD, 6)
    meta_cost = round(duration * META_OFFICIAL_VIDEO_RATE_PER_SEC_USD, 6)
    savings = round(meta_cost - beatapi_cost, 6)
    return {
        "model": VIDEO_MODEL,
        "duration_seconds": duration,
        "resolution": "720p",
        "native_synced_audio": True,
        "beatapi_rate_per_second_usd": VIDEO_RATE_PER_SEC_USD,
        "beatapi_cost_usd": beatapi_cost,
        "meta_official_rate_per_second_usd": META_OFFICIAL_VIDEO_RATE_PER_SEC_USD,
        "meta_official_cost_usd": meta_cost,
        "savings_usd": savings,
        "savings_percent": 87.5,
        "cheaper_factor": 8.0,
        "failed_task_refund_policy": (
            "Failed tasks normally refund reserved credits (subject to documented moderation-fee exceptions; "
            "reconcile via data.usage.credits_charged and credits_settled)."
        ),
    }


def estimate_image_cost(count: int = 1) -> Dict[str, Any]:
    """Estimate BeatAPI vs Meta official API list cost for Muse Image 2 ($0.008/img flat)."""
    if not _is_strict_int(count) or count < 1:
        raise ValidationError('"count" must be a positive integer.')
    beatapi_cost = round(count * IMAGE_RATE_USD, 6)
    meta_cost = round(count * META_OFFICIAL_IMAGE_RATE_USD, 6)
    savings = round(meta_cost - beatapi_cost, 6)
    return {
        "model": IMAGE_MODEL,
        "image_count": count,
        "beatapi_rate_per_image_usd": IMAGE_RATE_USD,
        "beatapi_cost_usd": beatapi_cost,
        "meta_official_rate_per_image_usd": META_OFFICIAL_IMAGE_RATE_USD,
        "meta_official_cost_usd": meta_cost,
        "savings_usd": savings,
        "savings_percent": 20.0,
        "failed_task_refund_policy": (
            "Failed tasks normally refund reserved credits (subject to documented moderation-fee exceptions; "
            "reconcile via data.usage.credits_charged and credits_settled)."
        ),
    }


def _encode_multipart(field_name: str, filename: str, content: bytes, content_type: str) -> Tuple[bytes, str]:
    boundary = f"----BeatAPIMuseBoundary{uuid.uuid4().hex}"
    safe_name = filename.replace('"', "")
    parts = [
        f"--{boundary}\r\n".encode("utf-8"),
        (
            f'Content-Disposition: form-data; name="{field_name}"; filename="{safe_name}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("utf-8"),
        content,
        f"\r\n--{boundary}--\r\n".encode("utf-8"),
    ]
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class BeatAPIMuseClient:
    """Zero-dependency HTTP client for Meta Muse Video 2 & Muse Image 2 on BeatAPI."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: int = 60,
        max_retries: int = 3,
        sleep_fn: Callable[[float], None] = time.sleep,
        opener: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else os.environ.get("BEATAPI_API_KEY", "")).strip()
        self.base_url = (base_url or os.environ.get("BEATAPI_BASE_URL") or BEATAPI_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._sleep = sleep_fn
        self._opener = opener or urllib.request.urlopen

    def _require_api_key(self) -> str:
        if not self.api_key:
            raise BeatAPIError(
                "Missing BEATAPI_API_KEY. Set the BEATAPI_API_KEY environment variable or pass api_key=...",
                status_code=401,
                code="missing_api_key",
            )
        return self.api_key

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        body: Optional[bytes] = None,
        content_type: Optional[str] = "application/json",
        extra_headers: Optional[Dict[str, str]] = None,
        retry_statuses: Tuple[int, ...] = (429, 503),
    ) -> Dict[str, Any]:
        key = self._require_api_key()
        url = f"{self.base_url}{path}"
        headers: Dict[str, str] = {
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": "beatapi-muse-video-2/0.1.1",
        }
        if content_type:
            headers["Content-Type"] = content_type
        if extra_headers:
            headers.update(extra_headers)

        last_err: Optional[Exception] = None
        for attempt in range(self.max_retries):
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            try:
                with self._opener(req, timeout=self.timeout) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                    if not raw.strip():
                        return {}
                    return json.loads(raw)
            except urllib.error.HTTPError as exc:
                status = exc.code
                retry_after_hdr = exc.headers.get("Retry-After") if exc.headers else None
                raw = exc.read().decode("utf-8", errors="replace")
                if status in retry_statuses and attempt < self.max_retries - 1:
                    delay = float(retry_after_hdr) if (retry_after_hdr and retry_after_hdr.isdigit()) else float(2 ** (attempt + 1))
                    self._sleep(delay)
                    continue
                try:
                    payload = json.loads(raw) if raw.strip() else {}
                except ValueError:
                    raise BeatAPIError(f"HTTP {status}: {raw[:300]}", status_code=status) from exc
                err = payload.get("error") if isinstance(payload, dict) else None
                if isinstance(err, dict):
                    raise BeatAPIError(
                        f"{status} {err.get('code', 'api_error')}: {err.get('message', raw[:300])}",
                        status_code=status,
                        code=err.get("code"),
                        request_id=err.get("request_id"),
                        retryable=err.get("retryable"),
                    ) from exc
                raise BeatAPIError(f"HTTP {status}: {raw[:300]}", status_code=status) from exc
            except urllib.error.URLError as exc:
                last_err = exc
                if attempt < self.max_retries - 1:
                    self._sleep(float(2 ** (attempt + 1)))
                    continue
                raise BeatAPIError(f"Network error calling {url}: {exc}") from exc

        raise BeatAPIError(f"Request failed after {self.max_retries} attempts: {last_err}")

    def create_video_task(
        self,
        prompt: str,
        *,
        reference_images: Optional[Sequence[str]] = None,
        duration: int = VIDEO_DEFAULT_DURATION,
        aspect_ratio: str = VIDEO_DEFAULT_ASPECT_RATIO,
        resolution: Optional[str] = "720p",
        callback_url: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Submit a POST /v1/videos/tasks request for muse-video-2."""
        payload: Dict[str, Any] = {
            "model": VIDEO_MODEL,
            "prompt": prompt,
            "duration": duration,
            "aspect_ratio": aspect_ratio,
        }
        if resolution is not None:
            payload["resolution"] = resolution
        if reference_images is not None:
            payload["reference_images"] = list(reference_images)
        if callback_url is not None:
            payload["callback_url"] = callback_url
        if extra:
            payload.update(extra)

        validated = validate_video_payload(payload)
        idem_key = _validate_idempotency_key(idempotency_key or str(uuid.uuid4()))
        raw_body = json.dumps(validated, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        resp = self._request_json(
            "POST",
            "/v1/videos/tasks",
            body=raw_body,
            extra_headers={"Idempotency-Key": idem_key} if idem_key else None,
        )
        return resp["data"]

    def create_image_task(
        self,
        prompt: str,
        *,
        images: Optional[Sequence[str]] = None,
        aspect_ratio: str = IMAGE_DEFAULT_ASPECT_RATIO,
        callback_url: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Submit a POST /v1/images/tasks request for muse-image-2."""
        payload: Dict[str, Any] = {
            "model": IMAGE_MODEL,
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
        }
        if images is not None:
            payload["images"] = list(images)
        if callback_url is not None:
            payload["callback_url"] = callback_url
        if extra:
            payload.update(extra)

        validated = validate_image_payload(payload)
        idem_key = _validate_idempotency_key(idempotency_key or str(uuid.uuid4()))
        raw_body = json.dumps(validated, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        resp = self._request_json(
            "POST",
            "/v1/images/tasks",
            body=raw_body,
            extra_headers={"Idempotency-Key": idem_key} if idem_key else None,
        )
        return resp["data"]

    def get_task(self, task_id: str) -> Dict[str, Any]:
        """Fetch current task status from GET /v1/tasks/{task_id}."""
        clean_id = (task_id or "").strip()
        if not clean_id:
            raise ValidationError('"task_id" is required.')
        resp = self._request_json(
            "GET",
            f"/v1/tasks/{urllib.parse.quote(clean_id, safe='')}",
            content_type=None,
            retry_statuses=(429, 500, 502, 503, 504),
        )
        return resp["data"]

    def cancel_task(self, task_id: str) -> Dict[str, Any]:
        """Cancel a queued task via POST /v1/tasks/{task_id}/cancel."""
        clean_id = (task_id or "").strip()
        if not clean_id:
            raise ValidationError('"task_id" is required.')
        resp = self._request_json(
            "POST",
            f"/v1/tasks/{urllib.parse.quote(clean_id, safe='')}/cancel",
            body=b"{}",
        )
        return resp.get("data", resp)

    def wait_for_task(
        self,
        task_id: str,
        *,
        default_poll_seconds: int = VIDEO_POLL_INTERVAL_SECONDS,
        timeout_seconds: int = 1800,
    ) -> Dict[str, Any]:
        """Poll GET /v1/tasks/{task_id} until status reaches succeeded or failed."""
        deadline = time.monotonic() + timeout_seconds
        while True:
            task = self.get_task(task_id)
            status = task.get("status")
            if status == "succeeded":
                return task
            if status == "failed":
                raise BeatAPIError(
                    f"Task {task_id} failed ({task.get('error_code')}): {task.get('error_message')}",
                    code=task.get("error_code"),
                    request_id=task.get("request_id"),
                    retryable=task.get("retryable"),
                )
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Task {task_id} is still {status} after {timeout_seconds}s.")
            poll_hint = task.get("poll_after_seconds")
            wait_sec = int(poll_hint) if _is_strict_int(poll_hint) and poll_hint > 0 else default_poll_seconds
            self._sleep(wait_sec)

    def upload_file(self, file_path: str | Path, *, content_type: Optional[str] = None) -> Dict[str, Any]:
        """Upload a local image file (<= 40 MB) to POST /v1/files and return data (including data.url)."""
        path = Path(file_path)
        if not path.is_file():
            raise ValidationError(f"Local file not found: {path}")
        raw = path.read_bytes()
        if len(raw) == 0:
            raise ValidationError(f"File is empty: {path}")
        if len(raw) > MAX_FILE_SIZE_BYTES:
            size_mb = len(raw) / (1024 * 1024)
            raise ValidationError(
                f"{path.name} is {size_mb:.1f} MB; BeatAPI Muse models accept files up to 40 MB."
            )
        guessed = content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        body, header_ct = _encode_multipart("file", path.name, raw, guessed)
        resp = self._request_json("POST", "/v1/files", body=body, content_type=header_ct)
        return resp["data"]

    def chain_image_to_video(
        self,
        image_prompt: str,
        video_prompt: str,
        *,
        image_aspect_ratio: str = IMAGE_DEFAULT_ASPECT_RATIO,
        video_aspect_ratio: str = VIDEO_DEFAULT_ASPECT_RATIO,
        duration: int = VIDEO_DEFAULT_DURATION,
        seed_images: Optional[Sequence[str]] = None,
        extra_reference_images: Optional[Sequence[str]] = None,
        timeout_seconds: int = 1800,
    ) -> Dict[str, Any]:
        """Generate a keyframe with Muse Image 2 ($0.008) and animate it with Muse Video 2 ($0.01/s)."""
        img_created = self.create_image_task(
            image_prompt,
            images=seed_images,
            aspect_ratio=image_aspect_ratio,
        )
        img_task = self.wait_for_task(
            img_created["id"],
            default_poll_seconds=IMAGE_POLL_INTERVAL_SECONDS,
            timeout_seconds=timeout_seconds,
        )
        image_url = _extract_primary_url(img_task)
        refs = [image_url]
        if extra_reference_images:
            refs.extend(extra_reference_images)

        vid_created = self.create_video_task(
            video_prompt,
            reference_images=refs,
            duration=duration,
            aspect_ratio=video_aspect_ratio,
        )
        vid_task = self.wait_for_task(
            vid_created["id"],
            default_poll_seconds=VIDEO_POLL_INTERVAL_SECONDS,
            timeout_seconds=timeout_seconds,
        )
        video_url = _extract_primary_url(vid_task)
        return {
            "image_task": img_task,
            "image_url": image_url,
            "video_task": vid_task,
            "video_url": video_url,
            "estimated_total_cost_usd": round(IMAGE_RATE_USD + duration * VIDEO_RATE_PER_SEC_USD, 6),
        }


def _extract_primary_url(task: Dict[str, Any]) -> str:
    output = task.get("output") or {}
    if isinstance(output, dict):
        if output.get("url"):
            return str(output["url"])
        media = output.get("media")
        if isinstance(media, list) and media and isinstance(media[0], dict) and media[0].get("url"):
            return str(media[0]["url"])
    raise BeatAPIError(f"Task {task.get('id')} succeeded without an output URL.")


def create_video_task(
    prompt: str,
    *,
    reference_images: Optional[Sequence[str]] = None,
    duration: int = VIDEO_DEFAULT_DURATION,
    aspect_ratio: str = VIDEO_DEFAULT_ASPECT_RATIO,
    resolution: Optional[str] = "720p",
    callback_url: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    client = BeatAPIMuseClient(api_key=api_key, base_url=base_url)
    return client.create_video_task(
        prompt,
        reference_images=reference_images,
        duration=duration,
        aspect_ratio=aspect_ratio,
        resolution=resolution,
        callback_url=callback_url,
        idempotency_key=idempotency_key,
    )


def create_image_task(
    prompt: str,
    *,
    images: Optional[Sequence[str]] = None,
    aspect_ratio: str = IMAGE_DEFAULT_ASPECT_RATIO,
    callback_url: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    client = BeatAPIMuseClient(api_key=api_key, base_url=base_url)
    return client.create_image_task(
        prompt,
        images=images,
        aspect_ratio=aspect_ratio,
        callback_url=callback_url,
        idempotency_key=idempotency_key,
    )


def get_task(task_id: str, *, api_key: Optional[str] = None, base_url: Optional[str] = None) -> Dict[str, Any]:
    return BeatAPIMuseClient(api_key=api_key, base_url=base_url).get_task(task_id)


def cancel_task(task_id: str, *, api_key: Optional[str] = None, base_url: Optional[str] = None) -> Dict[str, Any]:
    return BeatAPIMuseClient(api_key=api_key, base_url=base_url).cancel_task(task_id)


def wait_for_task(
    task_id: str,
    *,
    default_poll_seconds: int = VIDEO_POLL_INTERVAL_SECONDS,
    timeout_seconds: int = 1800,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    return BeatAPIMuseClient(api_key=api_key, base_url=base_url).wait_for_task(
        task_id,
        default_poll_seconds=default_poll_seconds,
        timeout_seconds=timeout_seconds,
    )


def upload_file(
    file_path: str | Path,
    *,
    content_type: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    return BeatAPIMuseClient(api_key=api_key, base_url=base_url).upload_file(
        file_path, content_type=content_type
    )


def chain_image_to_video(
    image_prompt: str,
    video_prompt: str,
    *,
    image_aspect_ratio: str = IMAGE_DEFAULT_ASPECT_RATIO,
    video_aspect_ratio: str = VIDEO_DEFAULT_ASPECT_RATIO,
    duration: int = VIDEO_DEFAULT_DURATION,
    seed_images: Optional[Sequence[str]] = None,
    extra_reference_images: Optional[Sequence[str]] = None,
    timeout_seconds: int = 1800,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    return BeatAPIMuseClient(api_key=api_key, base_url=base_url).chain_image_to_video(
        image_prompt,
        video_prompt,
        image_aspect_ratio=image_aspect_ratio,
        video_aspect_ratio=video_aspect_ratio,
        duration=duration,
        seed_images=seed_images,
        extra_reference_images=extra_reference_images,
        timeout_seconds=timeout_seconds,
    )
