import "server-only";

import { HomeWebcamData } from "@/types/home-webcam-types";

import { getApi } from "./webcamApi";

export async function getHomeWebcamData() {
  return getApi<HomeWebcamData>("/api/v1/webcams/home");
}
