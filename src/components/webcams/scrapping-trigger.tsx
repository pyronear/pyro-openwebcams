"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useRouter } from "next/navigation";

import { useTranslations } from "next-intl";

import SyncIcon from "@mui/icons-material/Sync";
import {
  Alert,
  Button,
  CircularProgress,
  MenuItem,
  Select,
  SelectChangeEvent,
  Stack,
  Typography,
} from "@mui/material";

import type { ScrappingJobState, ScrappingSource } from "@/lib/scrappingRunner";

type ScrappingTriggerProps = {
  align?: "center" | "flex-end" | "flex-start";
};

const POLL_INTERVAL_MS = 2000;

export const ScrappingTrigger = ({
  align = "flex-start",
}: ScrappingTriggerProps) => {
  const t = useTranslations("webcams");
  const router = useRouter();
  const [source, setSource] = useState<ScrappingSource>("savoie");
  const [job, setJob] = useState<ScrappingJobState | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [requestError, setRequestError] = useState<string | null>(null);
  const prevStatusRef = useRef<string | null>(null);

  const applyJobState = useCallback(
    (nextJob: ScrappingJobState) => {
      const prevStatus = prevStatusRef.current;

      prevStatusRef.current = nextJob.status;
      setJob(nextJob);

      if (prevStatus === "running" && nextJob.status !== "running") {
        router.refresh();
      }
    },
    [router],
  );

  const fetchStatus = useCallback(async () => {
    try {
      const response = await fetch("/api/scrapping", { cache: "no-store" });

      if (!response.ok) {
        return;
      }

      const data = (await response.json()) as ScrappingJobState;

      applyJobState(data);
    } catch {
      // Ignore transient polling failures; the next interval retries.
    }
  }, [applyJobState]);

  useEffect(() => {
    void fetchStatus();
  }, [fetchStatus]);

  useEffect(() => {
    if (job?.status !== "running") {
      return undefined;
    }

    const timer = setInterval(() => {
      void fetchStatus();
    }, POLL_INTERVAL_MS);

    return () => clearInterval(timer);
  }, [fetchStatus, job?.status]);

  const handleSourceChange = (event: SelectChangeEvent<ScrappingSource>) => {
    setSource(event.target.value as ScrappingSource);
  };

  const handleLaunch = async () => {
    setIsSubmitting(true);
    setRequestError(null);

    try {
      const response = await fetch("/api/scrapping", {
        body: JSON.stringify({ source }),
        headers: { "Content-Type": "application/json" },
        method: "POST",
      });

      const data = (await response.json()) as {
        error?: string;
        job?: ScrappingJobState;
      };

      if (data.job) {
        applyJobState(data.job);
      }

      if (!response.ok && response.status !== 409) {
        setRequestError(t("scrapping.requestError"));
      }
    } catch {
      setRequestError(t("scrapping.requestError"));
    } finally {
      setIsSubmitting(false);
    }
  };

  const isRunning = job?.status === "running";
  const lastLog = job?.recentLogs[job.recentLogs.length - 1];

  return (
    <Stack alignItems={align} spacing={1.5}>
      <Stack
        alignItems="center"
        direction={{ sm: "row", xs: "column" }}
        spacing={1.5}
      >
        <Select<ScrappingSource>
          aria-label={t("scrapping.sourceLabel")}
          disabled={isRunning || isSubmitting}
          onChange={handleSourceChange}
          size="small"
          sx={{ minWidth: 260 }}
          value={source}
        >
          <MenuItem value="savoie">{t("scrapping.sources.savoie")}</MenuItem>

          <MenuItem value="skaping">{t("scrapping.sources.skaping")}</MenuItem>

          <MenuItem value="france-montagnes">
            {t("scrapping.sources.france-montagnes")}
          </MenuItem>
        </Select>

        <Button
          disabled={isRunning || isSubmitting}
          onClick={handleLaunch}
          startIcon={
            isRunning ? (
              <CircularProgress color="inherit" size={16} />
            ) : (
              <SyncIcon />
            )
          }
          variant="contained"
        >
          {isRunning
            ? t("scrapping.runningButton")
            : t("scrapping.launchButton")}
        </Button>
      </Stack>

      {requestError && (
        <Alert severity="error" sx={{ width: "100%" }}>
          {requestError}
        </Alert>
      )}

      {!requestError && job?.status === "running" && (
        <Alert severity="info" sx={{ textAlign: "left", width: "100%" }}>
          <Typography sx={{ m: 0, textAlign: "left" }} variant="body2">
            {t("scrapping.runningStatus", {
              step: job.currentStep ?? job.source ?? source,
            })}
          </Typography>

          {lastLog && (
            <Typography
              component="div"
              sx={{ fontFamily: "monospace", mt: 0.5 }}
              variant="caption"
            >
              {lastLog}
            </Typography>
          )}
        </Alert>
      )}

      {!requestError && job?.status === "success" && (
        <Alert severity="success" sx={{ textAlign: "left", width: "100%" }}>
          <Typography sx={{ m: 0, textAlign: "left" }} variant="body2">
            {t("scrapping.successStatus")}
          </Typography>

          {job.summaries.map((line) => (
            <Typography
              component="div"
              key={line}
              sx={{ fontFamily: "monospace", mt: 0.5 }}
              variant="caption"
            >
              {line}
            </Typography>
          ))}
        </Alert>
      )}

      {!requestError && job?.status === "error" && (
        <Alert severity="error" sx={{ textAlign: "left", width: "100%" }}>
          {t("scrapping.errorStatus", { error: job.error ?? "unknown" })}
        </Alert>
      )}
    </Stack>
  );
};
