"use client";

import { useEffect, useMemo } from "react";
import {
  MapContainer,
  Marker,
  TileLayer,
  useMap,
  useMapEvents,
  ZoomControl,
} from "react-leaflet";
import MarkerClusterGroup from "react-leaflet-cluster";

import { divIcon, latLngBounds, LatLngExpression } from "leaflet";

import { PickedPosition } from "@/types/home-webcam-types";
import { MapWebcam } from "@/types/home-webcam-types";

const FRANCE_CENTER: LatLngExpression = [46.603354, 1.888334];
const FRANCE_ZOOM = 6;
const MAP_TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const MAP_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
// Room taken by the forest header and the floating panels.
const FIT_PADDING_TOP_LEFT: [number, number] = [60, 150];
const FIT_PADDING_BOTTOM_RIGHT: [number, number] = [60, 60];

const pinSvg = (fill: string, ring: string) => `
  <svg width="34" height="44" viewBox="0 0 34 44" xmlns="http://www.w3.org/2000/svg">
    <path d="M17 1C8.16 1 1 8.02 1 16.7c0 11.4 13.6 24.3 15.2 25.8a1.2 1.2 0 0 0 1.6 0C19.4 41 33 28.1 33 16.7 33 8.02 25.84 1 17 1Z" fill="${fill}" stroke="#f4f1e6" stroke-width="1.5"/>
    <circle cx="17" cy="16.5" r="6.2" fill="none" stroke="${ring}" stroke-width="2.6"/>
  </svg>`;

const makePin = (selected: boolean) =>
  divIcon({
    className: `pw-pin${selected ? " is-selected" : ""}`,
    html: selected
      ? pinSvg("#f6b52a", "#22463a")
      : pinSvg("#2a5748", "#f4f1e6"),
    iconAnchor: [17, 43],
    iconSize: [34, 44],
  });

const defaultPin = makePin(false);
const selectedPin = makePin(true);

const pickedPin = divIcon({
  className: "pw-pin is-selected",
  html: pinSvg("#f6b52a", "#ffffff"),
  iconAnchor: [17, 43],
  iconSize: [34, 44],
});

const clusterIcon = (cluster: { getChildCount: () => number }) =>
  divIcon({
    className: "",
    html: `<div class="pw-cluster">${cluster.getChildCount()}</div>`,
    iconSize: [44, 44],
  });

type ViewportProps = {
  selected: MapWebcam | null;
  webcams: MapWebcam[];
};

const ViewportController = ({ selected, webcams }: ViewportProps) => {
  const map = useMap();

  useEffect(() => {
    if (webcams.length === 0) {
      map.setView(FRANCE_CENTER, FRANCE_ZOOM);

      return;
    }

    map.fitBounds(
      latLngBounds(
        webcams.map((webcam) => [webcam.latitude, webcam.longitude]),
      ),
      {
        maxZoom: 11,
        paddingBottomRight: FIT_PADDING_BOTTOM_RIGHT,
        paddingTopLeft: FIT_PADDING_TOP_LEFT,
      },
    );
  }, [map, webcams]);

  useEffect(() => {
    if (selected) {
      map.flyTo(
        [selected.latitude, selected.longitude],
        Math.max(map.getZoom(), 10),
        { duration: 0.6 },
      );
    }
  }, [map, selected]);

  return null;
};

type ClickHandlerProps = {
  isPicking: boolean;
  onMapClick: (position: PickedPosition) => void;
};

const ClickHandler = ({ isPicking, onMapClick }: ClickHandlerProps) => {
  const map = useMapEvents({
    click(event) {
      onMapClick({ lat: event.latlng.lat, lng: event.latlng.lng });
    },
  });

  useEffect(() => {
    map.getContainer().classList.toggle("is-picking", isPicking);
  }, [isPicking, map]);

  return null;
};

export type WebcamMapCanvasProps = {
  isPicking: boolean;
  onMapClick: (position: PickedPosition) => void;
  onSelect: (webcam: MapWebcam) => void;
  pickedPosition: PickedPosition | null;
  selectedId: string | null;
  webcams: MapWebcam[];
};

export const WebcamMapCanvas = ({
  isPicking,
  onMapClick,
  onSelect,
  pickedPosition,
  selectedId,
  webcams,
}: WebcamMapCanvasProps) => {
  const selected = useMemo(
    () => webcams.find((webcam) => webcam.id === selectedId) ?? null,
    [selectedId, webcams],
  );

  return (
    <MapContainer
      center={FRANCE_CENTER}
      className="size-full"
      scrollWheelZoom
      zoom={FRANCE_ZOOM}
      zoomControl={false}
    >
      <TileLayer attribution={MAP_ATTRIBUTION} url={MAP_TILE_URL} />

      <ZoomControl position="bottomleft" />

      <ViewportController selected={selected} webcams={webcams} />

      <ClickHandler isPicking={isPicking} onMapClick={onMapClick} />

      <MarkerClusterGroup
        chunkedLoading
        iconCreateFunction={clusterIcon}
        maxClusterRadius={48}
        showCoverageOnHover={false}
      >
        {webcams.map((webcam) => (
          <Marker
            eventHandlers={{
              click: () => {
                if (!isPicking) {
                  onSelect(webcam);
                }
              },
            }}
            icon={webcam.id === selectedId ? selectedPin : defaultPin}
            key={webcam.id}
            position={[webcam.latitude, webcam.longitude]}
            title={webcam.name}
            zIndexOffset={webcam.id === selectedId ? 1000 : 0}
          />
        ))}
      </MarkerClusterGroup>

      {pickedPosition && (
        <Marker
          icon={pickedPin}
          position={[pickedPosition.lat, pickedPosition.lng]}
          zIndexOffset={2000}
        />
      )}
    </MapContainer>
  );
};
