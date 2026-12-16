import { spawn } from "node:child_process";
import path from "node:path";
import "server-only";

export type ScrappingStatus = "idle" | "running" | "success" | "error";
export type ScrappingSource = "savoie" | "skaping" | "france-montagnes";

export type ScrappingJobState = {
  status: ScrappingStatus;
  source: ScrappingSource | null;
  currentStep: string | null;
  startedAt: string | null;
  finishedAt: string | null;
  exitCode: number | null;
  error: string | null;
  summaries: string[];
  recentLogs: string[];
};

type ScrappingStep = {
  label: string;
  script: string;
};

const SOURCE_STEPS: Record<ScrappingSource, ScrappingStep[]> = {
  savoie: [
    { label: "skaping", script: "src/run_skaping.py" },
    { label: "france-montagnes", script: "src/run_france_montagnes.py" },
  ],
  skaping: [{ label: "skaping", script: "src/run_skaping.py" }],
  "france-montagnes": [
    { label: "france-montagnes", script: "src/run_france_montagnes.py" },
  ],
};

const MAX_LOG_LINES = 40;
const SUMMARY_LINE_RE =
  /^\[(?:skaping|france_montagnes)\]\s+\d+\s+webcams retenues/;

const globalForScrapping = globalThis as typeof globalThis & {
  __scrappingJob?: ScrappingJobState;
};

function getState(): ScrappingJobState {
  if (!globalForScrapping.__scrappingJob) {
    globalForScrapping.__scrappingJob = {
      status: "idle",
      source: null,
      currentStep: null,
      startedAt: null,
      finishedAt: null,
      exitCode: null,
      error: null,
      summaries: [],
      recentLogs: [],
    };
  }

  return globalForScrapping.__scrappingJob;
}

export function isValidScrappingSource(
  value: unknown,
): value is ScrappingSource {
  return (
    value === "savoie" || value === "skaping" || value === "france-montagnes"
  );
}

export function getScrappingStatus(): ScrappingJobState {
  const state = getState();

  return {
    ...state,
    summaries: [...state.summaries],
    recentLogs: [...state.recentLogs],
  };
}

function appendLogLines(state: ScrappingJobState, chunk: string): void {
  const lines = chunk
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  for (const line of lines) {
    state.recentLogs.push(line);

    if (state.recentLogs.length > MAX_LOG_LINES) {
      state.recentLogs.shift();
    }

    if (SUMMARY_LINE_RE.test(line)) {
      state.summaries.push(line);
    }
  }
}

function runStepQueue(
  state: ScrappingJobState,
  steps: ScrappingStep[],
  index: number,
): void {
  const step = steps[index];

  if (!step) {
    state.status = "success";
    state.currentStep = null;
    state.exitCode = 0;
    state.finishedAt = new Date().toISOString();

    return;
  }

  state.currentStep = step.label;

  const scrappingDir = path.join(process.cwd(), "scrapping");
  const apiUrl = process.env.FASTAPI_URL ?? "http://127.0.0.1:8000";

  const child = spawn(
    "uv",
    [
      "run",
      "--directory",
      scrappingDir,
      "python",
      step.script,
      "--api-url",
      apiUrl,
    ],
    {
      cwd: process.cwd(),
      env: {
        ...process.env,
        FASTAPI_URL: apiUrl,
        PYTHONIOENCODING: "utf-8",
        PYTHONUNBUFFERED: "1",
      },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );

  let stdoutBuffer = "";
  let stderrBuffer = "";

  child.stdout?.on("data", (data: Buffer) => {
    stdoutBuffer += data.toString("utf-8");
    const lastNewline = stdoutBuffer.lastIndexOf("\n");

    if (lastNewline !== -1) {
      appendLogLines(state, stdoutBuffer.slice(0, lastNewline));
      stdoutBuffer = stdoutBuffer.slice(lastNewline + 1);
    }
  });

  child.stderr?.on("data", (data: Buffer) => {
    stderrBuffer += data.toString("utf-8");
    const lastNewline = stderrBuffer.lastIndexOf("\n");

    if (lastNewline !== -1) {
      appendLogLines(state, stderrBuffer.slice(0, lastNewline));
      stderrBuffer = stderrBuffer.slice(lastNewline + 1);
    }
  });

  child.on("error", (err) => {
    state.status = "error";
    state.currentStep = null;
    state.exitCode = 1;
    state.error = err.message;
    state.finishedAt = new Date().toISOString();
  });

  child.on("close", (code) => {
    if (stdoutBuffer) {
      appendLogLines(state, stdoutBuffer);
    }

    if (stderrBuffer) {
      appendLogLines(state, stderrBuffer);
    }

    if (code !== 0) {
      state.status = "error";
      state.currentStep = null;
      state.exitCode = code ?? 1;
      state.error = `Step "${step.label}" exited with code ${code ?? 1}`;
      state.finishedAt = new Date().toISOString();

      return;
    }

    runStepQueue(state, steps, index + 1);
  });
}

export function startScrapping(source: ScrappingSource): {
  started: boolean;
  job: ScrappingJobState;
} {
  const state = getState();

  if (state.status === "running") {
    return { started: false, job: getScrappingStatus() };
  }

  state.status = "running";
  state.source = source;
  state.currentStep = SOURCE_STEPS[source][0]?.label ?? null;
  state.startedAt = new Date().toISOString();
  state.finishedAt = null;
  state.exitCode = null;
  state.error = null;
  state.summaries = [];
  state.recentLogs = [];

  runStepQueue(state, SOURCE_STEPS[source], 0);

  return { started: true, job: getScrappingStatus() };
}
