import { Actor, log } from 'apify';

const VIDEO_RATIOS = ['21:9', '16:9', '4:3', '1:1', '3:4', '9:16'];
const IMAGE_RATIOS = ['auto', '1:1', '16:9', '9:16', '4:3', '3:4'];
const VIDEO_FORBIDDEN = ['images', 'reference_videos', 'reference_audios', 'generate_audio', 'seed', 'task_type'];
const IMAGE_FORBIDDEN = ['resolution', 'size', 'output_format', 'quality', 'seed', 'background', 'enhance_prompt', 'n', 'reference_images'];

function isPublicHttpsUrl(raw) {
  try {
    const u = new URL(String(raw || '').trim());
    if (u.protocol !== 'https:' || u.username || u.password) return false;
    const h = u.hostname.toLowerCase();
    if (!h.includes('.') || h === 'localhost' || h.endsWith('.local') || h.startsWith('127.') || h.startsWith('10.') || h.startsWith('192.168.')) return false;
    return true;
  } catch {
    return false;
  }
}

await Actor.init();
const input = (await Actor.getInput()) || { mode: 'validate_request' };
const mode = input.mode || 'validate_request';
const model = input.model || 'muse-video-2';

if (mode === 'check_public_catalog') {
  const res = await fetch('https://api.beatapi.io/v1/models', { redirect: 'error' });
  const data = await res.json();
  const ids = (data.data || []).map((m) => m.id).filter((id) => String(id).includes('muse'));
  await Actor.pushData({
    mode,
    status: res.status,
    muse_models_detected: ids,
    docs: {
      video: 'https://docs.beatapi.io/api-reference/video-api/muse-video-2',
      image: 'https://docs.beatapi.io/api-reference/image-api/muse-image-2',
    },
  });
} else if (mode === 'estimate_cost') {
  const clips = Number.isInteger(input.videoClips) ? input.videoClips : 10;
  const duration = Number.isInteger(input.duration) ? input.duration : 10;
  const images = Number.isInteger(input.imageCount) ? input.imageCount : 10;
  if (clips > 0 && (duration < 4 || duration > 30)) throw new Error('duration must be 4..30 whole seconds.');
  const videoSeconds = clips * duration;
  const videoUsd = Math.round(videoSeconds * 0.01 * 1e6) / 1e6;
  const imageUsd = Math.round(images * 0.008 * 1e6) / 1e6;
  await Actor.pushData({
    mode,
    muse_video_2: { clips, duration_seconds: duration, total_seconds: videoSeconds, rate_per_sec_usd: 0.01, total_usd: videoUsd },
    muse_image_2: { images, rate_per_image_usd: 0.008, total_usd: imageUsd },
    combined_total_usd: Math.round((videoUsd + imageUsd) * 1e6) / 1e6,
    docs: 'https://docs.beatapi.io/api-reference/video-api/muse-video-2',
  });
} else {
  const prompt = (input.prompt || 'A red vintage tram climbs a steep hillside street at sunrise, bells ringing').trim();
  if (prompt.length < 1 || prompt.length > 5000) throw new Error('prompt length must be 1..5000 chars.');
  const refs = Array.isArray(input.referenceUrls) ? input.referenceUrls.filter(Boolean) : [];
  if (refs.length > 10) throw new Error('At most 10 reference image URLs are allowed.');
  for (const r of refs) {
    if (!isPublicHttpsUrl(r)) throw new Error(`Invalid public HTTPS URL: ${r}`);
  }
  let endpoint;
  let body;
  if (model === 'muse-video-2') {
    const duration = input.duration ?? 10;
    if (!Number.isInteger(duration) || duration < 4 || duration > 30) throw new Error('duration must be integer 4..30.');
    const ar = input.aspectRatio || '16:9';
    if (!VIDEO_RATIOS.includes(ar)) throw new Error(`aspect_ratio must be one of ${VIDEO_RATIOS.join(', ')}`);
    endpoint = 'https://api.beatapi.io/v1/videos/tasks';
    body = { model: 'muse-video-2', prompt, duration, aspect_ratio: ar };
    if (refs.length) body.reference_images = refs;
  } else {
    const ar = input.aspectRatio || 'auto';
    if (!IMAGE_RATIOS.includes(ar)) throw new Error(`aspect_ratio must be one of ${IMAGE_RATIOS.join(', ')}`);
    endpoint = 'https://api.beatapi.io/v1/images/tasks';
    body = { model: 'muse-image-2', prompt, aspect_ratio: ar };
    if (refs.length) body.images = refs;
  }
  await Actor.pushData({
    mode: 'validate_request',
    valid: true,
    model,
    endpoint,
    forbidden_fields_guarded: model === 'muse-video-2' ? VIDEO_FORBIDDEN : IMAGE_FORBIDDEN,
    request_body: body,
    docs: model === 'muse-video-2'
      ? 'https://docs.beatapi.io/api-reference/video-api/muse-video-2'
      : 'https://docs.beatapi.io/api-reference/image-api/muse-image-2',
  });
}

log.info('Completed Muse 2 Actor run cleanly.');
await Actor.exit();
