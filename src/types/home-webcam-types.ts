import type { ActivityStatus, MediaType } from "./webcam-types";

export type IntegrationStatusCode = "INTEGRATED" | "EVALUATION" | "REJECTED";

export type CameraType = "PYRONEAR" | "COMMUNAUTAIRE";

export type HomeWebcam = {
  cameraType: CameraType;
  id: string;
  integrationStatus: {
    code: IntegrationStatusCode;
    labelKey: string;
  };
  latitude: number;
  longitude: number;
  name: string;
  url: string | null;
};

export type HomeWebcamData = {
  integratedPercentage: number;
  totalWebcams: number;
  webcams: HomeWebcam[];
};

/** Home webcam enriched with the details of the full webcam list. */
export type MapWebcam = HomeWebcam & {
  activityStatus: ActivityStatus | null;
  angleOfView: number | null;
  elevation: number | null;
  mediaType: MediaType | null;
  refreshMinutes: number | null;
};

export type PickedPosition = { lat: number; lng: number };
