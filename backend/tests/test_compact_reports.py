import csv

import pytest

from emissions.carbon_report import get_carbon_summary
from emissions.compact_reports import compact_reports

EMISSIONS_FIELDS = [
    "timestamp",
    "project_name",
    "run_id",
    "experiment_id",
    "duration",
    "emissions",
    "emissions_rate",
    "cpu_power",
    "gpu_power",
    "ram_power",
    "cpu_energy",
    "gpu_energy",
    "ram_energy",
    "energy_consumed",
    "water_consumed",
    "cpu_utilization_percent",
    "gpu_utilization_percent",
    "ram_utilization_percent",
    "ram_used_gb",
    "tracking_mode",
]
CONSO_FIELDS = [
    "timestamp_utc",
    "prompt",
    "provider",
    "model_name",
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
    "estimation_warnings",
    "token_count_note",
]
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


def _write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def _emissions_row(index, duration, emissions):
    return {
        "timestamp": f"2026-12-16T12:0{index}:00",
        "project_name": "backend",
        "run_id": f"run-{index}",
        "experiment_id": "experiment",
        "duration": str(duration),
        "emissions": str(emissions),
        "emissions_rate": str(emissions / duration),
        "cpu_power": str(index * 2),
        "gpu_power": "0",
        "ram_power": str(index * 3),
        "cpu_energy": str(index / 1000),
        "gpu_energy": "0",
        "ram_energy": str(index / 500),
        "energy_consumed": str(index * 0.003),
        "water_consumed": str(index / 10),
        "cpu_utilization_percent": str(index * 10),
        "gpu_utilization_percent": "0",
        "ram_utilization_percent": str(index * 20),
        "ram_used_gb": str(index),
        "tracking_mode": "machine",
    }


def _conso_row(index):
    row = {
        "timestamp_utc": f"2026-12-16T12:0{index}:00Z",
        "prompt": f"prompt-{index}",
        "provider": "openai",
        "model_name": "openai/gpt-6-luna",
        "input_tokens_estimate": str(index * 2),
        "output_tokens_estimate": str(index * 3),
        "estimation_warnings": f"warning-{index}",
        "token_count_note": "estimated",
    }
    for field_index, field in enumerate(CONSO_SUM_FIELDS[2:], start=1):
        row[field] = str(index * field_index / 1000)
    return row


def _append_csv(path, fields, row):
    with path.open("a", newline="", encoding="utf-8") as file:
        csv.DictWriter(file, fieldnames=fields).writerow(row)


def test_compaction_keeps_cumulative_summary_and_latest_row(
    tmp_path, monkeypatch
):
    emissions_path = tmp_path / "emissions.csv"
    conso_path = tmp_path / "conso_agent.csv"
    emissions_rows = [
        _emissions_row(1, 10, 0.1),
        _emissions_row(2, 20, 0.2),
        _emissions_row(3, 30, 0.3),
    ]
    conso_rows = [_conso_row(index) for index in range(1, 4)]
    _write_csv(emissions_path, EMISSIONS_FIELDS, emissions_rows)
    _write_csv(conso_path, CONSO_FIELDS, conso_rows)

    compacted = compact_reports(emissions_path, conso_path)

    assert compacted == {"emissions.csv": 2, "conso_agent.csv": 2}
    emissions_result = _read_csv(emissions_path)
    conso_result = _read_csv(conso_path)
    assert len(emissions_result) == len(conso_result) == 2
    assert emissions_result[0]["run_id"] == "__SUMMARY__"
    assert emissions_result[0]["experiment_id"] == "aggregated-runs:2"
    assert float(emissions_result[0]["emissions"]) == pytest.approx(0.3)
    assert float(emissions_result[0]["duration"]) == pytest.approx(30)
    assert float(emissions_result[0]["cpu_power"]) == pytest.approx(10 / 3)
    assert emissions_result[1] == emissions_rows[-1]
    assert conso_result[0]["prompt"] == "__SUMMARY__"
    assert conso_result[0]["provider"] == ""
    assert conso_result[0]["model_name"] == ""
    assert conso_result[0]["input_tokens_estimate"] == "6"
    assert conso_result[0]["output_tokens_estimate"] == "9"
    assert conso_result[1] == conso_rows[-1]

    monkeypatch.setenv("CODECARBON_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setenv("CODECARBON_OUTPUT_FILE", emissions_path.name)
    summary = get_carbon_summary("total")
    assert summary["timestamp"] == emissions_result[0]["timestamp"]
    assert summary["emissionsKg"] == pytest.approx(0.3)
    assert summary["energyKwh"] == pytest.approx(0.009)

    next_emissions_row = _emissions_row(4, 40, 0.4)
    next_conso_row = _conso_row(4)
    _append_csv(emissions_path, EMISSIONS_FIELDS, next_emissions_row)
    _append_csv(conso_path, CONSO_FIELDS, next_conso_row)
    compact_reports(emissions_path, conso_path)

    emissions_result = _read_csv(emissions_path)
    conso_result = _read_csv(conso_path)
    assert len(emissions_result) == len(conso_result) == 2
    assert emissions_result[0]["experiment_id"] == "aggregated-runs:3"
    assert float(emissions_result[0]["emissions"]) == pytest.approx(0.6)
    assert emissions_result[1] == next_emissions_row
    assert "Cumulative summary of 3 prompts" in conso_result[0]["token_count_note"]
    assert float(conso_result[0]["energy_kwh_min"]) == pytest.approx(
        sum(float(row["energy_kwh_min"]) for row in conso_rows)
    )
    assert conso_result[1] == next_conso_row

    summary = get_carbon_summary("total")
    assert summary["emissionsKg"] == pytest.approx(0.6)
    assert summary["energyKwh"] == pytest.approx(0.018)
