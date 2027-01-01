export const apiBase =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Health = { status: "alive" | "ready" | "unavailable" };
export type SystemStatus = {
  dependencies: { database: boolean; redis: boolean };
  workers: string;
  publishing: string;
};
export type Session = {
  username: string | null;
  is_staff: boolean;
  csrf_token: string;
};
export type Page<T> = { count: number; results: T[] };
export type Creator = { id: string; name: string; channel_url: string };
export type Permission = {
  id: string;
  creator: string;
  creator_name: string;
  rights_holder: string;
  evidence: string;
  attribution: string;
  allows_derivatives: boolean;
  allows_commercial_use: boolean;
  expires_at: string | null;
  denial_reason: string;
};
export type Source = {
  id: string;
  title: string;
  creator_name: string;
  denial_reason: string;
  size: number;
  status: "PENDING" | "READY" | "REJECTED";
  rejection_reason: string;
  duration: number | null;
  width: number | null;
  height: number | null;
};
export type Cue = { start: number; end: number; text: string };
export type Captions = {
  status: "QUEUED" | "TRANSCRIBING" | "READY" | "FAILED";
  failure_reason: string;
  language: string;
  cues: Cue[];
};
export type Clip = {
  id: string;
  title: string;
  source_title: string;
  attribution: string;
  denial_reason: string;
  start: number;
  duration: number;
  layout: "crop" | "pad" | "original";
  status: "QUEUED" | "RENDERING" | "READY" | "FAILED";
  failure_reason: string;
  captioned: boolean;
  captions: Captions | null;
  size: number | null;
};

const messages: Record<string, string> = {
  http_403: "Sign in with a staff account to continue.",
  http_404: "That item no longer exists.",
  request_too_large: "The file is larger than the upload limit.",
  permission_revoked: "The creator's permission was revoked.",
  permission_expired: "The creator's permission has expired.",
  permission_not_started: "The creator's permission has not started yet.",
  derivatives_not_allowed: "The permission does not allow edited clips.",
  duplicate_source: "This video has already been uploaded.",
  storage_full: "There is not enough storage space.",
  source_not_ready: "The video is still being checked.",
  source_has_clips: "Delete this video's clips first.",
  clip_exceeds_source: "The clip ends after the video does.",
  duplicate_clip: "An identical clip already exists.",
  invalid_media: "The file is not a supported video.",
  file_missing: "The video file is missing from storage.",
  captions_unavailable:
    "Automatic captions are not set up on this server. See workers/README.md.",
  captions_exist: "This clip already has captions.",
  captions_not_ready: "The captions are not ready to edit yet.",
  clip_not_ready: "Wait until the clip has finished rendering.",
  no_speech: "No speech was found in this clip.",
  transcription_failed: "The speech could not be transcribed.",
  transcription_timeout: "Transcribing took too long.",
  storage_unavailable: "The file storage is not available.",
  render_failed: "Rendering failed.",
  render_timeout: "Rendering took too long.",
  worker_lost: "Rendering was interrupted too many times.",
};

export function explain(code: string): string {
  return messages[code] ?? code.replaceAll("_", " ");
}

/** Field errors can be nested, one object per list item. */
function describe(value: unknown): string {
  if (Array.isArray(value)) return value.map(describe).join(" ").trim();
  if (value && typeof value === "object")
    return Object.values(value).map(describe).join(" ");
  return String(value);
}

async function failure(response: Response): Promise<Error> {
  const body = await response.json().catch(() => null);
  const details = body?.error?.details;
  if (details && typeof details === "object") {
    const text = Object.entries(details)
      .map(([field, value]) => `${field}: ${describe(value)}`)
      .join(" ");
    return new Error(text);
  }
  return new Error(explain(body?.error?.code ?? `http_${response.status}`));
}

export async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${apiBase}${path}`, {
    signal: AbortSignal.timeout(10000),
    cache: "no-store",
    credentials: "include",
  });
  if (!response.ok) throw await failure(response);
  return response.json() as Promise<T>;
}

export async function getBlob(path: string): Promise<Blob> {
  const response = await fetch(`${apiBase}${path}`, {
    cache: "no-store",
    credentials: "include",
  });
  if (!response.ok) throw await failure(response);
  return response.blob();
}

export async function send(
  method: "POST" | "PUT" | "DELETE",
  path: string,
  body?: object | FormData,
): Promise<void> {
  const { csrf_token } = await get<Session>("/api/v1/session/");
  const headers: Record<string, string> = { "X-CSRFToken": csrf_token };
  const isForm = body instanceof FormData;
  if (body && !isForm) headers["Content-Type"] = "application/json";
  const response = await fetch(`${apiBase}${path}`, {
    method,
    headers,
    credentials: "include",
    body: isForm ? body : body && JSON.stringify(body),
  });
  if (!response.ok) throw await failure(response);
}
