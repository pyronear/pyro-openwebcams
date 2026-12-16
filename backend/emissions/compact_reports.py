import csv
import math
import os
import tempfile
from pathlib import Path

from emissions.carbon_report import (
    SUMMARY_EXPERIMENT_PREFIX,
    SUMMARY_RUN_ID,
)

CONSO_SUMMARY_PROMPT = "__SUMMARY__"
CONSO_SUMMARY_NOTE_PREFIX = "Cumulative summary of "

EMISSIONS_SUM_FIELDS = (
    "duration",
    "emissions",
    "cpu_energy",
    "gpu_energy",
    "ram_energy",
    "energy_consumed",
    "water_consumed",
)
EMISSIONS_AVERAGE_FIELDS = (
    "cpu_power",
    "gpu_power",
    "ram_power",
    "cpu_utilization_percent",
    "gpu_utilization_percent",
    "ram_utilization_percent",
    "ram_used_gb",
)
CONSO_SUM_FIELDS = (
    "input_tokens_estimate",
    "output_tokens_estimate",
    "energy_kwh_min",
    "energy_kwh_max",
    "gwp_kgco2eq_min",
    "gwp_kgco2eq_max",
    "adpe_kgSbeq_min",
    "adpe_kgSbeq_max",
    "primary_energy_mj_min",
    "primary_energy_mj_max",
    "water_consumption_l_min",
    "water_consumption_l_max",
)
CONSO_TOKEN_FIELDS = {"input_tokens_estimate", "output_tokens_estimate"}


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    if not path.is_file():
        raise FileNotFoundError(path)

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError(f"{path} has no CSV header")
        header = reader.fieldnames
        rows = [
            {
                key: value
                for key, value in row.items()
                if key is not None and value is not None
            }
            for row in reader
            if row
        ]
    return header, rows


def _number(row: dict[str, str], field: str, path: Path) -> float:
    try:
        value = float(row[field])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Invalid {field!r} in {path}") from error
    if not math.isfinite(value):
        raise ValueError(f"Non-finite {field!r} in {path}")
    return value


def _sum(rows: list[dict[str, str]], field: str, path: Path) -> str:
    return str(math.fsum(_number(row, field, path) for row in rows))


def _sum_tokens(rows: list[dict[str, str]], field: str, path: Path) -> str:
    try:
        values = [int(row[field]) for row in rows]
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Invalid token count in {path}") from error
    if any(value < 0 for value in values):
        raise ValueError(f"Negative token count in {path}")
    return str(sum(values))


def _average(
    rows: list[dict[str, str]],
    field: str,
    durations: list[float],
    total_duration: float,
    path: Path,
) -> str:
    values = [_number(row, field, path) for row in rows]
    if total_duration:
        average = math.fsum(
            value * duration for value, duration in zip(values, durations)
        ) / total_duration
    else:
        average = math.fsum(values) / len(values)
    return str(average)


def _emissions_run_count(row: dict[str, str], path: Path) -> int:
    if row.get("run_id") != SUMMARY_RUN_ID:
        return 1
    experiment_id = row.get("experiment_id", "")
    if not experiment_id.startswith(SUMMARY_EXPERIMENT_PREFIX):
        raise ValueError(f"Invalid emissions summary marker in {path}")
    try:
        count = int(experiment_id.removeprefix(SUMMARY_EXPERIMENT_PREFIX))
    except ValueError as error:
        raise ValueError(f"Invalid emissions summary count in {path}") from error
    if count < 1:
        raise ValueError(f"Invalid emissions summary count in {path}")
    return count


def _emissions_summary(
    rows: list[dict[str, str]], path: Path
) -> dict[str, str]:
    summary = dict(rows[-1])
    durations = [_number(row, "duration", path) for row in rows]
    total_duration = math.fsum(durations)

    for field in EMISSIONS_SUM_FIELDS:
        summary[field] = _sum(rows, field, path)
    summary["emissions_rate"] = str(
        _number(summary, "emissions", path) / total_duration
        if total_duration
        else 0
    )
    for field in EMISSIONS_AVERAGE_FIELDS:
        if field in summary:
            summary[field] = _average(
                rows, field, durations, total_duration, path
            )

    tracking_modes = {row.get("tracking_mode", "") for row in rows}
    if "tracking_mode" in summary:
        summary["tracking_mode"] = (
            next(iter(tracking_modes)) if len(tracking_modes) == 1 else "mixed"
        )
    summary["timestamp"] = max(row["timestamp"] for row in rows)
    summary["run_id"] = SUMMARY_RUN_ID
    summary["experiment_id"] = (
        f"{SUMMARY_EXPERIMENT_PREFIX}"
        f"{sum(_emissions_run_count(row, path) for row in rows)}"
    )
    return summary


