import "server-only";

import { WebcamWithStatus } from "@/types/webcam-types";

import { getApi } from "./webcamApi";

export async function getWebcamList(): Promise<WebcamWithStatus[]> {
  return getApi("/api/v1/webcams");
}
