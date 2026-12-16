import csv
import math
import os
from pathlib import Path
from typing import Literal

SummaryMode = Literal["latest", "total"]
ENERGY_FIELDS = {
    "cpu": "cpu_energy",
    "gpu": "gpu_energy",
    "ram": "ram_energy",
}
REQUIRED_FIELDS = {
    "timestamp",
    "run_id",
    "duration",
    "emissions",
    "energy_consumed",
    "cpu_energy",
    "gpu_energy",
    "ram_energy",
    "water_consumed",
    "tracking_mode",
}


def get_emissions_csv_path() -> Path:
    backend_dir = Path(__file__).resolve().parent.parent
    output_dir = Path(os.getenv("CODECARBON_OUTPUT_DIR", "./emissions"))
    if not output_dir.is_absolute():
        output_dir = backend_dir / output_dir
    return output_dir / os.getenv("CODECARBON_OUTPUT_FILE", "emissions.csv")


def _number(row: dict[str, str], field: str) -> float:
    try:
        value = float(row[field])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Invalid numeric value in CodeCarbon field {field!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"Non-finite value in CodeCarbon field {field!r}")
    return value


def _energy_shares(energy: dict[str, float]) -> dict[str, float | None]:
    total = math.fsum(energy.values())
    if total == 0:
        return {source: None for source in energy}
    return {source: value / total * 100 for source, value in energy.items()}


def _read_runs() -> list[dict[str, str]]:
    path = get_emissions_csv_path()
    if not path.is_file():
        raise FileNotFoundError(path)

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError("CodeCarbon CSV has no header")
        missing_fields = REQUIRED_FIELDS.difference(reader.fieldnames)
        if missing_fields:
            fields = ", ".join(sorted(missing_fields))
            raise ValueError(f"CodeCarbon CSV is missing fields: {fields}")
        runs = [row for row in reader if row]

    if not runs:
        raise ValueError("CodeCarbon CSV contains no completed runs")

    for row in runs:
        if not row.get("timestamp") or not row.get("run_id"):
            raise ValueError(
                "CodeCarbon CSV contains a run without timestamp or run_id"
            )
        for field in (
            "duration",
            "emissions",
            "energy_consumed",
            "cpu_energy",
            "gpu_energy",
            "ram_energy",
            "water_consumed",
        ):
            _number(row, field)

    return runs


def get_carbon_summary(mode: SummaryMode) -> dict[str, object]:
    runs = _read_runs()

    if mode == "latest":
        run = max(runs, key=lambda row: row["timestamp"])
        energy = {
            source: _number(run, field)
            for source, field in ENERGY_FIELDS.items()
        }
        return {
            "mode": "latest",
            "runId": run["run_id"],
            "timestamp": run["timestamp"],
            "trackingMode": run["tracking_mode"],
            "durationSeconds": _number(run, "duration"),
            "emissionsKg": _number(run, "emissions"),
            "energyKwh": _number(run, "energy_consumed"),
            "waterConsumed": _number(run, "water_consumed"),
            "energyBreakdownKwh": energy,
            "energyBreakdownPercent": _energy_shares(energy),
            "measurementNote": (
                "CodeCarbon estimates machine-level consumption; it does not "
                "attribute emissions to individual API requests or functions."
            ),
        }

    energy = {
        source: math.fsum(_number(run, field) for run in runs)
        for source, field in ENERGY_FIELDS.items()
    }
    tracking_modes = {run["tracking_mode"] for run in runs}

    return {
        "mode": "total",
        "runCount": len(runs),
        "firstTimestamp": min(run["timestamp"] for run in runs),
        "lastTimestamp": max(run["timestamp"] for run in runs),
        "trackingMode": (
            next(iter(tracking_modes)) if len(tracking_modes) == 1 else "mixed"
        ),
        "durationSeconds": math.fsum(_number(run, "duration") for run in runs),
        "emissionsKg": math.fsum(_number(run, "emissions") for run in runs),
        "energyKwh": math.fsum(
            _number(run, "energy_consumed") for run in runs
        ),
        "waterConsumed": math.fsum(
            _number(run, "water_consumed") for run in runs
        ),
        "energyBreakdownKwh": energy,
        "energyBreakdownPercent": _energy_shares(energy),
        "measurementNote": (
            "CodeCarbon estimates machine-level consumption; it does not "
            "attribute emissions to individual API requests or functions."
        ),
    }