def _conso_prompt_count(row: dict[str, str], path: Path) -> int:
    if row.get("prompt") != CONSO_SUMMARY_PROMPT:
        return 1
    note = row.get("token_count_note", "")
    if not note.startswith(CONSO_SUMMARY_NOTE_PREFIX):
        raise ValueError(f"Invalid token summary marker in {path}")
    count_text = note[len(CONSO_SUMMARY_NOTE_PREFIX) :].split(" ", 1)[0]
    try:
        count = int(count_text)
    except ValueError as error:
        raise ValueError(f"Invalid token summary count in {path}") from error
    if count < 1:
        raise ValueError(f"Invalid token summary count in {path}")
    return count


def _conso_summary(rows: list[dict[str, str]], path: Path) -> dict[str, str]:
    summary = dict(rows[-1])
    for field in CONSO_SUM_FIELDS:
        if field in CONSO_TOKEN_FIELDS:
            summary[field] = _sum_tokens(rows, field, path)
        else:
            summary[field] = _sum(rows, field, path)

    warning_codes = dict.fromkeys(
        code
        for row in rows
        for code in row.get("estimation_warnings", "").split(";")
        if code
    )
    summary.update(
        {
            "timestamp_utc": max(row["timestamp_utc"] for row in rows),
            "prompt": CONSO_SUMMARY_PROMPT,
            "provider": "",
            "model_name": "",
            "estimation_warnings": ";".join(warning_codes),
            "token_count_note": (
                f"{CONSO_SUMMARY_NOTE_PREFIX}"
                f"{sum(_conso_prompt_count(row, path) for row in rows)} prompts; "
                "counts and impact ranges are sums; source estimates remain approximate."
            ),
        }
    )
    return summary


def _write_csv(
    path: Path, header: list[str], rows: list[dict[str, str]]
) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            newline="",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary_path = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def _compact(
    path: Path,
    required_fields: set[str],
    summarize,
) -> int:
    header, rows = _read_csv(path)
    missing_fields = required_fields.difference(header)
    if missing_fields:
        raise ValueError(
            f"{path} is missing CSV fields: {', '.join(sorted(missing_fields))}"
        )
    if len(rows) < 2:
        return 0

    older_rows = rows[:-1]
    summary = summarize(older_rows, path)
    _write_csv(path, header, [summary, rows[-1]])
    return len(older_rows)


def compact_reports(
    emissions_path: Path | None = None,
    conso_path: Path | None = None,
) -> dict[str, int]:
    reports_dir = Path(__file__).resolve().parent
    emissions_path = emissions_path or reports_dir / "emissions.csv"
    conso_path = conso_path or reports_dir / "conso_agent.csv"

    return {
        emissions_path.name: _compact(
            emissions_path,
            {
                "timestamp",
                "run_id",
                "experiment_id",
                "duration",
                "emissions",
                "emissions_rate",
                *EMISSIONS_SUM_FIELDS,
                *EMISSIONS_AVERAGE_FIELDS,
            },
            _emissions_summary,
        ),
        conso_path.name: _compact(
            conso_path,
            {
                "timestamp_utc",
                "prompt",
                "provider",
                "model_name",
                "estimation_warnings",
                "token_count_note",
                *CONSO_SUM_FIELDS,
            },
            _conso_summary,
        ),
    }


def main() -> None:
    for filename, rows_compacted in compact_reports().items():
        if rows_compacted:
            print(f"{filename}: summarized {rows_compacted} older rows; kept latest.")
        else:
            print(f"{filename}: no compaction needed.")


if __name__ == "__main__":
    main()
