import { NextResponse } from "next/server";

import { getWebcamSnapshot } from "@/lib/webcamSnapshot";

export const dynamic = "force-dynamic";

// Same freshness as the snapshot cache: next/image reuses its resized copy
// for this long before asking again.
const CACHE_SECONDS = 600;

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params;
  const snapshot = await getWebcamSnapshot(id);

  if (!snapshot) {
    return new NextResponse(null, {
      headers: { "Cache-Control": `public, max-age=${CACHE_SECONDS}` },
      status: 404,
    });
  }

  return new NextResponse(snapshot.body, {
    headers: {
      "Cache-Control": `public, max-age=${CACHE_SECONDS}`,
      "Content-Type": snapshot.contentType,
    },
  });
}
