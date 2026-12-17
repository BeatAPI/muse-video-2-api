/**
 * Zero-dependency TypeScript client for Meta Muse Video 2 ($0.01/s) & Muse Image 2 ($0.008/img) on BeatAPI.
 * Strict validation blocks unsupported 400-triggering fields before any request leaves your process.
 */

export const BEATAPI_BASE_URL = "https://api.beatapi.io";
export const VIDEO_MODEL = "muse-video-2" as const;
export const IMAGE_MODEL = "muse-image-2" as const;

export const VIDEO_ASPECT_RATIOS = ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"] as const;
export type VideoAspectRatio = (typeof VIDEO_ASPECT_RATIOS)[number];

export const IMAGE_ASPECT_RATIOS = ["auto", "1:1", "16:9", "9:16", "4:3", "3:4"] as const;
export type ImageAspectRatio = (typeof IMAGE_ASPECT_RATIOS)[number];

export const VIDEO_FORBIDDEN_FIELDS = [
  "images",
  "reference_videos",
  "reference_audios",
  "generate_audio",
  "seed",
  "task_type",
] as const;

export const IMAGE_FORBIDDEN_FIELDS = [
  "resolution",
  "size",
  "output_format",
  "quality",
  "seed",
  "background",
  "enhance_prompt",
  "n",
  "reference_images",
] as const;

const VIDEO_ALLOWED = new Set([
  "model",
  "prompt",
  "reference_images",
  "duration",
  "aspect_ratio",
  "resolution",
  "callback_url",
]);

const IMAGE_ALLOWED = new Set([
  "model",
  "prompt",
  "images",
  "aspect_ratio",
  "callback_url",
]);

export interface MuseVideoRequest {
  model: typeof VIDEO_MODEL;
  prompt: string;
  reference_images?: string[];
  duration?: number;
  aspect_ratio?: VideoAspectRatio;
  resolution?: "720p";
  callback_url?: string;
}

export interface MuseImageRequest {
  model: typeof IMAGE_MODEL;
  prompt: string;
  images?: string[];
  aspect_ratio?: ImageAspectRatio;
  callback_url?: string;
}

export interface TaskMediaItem {
  type: "video" | "image";
  url: string;
  mime_type?: string;
}

export interface TaskRecord {
  id: string;
  object: "task";
  task_kind: "video" | "image";
  model: string;
  status: "queued" | "processing" | "succeeded" | "failed";
  poll_after_seconds?: number;
  output: {
    url?: string;
    r2_url?: string;
    media?: TaskMediaItem[];
  } | null;
  usage?: {
    credits_reserved?: number;
    credits_settled?: number;
    credits_refunded?: number;
    credits_charged?: number;
    billable_duration_seconds?: number;
  };
  error_code?: string | null;
  error_message?: string | null;
  retryable?: boolean;
  request_id?: string;
}

export interface CostEstimate {
  model: string;
  beatapiCostUsd: number;
  metaOfficialCostUsd: number;
  savingsUsd: number;
  savingsPercent: number;
  failedTaskCostUsd: number;
}

export class ValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ValidationError";
  }
}

export class BeatAPIError extends Error {
  readonly statusCode?: number;
  readonly code?: string;
  readonly requestId?: string;
  readonly retryable?: boolean;

  constructor(
    message: string,
    opts?: { statusCode?: number; code?: string; requestId?: string; retryable?: boolean },
  ) {
    super(message);
    this.name = "BeatAPIError";
    this.statusCode = opts?.statusCode;
    this.code = opts?.code;
    this.requestId = opts?.requestId;
    this.retryable = opts?.retryable;
  }
}

function validatePublicHttpsUrl(value: unknown, fieldName: string, maxLen?: number): string {
  if (typeof value !== "string" || !value.trim()) {
    throw new ValidationError(`"${fieldName}" must be a public HTTPS URL.`);
  }
  const cleaned = value.trim();
  if (maxLen !== undefined && cleaned.length > maxLen) {
    throw new ValidationError(`"${fieldName}" must be at most ${maxLen} characters.`);
  }
  let parsed: URL;
  try {
    parsed = new URL(cleaned);
  } catch {
    throw new ValidationError(`"${fieldName}" must be a public HTTPS URL.`);
  }
  const host = parsed.hostname.toLowerCase();
  if (
    parsed.protocol !== "https:" ||
    !host ||
    host === "localhost" ||
    host.endsWith(".local") ||
    host === "127.0.0.1" ||
    host.startsWith("10.") ||
    host.startsWith("192.168.") ||
    !host.includes(".")
  ) {
    throw new ValidationError(`"${fieldName}" must be a public HTTPS URL.`);
  }
  return cleaned;
}

