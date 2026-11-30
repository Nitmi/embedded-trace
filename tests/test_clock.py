import json

import pytest
from test_simulation import evidence, spec

from embedded_trace.clock_simulation import CLOCK_FIELDS, CLOCK_LABELS, CLOCK_PROFILE, PHASES
from embedded_trace.common import TraceError, digest
from embedded_trace.query import query, validate
from embedded_trace.report import report as render
from embedded_trace.timeline import correlate


def native_clock(root):
    uart = b"SIM_NRF_CLOCK_SAMPLE H E=00000001 A=00000000 M=00000001 V=00000010\r\n"
    path = evidence(root, qemu=False, passed=False, uart=uart)
    native = json.loads(path.read_bytes())
    plan_path = root / "plan.json"
    plan = json.loads(plan_path.read_bytes())
    fault = "clock-lf-irq-mask"
    stdout, observations = b"", []
    for phase in PHASES:
        if phase == "PRE_SERVICE":
            stdout += b"SIM_CLOCK_FAULT\r\n"
        raw = f"SIM_CLOCK_OBS_{phase}\r\n0\r\n1\r\n65537\r\n65537\r\n1\r\n".encode()
        observations.append(
            dict(
                phase=phase,
                stdout_offset=len(stdout),
                stdout_bytes=len(raw),
                stdout_sha256=digest(raw),
                registers=dict(
                    hf_event=0, lf_event=1, hf_status=65537, lf_status=65537, interrupt_mask=1
                ),
            )
        )
        stdout += raw
    native.update(
        schema_version="embedded-sim-runner.clock-report.v1",
        profile=CLOCK_PROFILE,
        fault_scenario=fault,
        **CLOCK_LABELS,
        virtual_time=dict(domain="renode_emulation", requested_ms=40, completed=True),
        errors=[dict(code="ASSERTION_FAILED", message="native failure")],
        assertions=dict(
            **CLOCK_LABELS,
            fault_scenario=fault,
            nominal_regression_passed=False,
            fault=dict(id=fault, effect_observed=True, status="observed"),
            model_observations=observations,
            samples=[
                dict(source="H", event_before=1, event_after=0, interrupt_mask=1, irq_vector=16)
            ],
        ),
    )
    plan.update(
        schema_version="embedded-sim-runner.clock-plan.v1",
        profile=CLOCK_PROFILE,
        runner_version="0.17.0",
        backend="renode",
        virtual_ms=40,
        **CLOCK_LABELS,
        fault_scenario=fault,
        scenario=dict(fault=dict(id=fault, phase="PRE_SERVICE")),
        assertions=dict(heartbeat_prefix="SIM_NRF_CLOCK_SAMPLE"),
        script_sha256=digest((root / "run.resc").read_bytes()),
    )
    plan_path.write_text(json.dumps(plan))
    (root / "backend.stdout.bin").write_bytes(stdout)
    for name in ("plan.json", "backend.stdout.bin"):
        raw = (root / name).read_bytes()
        native["artifacts"][name].update(sha256=digest(raw), bytes=len(raw))
    native["plan_sha256"] = digest(plan_path.read_bytes())
    path.write_text(json.dumps(native))
    return path


def test_clock_failed_verdict_survives_empty_filter_and_moved_input(tmp_path):
    path = native_clock(tmp_path / "native")
    document = correlate(spec(path))
    source = document["sources"][0]
    assert len(source["clock_observation_spans"]) == 5
    assert len(source["clock_sample_spans"]) == 1
    assert source["clock_fault_span"] is not None
    timeline = tmp_path / "timeline.json"
    timeline.write_text(json.dumps(document))
    path.parent.rename(tmp_path / "relocated")
    seen = query(timeline, digest(timeline.read_bytes()), contains="NO_MATCH")
    row = seen["simulation_sources"]["sim"]
    assert row["recorded_status"] == "failed"
    assert row["capture_outcome"] == "failed"
    assert row["native_assertions_reexecuted"] is False
    assert all(row[k] == source[k] for k in CLOCK_FIELDS)
    output = tmp_path / "report.md"
    render(timeline, digest(timeline.read_bytes()), output, contains="NO_MATCH")
    assert all(k in output.read_text() for k in CLOCK_FIELDS)


@pytest.mark.parametrize("changed", ("register", "sample", "marker", "effect"))
def test_clock_rejects_changed_saved_evidence(tmp_path, changed):
    report = native_clock(tmp_path / "native")
    document = correlate(spec(report))
    source = document["sources"][0]
    if changed == "register":
        source["clock_observation_spans"][2]["byte_start"] += 1
    if changed == "sample":
        source["clock_sample_spans"][0]["byte_start"] += 1
    if changed == "marker":
        source["clock_fault_span"]["byte_start"] = 0
    if changed == "effect":
        source["clock_evidence"]["fault"]["effect_observed"] = False
    with pytest.raises(TraceError):
        validate(document)
