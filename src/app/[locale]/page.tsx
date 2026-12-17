import { WebcamMapSection } from "@/components/home/webcam-map-section";

import { getHomeWebcamData } from "@/features/webcams/api/getHomeWebcamData";
import { getWebcamList } from "@/features/webcams/api/getWebcamList";
import { loadSafely } from "@/features/webcams/api/loadSafely";

import { MapWebcam } from "@/types/home-webcam-types";

import { createWebcam } from "./webcams/action";

export default async function Home() {
  const [home, list] = await Promise.all([
    loadSafely(getHomeWebcamData, {
      integratedPercentage: 0,
      totalWebcams: 0,
      webcams: [],
    }),
    loadSafely(getWebcamList, []),
  ]);

  // The home endpoint only carries what the pins need: enrich it with the
  // details of the full list for the webcam card.
  const details = new Map(list.data.map((webcam) => [webcam.id, webcam]));
  const webcams: MapWebcam[] = home.data.webcams.map((webcam) => {
    const detail = details.get(webcam.id);

    return {
      ...webcam,
      activityStatus: detail?.activityStatus ?? null,
      angleOfView: detail?.angleOfView ?? null,
      elevation: detail?.elevation ?? null,
      mediaType: detail?.mediaType ?? null,
      refreshMinutes: detail?.refreshMinutes ?? null,
    };
  });

  return (
    <WebcamMapSection
      backendFailed={home.failed}
      createAction={createWebcam}
      integratedPercentage={home.data.integratedPercentage}
      totalWebcams={home.data.totalWebcams}
      webcams={webcams}
    />
  );
}
