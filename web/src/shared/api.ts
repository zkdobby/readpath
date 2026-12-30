// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
// The only module that talks to the network. Every call has a timeout, a size cap and a shape check.
// When the gateway cannot be reached the app falls back to recorded responses from public/fixtures and says so.
import type { RemediateResult, SampleDetail, SampleSummary, SubnetState, TaskDetail } from "./types";

const STATIC_BASE: string = (import.meta.env.VITE_API_BASE as string | undefined)?.replace(/\/$/, "") ?? "";
// The public site learns the gateway address at runtime from /live/gateway.json (written by the publisher),
// because the gateway runs behind a tunnel whose address can change. Only tunnel addresses are accepted.
const TUNNEL = /^https:\/\/([a-z0-9-]{3,63}\.trycloudflare\.com|[a-z0-9]{6,40}\.app\.lhr\.life)$/;
let resolvedBase = STATIC_BASE;
let basePromise: Promise<string> | null = null;
const FORCE_RECORDED = import.meta.env.VITE_FIXTURES === "1";
const MAX_JSON_BYTES = 12 * 1024 * 1024;
export const MAX_UPLOAD_BYTES = 8 * 1024 * 1024;
const SAMPLE_ID = /^[a-z0-9-]{3,40}$/;
const TASK_ID = /^[a-f0-9]{24}$/;

export type Source = "live" | "recorded";
export interface Loaded<T> {
  data: T;
  source: Source;
}

export class ApiError extends Error {
  constructor(message: string, readonly status = 0) {
    super(message);
  }
}

/** The gateway base URL: the build-time VITE_API_BASE, else the address published in /live/gateway.json. */
export function apiBase(): Promise<string> {
  if (STATIC_BASE || FORCE_RECORDED) return Promise.resolve(STATIC_BASE);
  basePromise ??= fetchJson("/live/gateway.json", {}, 5000)
    .then((d) => {
      if (isObj(d) && typeof d.api === "string" && TUNNEL.test(d.api)) resolvedBase = d.api;
      return resolvedBase;
    })
    .catch(() => resolvedBase);
  return basePromise;
}

/** Resolve a URL the gateway returned (page images, tagged PDF) against the API base. */
export function resolveUrl(url: string): string {
  if (url.startsWith("/fixtures/")) return url;
  if (!url.startsWith("/api/")) throw new ApiError("unexpected url from gateway");
  return `${resolvedBase}${url}`;
}

async function fetchJson(url: string, init: RequestInit = {}, timeoutMs = 25000): Promise<unknown> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const res = await fetch(url, { ...init, signal: ctl.signal, credentials: "omit" });
    const len = Number(res.headers.get("content-length") ?? "0");
    if (len > MAX_JSON_BYTES) throw new ApiError("response too large");
    const text = await res.text();
    if (text.length > MAX_JSON_BYTES) throw new ApiError("response too large");
    let body: unknown;
    try {
      body = JSON.parse(text);
    } catch {
      throw new ApiError("response is not JSON", res.status);
    }
    if (!res.ok) {
      const msg = isObj(body) && typeof body.error === "string" ? body.error : `request failed (${res.status})`;
      throw new ApiError(msg, res.status);
    }
    return body;
  } catch (e) {
    if (e instanceof ApiError) throw e;
    throw new ApiError(ctl.signal.aborted ? "the gateway took too long" : "the gateway is unreachable");
  } finally {
    clearTimeout(timer);
  }
}

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

function need(cond: boolean, what: string): asserts cond {
  if (!cond) throw new ApiError(`unexpected response shape: ${what}`);
}

export function checkReading(v: unknown): void {
  need(isObj(v), "reading");
  need(Array.isArray(v.utterances) && v.utterances.length <= 5000, "utterances");
  for (const u of v.utterances as unknown[]) {
    need(isObj(u) && typeof u.text === "string" && typeof u.role === "string" && typeof u.page === "number", "utterance");
    need(Array.isArray(u.boxes), "boxes");
  }
  need(Array.isArray(v.page_sizes), "page sizes");
}

