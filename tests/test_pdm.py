import json

import pytest
from test_simulation import evidence, spec

from embedded_trace.common import TraceError, digest
from embedded_trace.pdm import (
    PCM,
    PDM_FIELDS,
    PDM_LABELS,
    PDM_PROFILE,
    PHASES,
    REGISTERS,
    SAMPLE_KEYS,
)
from embedded_trace.query import query, validate
from embedded_trace.report import report as render
from embedded_trace.timeline import correlate


def native_pdm(root, *, missing_irq=False):
    sample = (45, 1, 0, 0xD00DC0DE, 0x2345CFC7, 0x2345CFC7, 0xD00DC0DE, 0xD00DC0DE, 0xD00DC0DE)
    uart = (
        b""
        if missing_irq
        else ("SIM_NRF_PDM_SAMPLE" + "".join(f" {value:08X}" for value in sample) + "\r\n").encode()
    )
    path = evidence(root, qemu=False, passed=False, uart=uart)
    native = json.loads(path.read_bytes())
    plan_path = root / "plan.json"
    plan = json.loads(plan_path.read_bytes())
    fault = "pdm-short-maxcnt"
    stdout, observations = b"", []
    for index, phase in enumerate(PHASES):
        if phase == "CONFIGURED":
            stdout += b"SIM_PDM_FAULT\r\n"
        values = (0, 0, int(index == 2), 0, 0x20000104, 8 if index == 0 else 4, *sample[3:])
        raw = (f"SIM_PDM_OBS_{phase}\r\n" + "\r\n".join(map(str, values)) + "\r\n").encode()
        observations.append(
            dict(
                phase=phase,
                stdout_offset=len(stdout),
                stdout_bytes=len(raw),
                stdout_sha256=digest(raw),
                registers=dict(zip(REGISTERS, values, strict=True)),
            )
        )
        stdout += raw
    native.update(
        schema_version="embedded-sim-runner.pdm-report.v1",
        profile=PDM_PROFILE,
        fault_scenario=fault,
        **PDM_LABELS,
        virtual_time=dict(domain="renode_emulation", requested_ms=2, completed=True),
        errors=[dict(code="ASSERTION_FAILED", message="native failure")],
        assertions=dict(
            **PDM_LABELS,
            fault_scenario=fault,
            nominal_regression_passed=False,
            fault=dict(
                id=fault,
                effect_observed=None if missing_irq else True,
                status="not_evaluated" if missing_irq else "observed",
            ),
            model_observations=observations,
            samples=[] if missing_irq else [dict(zip(SAMPLE_KEYS, sample, strict=True))],
        ),
    )
    plan.update(
        schema_version="embedded-sim-runner.pdm-plan.v1",
        profile=PDM_PROFILE,
        runner_version="0.18.0",
        backend="renode",
        virtual_ms=2,
        **PDM_LABELS,
        fault_scenario=fault,
        scenario=dict(fault=dict(id=fault, phase="pre_start"), pcm=PCM),
        assertions=dict(heartbeat_prefix="SIM_NRF_PDM_SAMPLE"),
        script_sha256=digest((root / "run.resc").read_bytes()),
    )
    plan_path.write_text(json.dumps(plan))
    (root / "backend.stdout.bin").write_bytes(stdout)
    (root / "left.pcm").write_bytes(b"\xc7\xcf" * 64)
    (root / "right.pcm").write_bytes(b"\x45\x23" * 64)
    for name in ("plan.json", "backend.stdout.bin", *PCM):
        raw = (root / name).read_bytes()
        native["artifacts"].setdefault(name, dict(path=str(root / name)))
        native["artifacts"][name].update(sha256=digest(raw), bytes=len(raw))
    native["plan_sha256"] = digest(plan_path.read_bytes())
    path.write_text(json.dumps(native))
    return path


@pytest.mark.parametrize("missing_irq", (False, True))
def test_pdm_failed_verdict_and_raw_spans_survive_empty_filter(tmp_path, missing_irq):
    path = native_pdm(tmp_path / "native", missing_irq=missing_irq)
    document = correlate(spec(path))
    source = document["sources"][0]
    assert len(source["pdm_observation_spans"]) == 3
    assert len(source["pdm_sample_spans"]) == int(not missing_irq)
    assert source["pdm_fault_span"] is not None
    assert source["pdm_evidence"]["fault"]["effect_observed"] is (None if missing_irq else True)
    timeline = tmp_path / "timeline.json"
    timeline.write_text(json.dumps(document))
    path.parent.rename(tmp_path / "relocated")
    seen = query(timeline, digest(timeline.read_bytes()), contains="NO_MATCH")
    row = seen["simulation_sources"]["sim"]
    assert seen["events"] == []
    assert row["recorded_status"] == row["capture_outcome"] == "failed"
    assert row["native_assertions_reexecuted"] is False
    assert all(row[key] == source[key] for key in PDM_FIELDS)
    output = tmp_path / "report.md"
    render(timeline, digest(timeline.read_bytes()), output, contains="NO_MATCH")
    assert all(key in output.read_text(encoding="utf-8") for key in PDM_FIELDS)


@pytest.mark.parametrize("changed", ("register", "sample", "marker", "effect", "pcm"))
def test_pdm_rejects_changed_saved_evidence(tmp_path, changed):
    path = native_pdm(tmp_path / "native")
    document = correlate(spec(path))
    source = document["sources"][0]
    if changed == "register":
        source["pdm_observation_spans"][2]["byte_start"] += 1
    elif changed == "sample":
        source["pdm_sample_spans"][0]["byte_start"] += 1
    elif changed == "marker":
        source["pdm_fault_span"]["byte_start"] = 0
    elif changed == "effect":
        source["pdm_evidence"]["fault"]["effect_observed"] = False
    else:
        source["pdm_pcm"]["left.pcm"]["sha256"] = "0" * 64
    with pytest.raises(TraceError):
        validate(document)


def test_pdm_rejects_rehashed_pcm_replacement(tmp_path):
    path = native_pdm(tmp_path / "native")
    raw = bytes(128)
    (path.parent / "left.pcm").write_bytes(raw)
    native = json.loads(path.read_bytes())
    native["artifacts"]["left.pcm"]["sha256"] = digest(raw)
    path.write_text(json.dumps(native))
    with pytest.raises(TraceError, match="PDM PCM fixture"):
        correlate(spec(path))
