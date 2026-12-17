#!/usr/bin/env node
/**
 * Generate a single image using Meta Muse Image 2 on BeatAPI ($0.008 flat across all aspect ratios).
 * Usage: BEATAPI_API_KEY=sk-... node node/image.mjs "Your prompt" [aspect_ratio]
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
  'A ceramic coffee mug on a wooden table with the words "BEATAPI" printed on it, soft morning light';
const aspectRatio = process.argv[3] || '16:9';

const createResp = await fetch(`${API}/v1/images/tasks`, {
  method: 'POST',
  headers: {
    Authorization: `Bearer ${KEY}`,
    'Content-Type': 'application/json',
    'Idempotency-Key': crypto.randomUUID(),
  },
  body: JSON.stringify({
    model: 'muse-image-2',
    prompt,
    aspect_ratio: aspectRatio,
  }),
});

const createdBody = await createResp.json();
if (!createResp.ok) {
  throw new Error(`${createResp.status} ${createdBody.error?.code}: ${createdBody.error?.message}`);
}
const taskId = createdBody.data.id;
console.log(`Created ${taskId} ($0.008 flat)`);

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
    console.log('Image URL:', task.output.url);
    break;
  }
  if (task.status === 'failed') {
    throw new Error(`Task failed (${task.error_code}): ${task.error_message}`);
  }
  const waitSec = task.poll_after_seconds || 5;
  await new Promise((r) => setTimeout(r, waitSec * 1000));
}
