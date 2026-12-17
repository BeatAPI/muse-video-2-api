#!/usr/bin/env node
/**
 * End-to-end chain: Muse Image 2 ($0.008) keyframe -> Muse Video 2 ($0.01/s) reference_images video.
 * Usage: BEATAPI_API_KEY=sk-... node node/chain.mjs "Image prompt" "Video prompt" [duration]
 */
import crypto from 'node:crypto';

const API = (process.env.BEATAPI_BASE_URL || 'https://api.beatapi.io').replace(/\/+$/, '');
const KEY = process.env.BEATAPI_API_KEY;
if (!KEY) {
  console.error('Set BEATAPI_API_KEY first (get one at https://beatapi.io/dashboard).');
  process.exit(1);
}

const imagePrompt =
  process.argv[2] ||
  'A sleek matte-black espresso machine on a warm walnut counter, crisp studio rim light, 35mm product shot';
const videoPrompt =
  process.argv[3] ||
  'The espresso machine from the reference image pulls a rich shot into a glass cup, slow dolly push-in, steam rising, realistic espresso audio';
const duration = Number(process.argv[4] || 10);

async function submitAndWait(path, body, defaultPollSec) {
  const res = await fetch(`${API}${path}`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${KEY}`,
      'Content-Type': 'application/json',
      'Idempotency-Key': crypto.randomUUID(),
    },
    body: JSON.stringify(body),
  });
  const payload = await res.json();
  if (!res.ok) {
    throw new Error(`${res.status} ${payload.error?.code}: ${payload.error?.message}`);
  }
  const taskId = payload.data.id;
  while (true) {
    const pRes = await fetch(`${API}/v1/tasks/${encodeURIComponent(taskId)}`, {
      headers: { Authorization: `Bearer ${KEY}` },
    });
    const pBody = await pRes.json();
    if (!pRes.ok) {
      throw new Error(`${pRes.status} ${pBody.error?.code}: ${pBody.error?.message}`);
    }
    const task = pBody.data;
    if (task.status === 'succeeded') return task;
    if (task.status === 'failed') {
      throw new Error(`Task ${taskId} failed (${task.error_code}): ${task.error_message}`);
    }
    await new Promise((r) => setTimeout(r, (task.poll_after_seconds || defaultPollSec) * 1000));
  }
}

const imgTask = await submitAndWait(
  '/v1/images/tasks',
  { model: 'muse-image-2', prompt: imagePrompt, aspect_ratio: '16:9' },
  5,
);
const imageUrl = imgTask.output.url;
console.log('1) Keyframe ready:', imageUrl);

const vidTask = await submitAndWait(
  '/v1/videos/tasks',
  {
    model: 'muse-video-2',
    prompt: videoPrompt,
    reference_images: [imageUrl],
    duration,
    aspect_ratio: '16:9',
  },
  8,
);
console.log('2) Video ready:', vidTask.output.url);
console.log(`Estimated total: $${(0.008 + duration * 0.01).toFixed(3)}`);
