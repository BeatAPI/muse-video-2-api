import test from 'node:test';
import assert from 'node:assert/strict';

import {
  BeatAPIMuseClient,
  IMAGE_FORBIDDEN_FIELDS,
  VIDEO_FORBIDDEN_FIELDS,
  ValidationError,
  estimateImageCost,
  estimateVideoCost,
  validateImagePayload,
  validateVideoPayload,
} from '../dist/client.js';

test('validateVideoPayload accepts valid payload and rejects forbidden fields', () => {
  const valid = validateVideoPayload({
    model: 'muse-video-2',
    prompt: 'A red vintage tram climbs a hillside street at sunrise',
    reference_images: ['https://cdn.beatapi.io/samples/smart-bottle.png'],
    duration: 12,
    aspect_ratio: '16:9',
    resolution: '720p',
  });
  assert.equal(valid.duration, 12);

  for (const field of VIDEO_FORBIDDEN_FIELDS) {
    assert.throws(
      () => validateVideoPayload({ model: 'muse-video-2', prompt: 'test', [field]: 'x' }),
      ValidationError,
    );
  }

  assert.throws(
    () => validateVideoPayload({ model: 'muse-video-2', prompt: 'test', resolution: '1080p' }),
    ValidationError,
  );
  assert.throws(
    () => validateVideoPayload({ model: 'muse-video-2', prompt: 'test', duration: 31 }),
    ValidationError,
  );
});

test('validateImagePayload accepts valid payload and rejects forbidden fields', () => {
  const valid = validateImagePayload({
    model: 'muse-image-2',
    prompt: 'Keep the product and replace the background with marble',
    images: ['https://cdn.beatapi.io/samples/smart-bottle.png'],
    aspect_ratio: '4:3',
  });
  assert.equal(valid.images?.length, 1);

  for (const field of IMAGE_FORBIDDEN_FIELDS) {
    assert.throws(
      () => validateImagePayload({ model: 'muse-image-2', prompt: 'test', [field]: 'x' }),
      ValidationError,
    );
  }
});

test('cost estimators match BeatAPI list rates ($0.01/s and $0.008/img)', () => {
  const v = estimateVideoCost(10);
  assert.equal(v.beatapiCostUsd, 0.1);
  assert.equal(v.metaOfficialCostUsd, 0.8);
  assert.equal(v.savingsPercent, 87.5);

  const i = estimateImageCost(10);
  assert.equal(i.beatapiCostUsd, 0.08);
  assert.equal(i.metaOfficialCostUsd, 0.1);
  assert.equal(i.savingsPercent, 20);
});

test('BeatAPIMuseClient chains Muse Image 2 -> Muse Video 2 with mocked fetch', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url: String(url), method: init?.method, body: init?.body });
    if (String(url).endsWith('/v1/images/tasks')) {
      return new Response(JSON.stringify({ data: { id: 'task_img_1', status: 'queued', poll_after_seconds: 5 } }), {
        status: 201,
      });
    }
    if (String(url).endsWith('/v1/tasks/task_img_1')) {
      return new Response(
        JSON.stringify({
          data: {
            id: 'task_img_1',
            status: 'succeeded',
            output: { url: 'https://media.beatapi.io/outputs/keyframe.webp' },
          },
        }),
        { status: 200 },
      );
    }
    if (String(url).endsWith('/v1/videos/tasks')) {
      const parsed = JSON.parse(String(init?.body));
      assert.deepEqual(parsed.reference_images, ['https://media.beatapi.io/outputs/keyframe.webp']);
      assert.equal(parsed.images, undefined);
      return new Response(JSON.stringify({ data: { id: 'task_vid_1', status: 'queued', poll_after_seconds: 8 } }), {
        status: 201,
      });
    }
    if (String(url).endsWith('/v1/tasks/task_vid_1')) {
      return new Response(
        JSON.stringify({
          data: {
            id: 'task_vid_1',
            status: 'succeeded',
            output: { url: 'https://media.beatapi.io/outputs/clip.mp4' },
          },
        }),
        { status: 200 },
      );
    }
    throw new Error(`Unexpected URL ${url}`);
  };

  const client = new BeatAPIMuseClient({
    apiKey: 'sk-test',
    fetchImpl: fakeFetch,
    sleepImpl: async () => {},
  });

  const result = await client.chainImageToVideo({
    imagePrompt: 'Minimalist bottle on stone',
    videoPrompt: 'Camera orbits the bottle slowly',
    duration: 8,
  });
  assert.equal(result.imageUrl, 'https://media.beatapi.io/outputs/keyframe.webp');
  assert.equal(result.videoUrl, 'https://media.beatapi.io/outputs/clip.mp4');
  assert.equal(calls.length, 4);
});
