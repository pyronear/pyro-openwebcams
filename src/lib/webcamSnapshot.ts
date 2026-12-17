import "server-only";

import { getWebcamList } from "@/features/webcams/api/getWebcamList";

import { WebcamWithStatus } from "@/types/webcam-types";

/**
 * Finds the latest picture of a webcam from its public page.
 *
 * Only sources known to publish a *live* picture are trusted: their pages
 * expose it as `og:image` / `twitter:image` (Skaping, webcam-hd, Roundshot),
 * or the stored URL is already the picture (Trinum). Other sites
 * often put a static promotional photo there, which would be misleading.
 */

const USER_AGENT =
  "Mozilla/5.0 (compatible; PyronearOpenWebcams/1.0; +https://pyronear.org)";
const PAGE_TIMEOUT_MS = 6000;
const IMAGE_TIMEOUT_MS = 8000;
const MAX_IMAGE_BYTES = 8 * 1024 * 1024;
// Webcams refresh every few minutes: no need to ask more often.
const SNAPSHOT_TTL_MS = 10 * 60 * 1000;
const LIST_TTL_MS = 5 * 60 * 1000;

const PAGE_HOSTS = [
  /(^|\.)skaping\.com$/,
  /(^|\.)webcam-hd\.com$/,
  /(^|\.)roundshot\.com$/,
];

const IMAGE_PATH_RE = /\.(jpe?g|png|webp)$/i;
const DIRECT_IMAGE_HOSTS = [/(^|\.)trinum\.com$/];

type CacheEntry<T> = { expires: number; value: T };

const globalCache = globalThis as typeof globalThis & {
  // Only the resolved picture URL is cached (not the bytes): next/image keeps
  // the resized pictures in its own disk cache.
  __webcamSnapshotCache?: Map<string, CacheEntry<string | null>>;
  __webcamListCache?: CacheEntry<WebcamWithStatus[]>;
};

export type Snapshot = {
  body: ArrayBuffer;
  contentType: string;
};

const snapshotCache = (globalCache.__webcamSnapshotCache ??= new Map());

const fetchWithTimeout = (url: string, timeoutMs: number) =>
  fetch(url, {
    cache: "no-store",
    headers: { "User-Agent": USER_AGENT },
    redirect: "follow",
    signal: AbortSignal.timeout(timeoutMs),
  });

const matches = (host: string, patterns: RegExp[]) =>
  patterns.some((pattern) => pattern.test(host));

const metaContent = (html: string, name: string) => {
  // Attribute order varies between sites: match both orders.
  const patterns = [
    new RegExp(
      `<meta[^>]+(?:property|name)=["']${name}["'][^>]*content=["']([^"']+)["']`,
      "i",
    ),
    new RegExp(
      `<meta[^>]+content=["']([^"']+)["'][^>]*(?:property|name)=["']${name}["']`,
      "i",
    ),
  ];

  for (const pattern of patterns) {
    const match = html.match(pattern);

    if (match) {
      return match[1].replace(/&amp;/g, "&");
    }
  }

  return null;
};

/** URL of the latest picture, or null when the source is not supported. */
async function resolveImageUrl(pageUrl: string): Promise<string | null> {
  const url = new URL(pageUrl);

  if (
    matches(url.hostname, DIRECT_IMAGE_HOSTS) ||
    IMAGE_PATH_RE.test(url.pathname)
  ) {
    return url.toString();
  }

  if (!matches(url.hostname, PAGE_HOSTS)) {
    return null;
  }

  const response = await fetchWithTimeout(url.toString(), PAGE_TIMEOUT_MS);

  if (!response.ok) {
    return null;
  }

  const html = await response.text();
  const twitter = metaContent(html, "twitter:image");
  const og = metaContent(html, "og:image");
  // Roundshot: og:image is a 5 MB panorama, twitter:image its thumbnail.
  const image = twitter?.includes("thumbnail") ? twitter : (og ?? twitter);

  return image ? new URL(image, response.url).toString() : null;
}

async function downloadImage(imageUrl: string): Promise<Snapshot | null> {
  const response = await fetchWithTimeout(imageUrl, IMAGE_TIMEOUT_MS);
  const contentType = response.headers.get("content-type") ?? "";
  const length = Number(response.headers.get("content-length") ?? 0);

  if (
    !response.ok ||
    !contentType.startsWith("image/") ||
    length > MAX_IMAGE_BYTES
  ) {
    return null;
  }

  const body = await response.arrayBuffer();

  return body.byteLength > MAX_IMAGE_BYTES ? null : { body, contentType };
}

async function getCachedWebcamList(): Promise<WebcamWithStatus[]> {
  const cached = globalCache.__webcamListCache;

  if (cached && cached.expires > Date.now()) {
    return cached.value;
  }

  const value = await getWebcamList();

  globalCache.__webcamListCache = { expires: Date.now() + LIST_TTL_MS, value };

  return value;
}

async function getImageUrl(id: string): Promise<string | null> {
  const cached = snapshotCache.get(id);

  if (cached && cached.expires > Date.now()) {
    return cached.value;
  }

  const webcam = (await getCachedWebcamList()).find((item) => item.id === id);
  let imageUrl: string | null = null;

  if (webcam?.url) {
    try {
      imageUrl = await resolveImageUrl(webcam.url);
    } catch {
      imageUrl = null;
    }
  }

  snapshotCache.set(id, {
    expires: Date.now() + SNAPSHOT_TTL_MS,
    value: imageUrl,
  });

  return imageUrl;
}

/**
 * Latest picture of the webcam with this id, or null. Only URLs stored in
 * the database are fetched, never one given by the client.
 */
export async function getWebcamSnapshot(id: string): Promise<Snapshot | null> {
  const imageUrl = await getImageUrl(id);

  if (!imageUrl) {
    return null;
  }

  try {
    return await downloadImage(imageUrl);
  } catch {
    // Unreachable or slow source: the illustration is shown instead.
    return null;
  }
}
