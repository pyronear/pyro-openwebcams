import { CreateWebcamInputs } from "@/app/[locale]/webcams/schema";
import "server-only";

import { WebcamWithStatus } from "@/types/webcam-types";

import { postApi } from "./webcamApi";

export async function saveNewWebcam(
  webcam: CreateWebcamInputs,
): Promise<WebcamWithStatus> {
  return postApi("/api/v1/webcams", webcam);
}