function validateUrlArray(items: unknown, fieldName: string): string[] {
  if (!Array.isArray(items)) {
    throw new ValidationError(`"${fieldName}" must be an array.`);
  }
  if (items.length < 1) {
    throw new ValidationError(`"${fieldName}" requires at least 1 item.`);
  }
  if (items.length > 10) {
    throw new ValidationError(`"${fieldName}" accepts at most 10 items.`);
  }
  return items.map((item, idx) => validatePublicHttpsUrl(item, `${fieldName}[${idx}]`));
}

export function validateVideoPayload(payload: Record<string, unknown>): MuseVideoRequest {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new ValidationError("Payload must be a plain object.");
  }
  for (const key of Object.keys(payload)) {
    if ((VIDEO_FORBIDDEN_FIELDS as readonly string[]).includes(key)) {
      if (key === "images") {
        throw new ValidationError(
          'field "images" is not supported by model muse-video-2; use "reference_images" instead.',
        );
      }
      throw new ValidationError(`field "${key}" is not supported by model muse-video-2.`);
    }
    if (!VIDEO_ALLOWED.has(key)) {
      throw new ValidationError(`unknown field for muse-video-2: ${key}`);
    }
  }
  if (payload.model !== VIDEO_MODEL) {
    throw new ValidationError(`"model" must be "${VIDEO_MODEL}".`);
  }
  if (typeof payload.prompt !== "string" || payload.prompt.length < 1 || payload.prompt.length > 5000) {
    throw new ValidationError('"prompt" must be a string of 1 to 5000 characters.');
  }

  const cleaned: MuseVideoRequest = {
    model: VIDEO_MODEL,
    prompt: payload.prompt,
  };

  if (payload.reference_images !== undefined) {
    cleaned.reference_images = validateUrlArray(payload.reference_images, "reference_images");
  }
  if (payload.duration !== undefined) {
    if (
      typeof payload.duration !== "number" ||
      !Number.isInteger(payload.duration) ||
      payload.duration < 4 ||
      payload.duration > 30
    ) {
      throw new ValidationError('"duration" must be a whole integer between 4 and 30.');
    }
    cleaned.duration = payload.duration;
  }
  if (payload.aspect_ratio !== undefined) {
    if (!(VIDEO_ASPECT_RATIOS as readonly string[]).includes(String(payload.aspect_ratio))) {
      throw new ValidationError(
        `"aspect_ratio" must be one of: [${VIDEO_ASPECT_RATIOS.join(" ")}].`,
      );
    }
    cleaned.aspect_ratio = payload.aspect_ratio as VideoAspectRatio;
  }
  if (payload.resolution !== undefined) {
    if (payload.resolution !== "720p") {
      throw new ValidationError('"resolution" must be one of: [720p].');
    }
    cleaned.resolution = "720p";
  }
  if (payload.callback_url !== undefined) {
    cleaned.callback_url = validatePublicHttpsUrl(payload.callback_url, "callback_url", 2048);
  }
  return cleaned;
}

export function validateImagePayload(payload: Record<string, unknown>): MuseImageRequest {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new ValidationError("Payload must be a plain object.");
  }
  for (const key of Object.keys(payload)) {
    if ((IMAGE_FORBIDDEN_FIELDS as readonly string[]).includes(key)) {
      if (key === "reference_images") {
        throw new ValidationError(
          'field "reference_images" is not supported by model muse-image-2; use "images" instead.',
        );
      }
      throw new ValidationError(`field "${key}" is not supported by model muse-image-2.`);
    }
    if (!IMAGE_ALLOWED.has(key)) {
      throw new ValidationError(`unknown field for muse-image-2: ${key}`);
    }
  }
  if (payload.model !== IMAGE_MODEL) {
    throw new ValidationError(`"model" must be "${IMAGE_MODEL}".`);
  }
  if (typeof payload.prompt !== "string" || payload.prompt.length < 1 || payload.prompt.length > 5000) {
    throw new ValidationError('"prompt" must be a string of 1 to 5000 characters.');
  }

  const cleaned: MuseImageRequest = {
    model: IMAGE_MODEL,
    prompt: payload.prompt,
  };

  if (payload.images !== undefined) {
    cleaned.images = validateUrlArray(payload.images, "images");
  }
  if (payload.aspect_ratio !== undefined) {
    if (!(IMAGE_ASPECT_RATIOS as readonly string[]).includes(String(payload.aspect_ratio))) {
      throw new ValidationError(
        `"aspect_ratio" must be one of: [${IMAGE_ASPECT_RATIOS.join(" ")}].`,
      );
    }
    cleaned.aspect_ratio = payload.aspect_ratio as ImageAspectRatio;
  }
  if (payload.callback_url !== undefined) {
    cleaned.callback_url = validatePublicHttpsUrl(payload.callback_url, "callback_url", 2048);
  }
  return cleaned;
}