function checkSamples(v: unknown): asserts v is { samples: SampleSummary[] } {
  need(isObj(v) && Array.isArray(v.samples), "samples");
  for (const s of v.samples as unknown[]) need(isObj(s) && typeof s.id === "string" && SAMPLE_ID.test(s.id), "sample id");
}

function checkSample(v: unknown): asserts v is SampleDetail {
  need(isObj(v) && typeof v.title === "string" && Array.isArray(v.page_urls), "sample");
  checkReading(v.before);
}

function checkRemediate(v: unknown): asserts v is RemediateResult {
  need(isObj(v) && (v.status === "done" || v.status === "failed") && Array.isArray(v.miners), "result");
  checkReading(v.before);
  if (v.after !== null) checkReading(v.after);
}

function checkSubnet(v: unknown): asserts v is SubnetState {
  need(isObj(v) && typeof v.live === "boolean" && Array.isArray(v.miners) && Array.isArray(v.recent), "subnet");
}

function checkTask(v: unknown): asserts v is TaskDetail {
  need(isObj(v) && typeof v.task_id === "string" && TASK_ID.test(v.task_id), "task");
  checkReading(v.before);
}

async function liveOrRecorded<T>(live: () => Promise<unknown>, recorded: string, check: (v: unknown) => void): Promise<Loaded<T>> {
  // no known gateway (none built in and none published) means recorded responses straight away
  if (!FORCE_RECORDED && (await apiBase())) {
    try {
      const data = await live();
      check(data);
      return { data: data as T, source: "live" };
    } catch (e) {
      if (e instanceof ApiError && e.status >= 400 && e.status < 500) throw e;
    }
  }
  const data = await fetchJson(recorded, {}, 10000);
  check(data);
  return { data: data as T, source: "recorded" };
}

export function getSamples(): Promise<Loaded<{ samples: SampleSummary[] }>> {
  return liveOrRecorded(async () => fetchJson(`${await apiBase()}/api/samples`), "/fixtures/samples.json", checkSamples);
}

export function getSample(id: string): Promise<Loaded<SampleDetail>> {
  if (!SAMPLE_ID.test(id)) return Promise.reject(new ApiError("unknown sample"));
  return liveOrRecorded(async () => fetchJson(`${await apiBase()}/api/samples/${id}`), `/fixtures/samples/${id}.json`, checkSample);
}

export function remediateSample(id: string): Promise<Loaded<RemediateResult>> {
  if (!SAMPLE_ID.test(id)) return Promise.reject(new ApiError("unknown sample"));
  return liveOrRecorded(
    async () => fetchJson(`${await apiBase()}/api/samples/${id}/remediate`, { method: "POST" }, 60000),
    `/fixtures/remediate/${id}.json`,
    checkRemediate,
  );
}

export async function remediateFile(file: File): Promise<Loaded<RemediateResult>> {
  if (file.size > MAX_UPLOAD_BYTES) throw new ApiError("file is larger than 8 MB");
  if (!(await apiBase())) throw new ApiError("uploads need the live gateway, which is offline right now");
  const head = new Uint8Array(await file.slice(0, 5).arrayBuffer());
  if (String.fromCharCode(...head) !== "%PDF-") throw new ApiError("this file is not a PDF");
  const data = await fetchJson(`${await apiBase()}/api/remediate`, {
    method: "POST",
    headers: { "content-type": "application/pdf" },
    body: file,
  }, 90000);
  checkRemediate(data);
  return { data, source: "live" };
}

export function getSubnet(): Promise<Loaded<SubnetState>> {
  return liveOrRecorded(async () => fetchJson(`${await apiBase()}/api/subnet`), "/fixtures/subnet.json", checkSubnet);
}

export function getTask(id: string): Promise<Loaded<TaskDetail>> {
  if (!TASK_ID.test(id)) return Promise.reject(new ApiError("bad task id"));
  return liveOrRecorded(async () => fetchJson(`${await apiBase()}/api/tasks/${id}`), `/fixtures/tasks/${id}.json`, checkTask);
}
