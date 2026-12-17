#!/usr/bin/env node
/**
 * Generate a 720p video with native synced audio using Meta Muse Video 2 on BeatAPI ($0.01/s).
 * Usage: BEATAPI_API_KEY=sk-... node node/video.mjs "Your prompt" [duration] [aspect_ratio]
 */
import crypto from 'node:crypto';

const API = (process.env.BEATAPI_BASE_URL || 'https://api.beatapi.io').replace(/\/+$/, '');
const KEY = process.env.BEATAPI_API_KEY;
if (!KEY) {
  console.error('Set BEATAPI_API_KEY first (get one at https://beatapi.io/dashboard).');
  process.exit(1);
}

const prompt =
  process.argv[2] ||
  'A red vintage tram climbs a steep hillside street at sunrise, the camera follows it from the side, bells ringing and seagulls calling';
const duration = Number(process.argv[3] || 10);
const aspectRatio = process.argv[4] || '16:9';

if (!Number.isInteger(duration) || duration < 4 || duration > 30) {
  console.error('duration must be a whole integer between 4 and 30.');
  process.exit(1);
}

const createResp = await fetch(`${API}/v1/videos/tasks`, {
  method: 'POST',
  headers: {
    Authorization: `Bearer ${KEY}`,
    'Content-Type': 'application/json',
    'Idempotency-Key': crypto.randomUUID(),
  },
  body: JSON.stringify({
    model: 'muse-video-2',
    prompt,
    duration,
    aspect_ratio: aspectRatio,
  }),
});

const createdBody = await createResp.json();
if (!createResp.ok) {
  throw new Error(`${createResp.status} ${createdBody.error?.code}: ${createdBody.error?.message}`);
}
const taskId = createdBody.data.id;
console.log(`Created ${taskId} (estimated $${(duration * 0.01).toFixed(2)} vs $${(duration * 0.08).toFixed(2)} Meta official)`);

while (true) {
  const pollResp = await fetch(`${API}/v1/tasks/${encodeURIComponent(taskId)}`, {
    headers: { Authorization: `Bearer ${KEY}` },
  });
  const pollBody = await pollResp.json();
  if (!pollResp.ok) {
    throw new Error(`${pollResp.status} ${pollBody.error?.code}: ${pollBody.error?.message}`);
  }
  const task = pollBody.data;
  if (task.status === 'succeeded') {
    console.log('Video URL:', task.output.url);
    break;
  }
  if (task.status === 'failed') {
    throw new Error(`Task failed (${task.error_code}): ${task.error_message}`);
  }
  const waitSec = task.poll_after_seconds || 8;
  await new Promise((r) => setTimeout(r, waitSec * 1000));
}