export function estimateVideoCost(duration = 10): CostEstimate {
  if (!Number.isInteger(duration) || duration < 4 || duration > 30) {
    throw new ValidationError('"duration" must be a whole integer between 4 and 30.');
  }
  const beatapiCostUsd = Number((duration * 0.01).toFixed(6));
  const metaOfficialCostUsd = Number((duration * 0.08).toFixed(6));
  return {
    model: VIDEO_MODEL,
    beatapiCostUsd,
    metaOfficialCostUsd,
    savingsUsd: Number((metaOfficialCostUsd - beatapiCostUsd).toFixed(6)),
    savingsPercent: 87.5,
    failedTaskCostUsd: 0,
  };
}

export function estimateImageCost(count = 1): CostEstimate {
  if (!Number.isInteger(count) || count < 1) {
    throw new ValidationError('"count" must be a positive integer.');
  }
  const beatapiCostUsd = Number((count * 0.008).toFixed(6));
  const metaOfficialCostUsd = Number((count * 0.01).toFixed(6));
  return {
    model: IMAGE_MODEL,
    beatapiCostUsd,
    metaOfficialCostUsd,
    savingsUsd: Number((metaOfficialCostUsd - beatapiCostUsd).toFixed(6)),
    savingsPercent: 20,
    failedTaskCostUsd: 0,
  };
}

export interface ClientOptions {
  apiKey?: string;
  baseUrl?: string;
  fetchImpl?: typeof fetch;
  sleepImpl?: (ms: number) => Promise<void>;
}

export class BeatAPIMuseClient {
  private readonly apiKey: string;
  private readonly baseUrl: string;
  private readonly fetchImpl: typeof fetch;
  private readonly sleepImpl: (ms: number) => Promise<void>;

  constructor(options: ClientOptions = {}) {
    this.apiKey = (options.apiKey ?? process.env.BEATAPI_API_KEY ?? "").trim();
    this.baseUrl = (options.baseUrl ?? process.env.BEATAPI_BASE_URL ?? BEATAPI_BASE_URL).replace(/\/+$/, "");
    this.fetchImpl = options.fetchImpl ?? fetch;
    this.sleepImpl = options.sleepImpl ?? ((ms) => new Promise((resolve) => setTimeout(resolve, ms)));
  }

  private requireKey(): string {
    if (!this.apiKey) {
      throw new BeatAPIError("Missing BEATAPI_API_KEY.", { statusCode: 401, code: "missing_api_key" });
    }
    return this.apiKey;
  }

  private async requestJson<T>(
    method: string,
    path: string,
    opts?: { body?: string; extraHeaders?: Record<string, string>; retryOn5xx?: boolean },
  ): Promise<T> {
    const key = this.requireKey();
    const headers: Record<string, string> = {
      Authorization: `Bearer ${key}`,
      Accept: "application/json",
      ...(opts?.body ? { "Content-Type": "application/json" } : {}),
      ...(opts?.extraHeaders ?? {}),
    };

    for (let attempt = 0; attempt < 3; attempt += 1) {
      const resp = await this.fetchImpl(`${this.baseUrl}${path}`, {
        method,
        headers,
        body: opts?.body,
      });
      const retryableStatus =
        resp.status === 429 || resp.status === 503 || (opts?.retryOn5xx && resp.status >= 500);
      if (retryableStatus && attempt < 2) {
        const retryAfter = Number(resp.headers.get("Retry-After") ?? "2");
        await this.sleepImpl((Number.isFinite(retryAfter) && retryAfter > 0 ? retryAfter : 2) * 1000);
        continue;
      }
      const text = await resp.text();
      let parsed: Record<string, unknown> = {};
      try {
        parsed = text ? (JSON.parse(text) as Record<string, unknown>) : {};
      } catch {
        if (!resp.ok) {
          throw new BeatAPIError(`HTTP ${resp.status}: ${text.slice(0, 300)}`, { statusCode: resp.status });
        }
      }
      if (!resp.ok) {
        const err = (parsed.error ?? {}) as Record<string, unknown>;
        throw new BeatAPIError(
          `${resp.status} ${String(err.code ?? "api_error")}: ${String(err.message ?? text.slice(0, 300))}`,
          {
            statusCode: resp.status,
            code: typeof err.code === "string" ? err.code : undefined,
            requestId: typeof err.request_id === "string" ? err.request_id : undefined,
            retryable: typeof err.retryable === "boolean" ? err.retryable : undefined,
          },
        );
      }
      return parsed as T;
    }
    throw new BeatAPIError(`Request to ${path} failed after retries.`);
  }

