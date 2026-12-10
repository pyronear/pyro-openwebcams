import { CameraType } from "./home-webcam-types";

export type WebcamWithStatus = {
  id: string;
  name: string;
  url: string | null;
  cameraType: CameraType;
  angleOfView: number;
  elevation: number | null;
  latitude: number;
  longitude: number;
  refreshSeconds: number | null;
  comments: string | null;
  integrationStatus: {
    id: string;
    code: string;
    labelKey: string;
  };
};
