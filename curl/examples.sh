#!/usr/bin/env bash
set -euo pipefail

# BeatAPI Meta Muse Video 2 ($0.01/s) & Muse Image 2 ($0.008/img) cURL examples.
# Usage:
#   export BEATAPI_API_KEY="sk-your-beatapi-key"
#   bash curl/examples.sh video
#   bash curl/examples.sh video-ref
#   bash curl/examples.sh image
#   bash curl/examples.sh image-edit
#   bash curl/examples.sh upload ./sample.png
#   bash curl/examples.sh status task_xxx
#   bash curl/examples.sh cancel task_xxx

API="${BEATAPI_BASE_URL:-https://api.beatapi.io}"
CMD="${1:-help}"

require_key() {
  if [[ -z "${BEATAPI_API_KEY:-}" ]]; then
    echo "Error: export BEATAPI_API_KEY first (https://beatapi.io/dashboard)" >&2
    exit 1
  fi
}

case "$CMD" in
  video)
    require_key
    IDEM_KEY="muse-vid-$(date +%s)-$$"
    curl -sS --request POST \
      --url "${API}/v1/videos/tasks" \
      --header "Authorization: Bearer ${BEATAPI_API_KEY}" \
      --header "Content-Type: application/json" \
      --header "Idempotency-Key: ${IDEM_KEY}" \
      --data '{
        "model": "muse-video-2",
        "prompt": "A red vintage tram climbs a steep hillside street at sunrise, the camera follows it from the side, bells ringing and seagulls calling",
        "duration": 10,
        "aspect_ratio": "16:9"
      }'
    echo ""
    ;;

  video-ref)
    require_key
    IDEM_KEY="muse-vid-ref-$(date +%s)-$$"
    curl -sS --request POST \
      --url "${API}/v1/videos/tasks" \
      --header "Authorization: Bearer ${BEATAPI_API_KEY}" \
      --header "Content-Type: application/json" \
      --header "Idempotency-Key: ${IDEM_KEY}" \
      --data '{
        "model": "muse-video-2",
        "prompt": "The glass bottle from the reference image turns slowly on a stone pedestal, soft studio light, the camera orbits it",
        "reference_images": [
          "https://cdn.beatapi.io/samples/smart-bottle.png"
        ],
        "duration": 8,
        "aspect_ratio": "9:16"
      }'
    echo ""
    ;;

  image)
    require_key
    IDEM_KEY="muse-img-$(date +%s)-$$"
    curl -sS --request POST \
      --url "${API}/v1/images/tasks" \
      --header "Authorization: Bearer ${BEATAPI_API_KEY}" \
      --header "Content-Type: application/json" \
      --header "Idempotency-Key: ${IDEM_KEY}" \
      --data '{
        "model": "muse-image-2",
        "prompt": "A ceramic coffee mug on a wooden table with the words \"BEATAPI\" printed on it, soft morning light",
        "aspect_ratio": "16:9"
      }'
    echo ""
    ;;

  image-edit)
    require_key
    IDEM_KEY="muse-img-edit-$(date +%s)-$$"
    curl -sS --request POST \
      --url "${API}/v1/images/tasks" \
      --header "Authorization: Bearer ${BEATAPI_API_KEY}" \
      --header "Content-Type: application/json" \
      --header "Idempotency-Key: ${IDEM_KEY}" \
      --data '{
        "model": "muse-image-2",
        "prompt": "Keep the bottle exactly as it is. Replace the background with a sunlit kitchen counter.",
        "images": [
          "https://cdn.beatapi.io/samples/smart-bottle.png"
        ],
        "aspect_ratio": "4:3"
      }'
    echo ""
    ;;

  upload)
    require_key
    FILE_PATH="${2:?Pass a local image path: bash curl/examples.sh upload ./photo.png}"
    curl -sS --request POST \
      --url "${API}/v1/files" \
      --header "Authorization: Bearer ${BEATAPI_API_KEY}" \
      --form "file=@${FILE_PATH}"
    echo ""
    ;;

  status)
    require_key
    TASK_ID="${2:?Pass a task_id: bash curl/examples.sh status task_xxx}"
    curl -sS --request GET \
      --url "${API}/v1/tasks/${TASK_ID}" \
      --header "Authorization: Bearer ${BEATAPI_API_KEY}"
    echo ""
    ;;

  cancel)
    require_key
    TASK_ID="${2:?Pass a task_id: bash curl/examples.sh cancel task_xxx}"
    curl -sS --request POST \
      --url "${API}/v1/tasks/${TASK_ID}/cancel" \
      --header "Authorization: Bearer ${BEATAPI_API_KEY}" \
      --header "Content-Type: application/json" \
      --data '{}'
    echo ""
    ;;

  *)
    echo "Usage: bash curl/examples.sh {video|video-ref|image|image-edit|upload <file>|status <task_id>|cancel <task_id>}"
    ;;
esac
