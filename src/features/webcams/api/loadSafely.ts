import "server-only";

/**
 * Runs a backend request and falls back to `fallback` when the API is down,
 * so pages still render (with a notice) instead of crashing.
 */
export async function loadSafely<T>(
  loader: () => Promise<T>,
  fallback: T,
): Promise<{ data: T; failed: boolean }> {
  try {
    return { data: await loader(), failed: false };
  } catch (error) {
    console.error("Webcam API request failed:", error);

    return { data: fallback, failed: true };
  }
}
