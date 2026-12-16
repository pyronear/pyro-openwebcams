import { NextRequest, NextResponse } from "next/server";

import {
  getScrappingStatus,
  isValidScrappingSource,
  ScrappingSource,
  startScrapping,
} from "@/lib/scrappingRunner";

export const dynamic = "force-dynamic";

export function GET() {
  return NextResponse.json(getScrappingStatus(), {
    headers: { "Cache-Control": "no-store" },
  });
}

export async function POST(request: NextRequest) {
  let source: ScrappingSource = "savoie";

  try {
    const body = (await request.json()) as { source?: unknown };

    if (body?.source !== undefined) {
      if (!isValidScrappingSource(body.source)) {
        return NextResponse.json({ error: "invalid_source" }, { status: 400 });
      }

      ({ source } = body as { source: ScrappingSource });
    }
  } catch {
    // Empty body defaults to "savoie".
  }

  const result = startScrapping(source);

  if (!result.started) {
    return NextResponse.json(
      { error: "already_running", job: result.job },
      { status: 409 },
    );
  }

  return NextResponse.json(
    { job: result.job },
    { status: 202, headers: { "Cache-Control": "no-store" } },
  );
}
