import { CameraType } from "./home-webcam-types";

export type MediaType = "IMAGE" | "VIDEO" | "LIVE";

export type ActivityStatus = "ACTIVE" | "SUSPECTED_INACTIVE" | "INACTIVE";

export type WebcamWithStatus = {
  id: string;
  name: string;
  url: string | null;
  cameraType: CameraType;
  angleOfView: number;
  elevation: number | null;
  latitude: number;
  longitude: number;
  refreshMinutes: number | null;
  mediaType: MediaType | null;
  activityStatus: ActivityStatus | null;
  comments: string | null;
  integrationStatus: {
    id: string;
    code: string;
    labelKey: string;
  };
};
