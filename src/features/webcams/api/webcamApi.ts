import "server-only";

export class WebcamApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly detail: unknown,
  ) {
    super(`Webcam API request failed with status ${status}`);
    this.name = "WebcamApiError";
  }
}

function getApiUrl(path: string): string {
  const baseUrl = process.env.FASTAPI_URL;

  if (!baseUrl) {
    throw new Error("FASTAPI_URL must be set for webcam API requests");
  }

  return `${baseUrl.replace(/\/+$/, "")}${path}`;
}

async function requestApi<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(getApiUrl(path), {
    ...init,
    cache: "no-store",
  });

  if (!response.ok) {
    const body = await response.text();
    let detail: unknown = body || response.statusText;

    if (body) {
      try {
        detail = JSON.parse(body);
      } catch {
        detail = body;
      }
    }

    throw new WebcamApiError(response.status, detail);
  }

  return response.json() as Promise<T>;
}

export function getApi<T>(path: string): Promise<T> {
  return requestApi<T>(path);
}

export function postApi<T>(path: string, payload: unknown): Promise<T> {
  return requestApi<T>(path, {
    body: JSON.stringify(payload),
    headers: { "Content-Type": "application/json" },
    method: "POST",
  });
}