  async createVideoTask(
    input: Omit<MuseVideoRequest, "model"> & { model?: typeof VIDEO_MODEL },
    idempotencyKey?: string,
  ): Promise<TaskRecord> {
    const validated = validateVideoPayload({ model: VIDEO_MODEL, ...input });
    const idem = idempotencyKey ?? crypto.randomUUID();
    if (idem.length > 255) {
      throw new ValidationError('"Idempotency-Key" must be at most 255 characters.');
    }
    const resp = await this.requestJson<{ data: TaskRecord }>("POST", "/v1/videos/tasks", {
      body: JSON.stringify(validated),
      extraHeaders: { "Idempotency-Key": idem },
    });
    return resp.data;
  }

  async createImageTask(
    input: Omit<MuseImageRequest, "model"> & { model?: typeof IMAGE_MODEL },
    idempotencyKey?: string,
  ): Promise<TaskRecord> {
    const validated = validateImagePayload({ model: IMAGE_MODEL, ...input });
    const idem = idempotencyKey ?? crypto.randomUUID();
    if (idem.length > 255) {
      throw new ValidationError('"Idempotency-Key" must be at most 255 characters.');
    }
    const resp = await this.requestJson<{ data: TaskRecord }>("POST", "/v1/images/tasks", {
      body: JSON.stringify(validated),
      extraHeaders: { "Idempotency-Key": idem },
    });
    return resp.data;
  }

  async getTask(taskId: string): Promise<TaskRecord> {
    if (!taskId.trim()) {
      throw new ValidationError('"taskId" is required.');
    }
    const resp = await this.requestJson<{ data: TaskRecord }>(
      "GET",
      `/v1/tasks/${encodeURIComponent(taskId.trim())}`,
      { retryOn5xx: true },
    );
    return resp.data;
  }

  async cancelTask(taskId: string): Promise<TaskRecord> {
    if (!taskId.trim()) {
      throw new ValidationError('"taskId" is required.');
    }
    const resp = await this.requestJson<{ data: TaskRecord }>(
      "POST",
      `/v1/tasks/${encodeURIComponent(taskId.trim())}/cancel`,
      { body: "{}" },
    );
    return resp.data;
  }

  async waitForTask(taskId: string, defaultPollSeconds = 8, timeoutSeconds = 1800): Promise<TaskRecord> {
    const deadline = Date.now() + timeoutSeconds * 1000;
    while (true) {
      const task = await this.getTask(taskId);
      if (task.status === "succeeded") {
        return task;
      }
      if (task.status === "failed") {
        throw new BeatAPIError(`Task ${taskId} failed (${task.error_code}): ${task.error_message}`, {
          code: task.error_code ?? undefined,
          requestId: task.request_id,
          retryable: task.retryable,
        });
      }
      if (Date.now() >= deadline) {
        throw new BeatAPIError(`Task ${taskId} timed out after ${timeoutSeconds}s.`);
      }
      const waitSec =
        typeof task.poll_after_seconds === "number" && task.poll_after_seconds > 0
          ? task.poll_after_seconds
          : defaultPollSeconds;
      await this.sleepImpl(waitSec * 1000);
    }
  }

  async chainImageToVideo(params: {
    imagePrompt: string;
    videoPrompt: string;
    imageAspectRatio?: ImageAspectRatio;
    videoAspectRatio?: VideoAspectRatio;
    duration?: number;
    seedImages?: string[];
  }): Promise<{ imageUrl: string; videoUrl: string; imageTask: TaskRecord; videoTask: TaskRecord }> {
    const imgCreated = await this.createImageTask({
      prompt: params.imagePrompt,
      aspect_ratio: params.imageAspectRatio ?? "16:9",
      ...(params.seedImages ? { images: params.seedImages } : {}),
    });
    const imgTask = await this.waitForTask(imgCreated.id, 5);
    const imageUrl = imgTask.output?.url ?? imgTask.output?.media?.[0]?.url;
    if (!imageUrl) {
      throw new BeatAPIError(`Image task ${imgTask.id} succeeded without an output URL.`);
    }
    const vidCreated = await this.createVideoTask({
      prompt: params.videoPrompt,
      reference_images: [imageUrl],
      aspect_ratio: params.videoAspectRatio ?? "16:9",
      duration: params.duration ?? 10,
    });
    const vidTask = await this.waitForTask(vidCreated.id, 8);
    const videoUrl = vidTask.output?.url ?? vidTask.output?.media?.[0]?.url;
    if (!videoUrl) {
      throw new BeatAPIError(`Video task ${vidTask.id} succeeded without an output URL.`);
    }
    return { imageUrl, videoUrl, imageTask: imgTask, videoTask: vidTask };
  }
}
