"""Offline nRF52840 CLOCK declarations and raw IRQ/register evidence."""

import base64
import copy
import re

from .adapters import decode_base64
from .common import MAX_SOURCE_BYTES, digest, integer, require, text

CLOCK_PROFILE = "nrf52840-clock-v1"
CLOCK_FAULTS = ("none", "clock-lf-event-missing", "clock-lf-irq-mask")
CLOCK_LABELS = {
    "model_coverage_complete": False,
    "physical_timing_verified": False,
    "physical_clock_verified": False,
    "clock_semantics": "Renode_1.17_CLOCK_tasks_events_status_and_IRQ0",
}
CLOCK_FIELDS = (
    *CLOCK_LABELS,
    "fault_scenario",
    "fault_request",
    "clock_evidence",
    "native_errors",
    "clock_observation_spans",
    "clock_sample_spans",
    "clock_fault_span",
)
PHASES = ("ARMED", "STARTED", "PRE_SERVICE", "POST_SERVICE", "STOPPED")
REGISTERS = ("hf_event", "lf_event", "hf_status", "lf_status", "interrupt_mask")
SAMPLE_KEYS = ("source", "event_before", "event_after", "interrupt_mask", "irq_vector")
SAMPLE_PREFIX = "SIM_NRF_CLOCK_SAMPLE"
FAULT_LINE = rb"SIM_CLOCK_FAULT\r?\n"
LIFECYCLE = (
    rb"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{4}\] \[INFO\] "
    rb"nrf52840-clock: Machine (?:paused|resumed)\.\r?\n"
)
FIELD = rb"(?:" + LIFECYCLE + rb"){0,4}([0-9]{1,10})\r?\n"


def clock_summary(report):
    require(
        report.get("schema_version") == "embedded-sim-runner.clock-report.v1"
        and report.get("profile") == CLOCK_PROFILE
        and all(type(report.get(k)) is type(v) and report[k] == v for k, v in CLOCK_LABELS.items()),
        "invalid CLOCK identity/qualification",
    )
    fault, clock, evidence = (
        report.get(k) for k in ("fault_scenario", "virtual_time", "assertions")
    )
    require(type(fault) is str and fault in CLOCK_FAULTS, "invalid CLOCK fault")
    require(
        isinstance(clock, dict)
        and set(clock) == {"domain", "requested_ms", "completed"}
        and clock["domain"] == "renode_emulation"
        and type(clock["requested_ms"]) is int
        and clock["requested_ms"] == 40
        and type(clock["completed"]) is bool,
        "invalid CLOCK virtual budget",
    )
    require(
        isinstance(evidence, dict) or evidence is None and not report["ok"],
        "invalid CLOCK evidence",
    )
    if evidence is not None:
        require(
            set(evidence)
            == {
                *CLOCK_LABELS,
                "nominal_regression_passed",
                "fault",
                "samples",
                "model_observations",
                "fault_scenario",
            }
            and type(evidence["nominal_regression_passed"]) is bool
            and evidence["fault_scenario"] == fault
            and all(
                type(evidence[k]) is type(v) and evidence[k] == v for k, v in CLOCK_LABELS.items()
            ),
            "invalid CLOCK assertion context",
        )
        effect = evidence["fault"]
        require(
            isinstance(effect, dict) and set(effect) == {"id", "effect_observed", "status"},
            "invalid CLOCK effect fields",
        )
        state = effect["effect_observed"]
        require(
            effect["id"] == fault
            and (state is None or type(state) is bool)
            and effect["status"]
            == ("not_evaluated" if state is None else "observed" if state else "not_observed")
            and (fault != "none" or state is None),
            "invalid CLOCK effect",
        )
        samples, observations = evidence["samples"], evidence["model_observations"]
        require(isinstance(samples, list) and len(samples) <= 2, "invalid CLOCK samples")
        for row in samples:
            require(
                isinstance(row, dict)
                and set(row) == set(SAMPLE_KEYS)
                and row["source"] in ("H", "L"),
                "invalid CLOCK sample",
            )
            for key in SAMPLE_KEYS[1:]:
                integer(row[key], key, 0, 2**32 - 1)
        require(
            isinstance(observations, list) and len(observations) in (0, 5),
            "invalid CLOCK observations",
        )
        for index, row in enumerate(observations):
            require(
                isinstance(row, dict)
                and set(row)
                == {"phase", "registers", "stdout_offset", "stdout_bytes", "stdout_sha256"}
                and row["phase"] == PHASES[index],
                "invalid CLOCK observation fields",
            )
            registers = row["registers"]
            require(
                isinstance(registers, dict) and set(registers) == set(REGISTERS),
                "invalid CLOCK register inventory",
            )
            for value in registers.values():
                integer(value, "CLOCK register", 0, 2**32 - 1)
            integer(row["stdout_offset"], "CLOCK offset", 0, MAX_SOURCE_BYTES)
            integer(row["stdout_bytes"], "CLOCK bytes", 1, 4096)
            require(
                isinstance(row["stdout_sha256"], str)
                and re.fullmatch(r"[0-9a-f]{64}", row["stdout_sha256"]),
                "invalid CLOCK record hash",
            )
    errors = report.get("errors")
    require(isinstance(errors, list) and len(errors) <= 16, "invalid CLOCK errors")
    for error in errors:
        require(
            isinstance(error, dict) and set(error) == {"code", "message"}, "invalid CLOCK error"
        )
        text(error["code"], "CLOCK error code", 128)
        text(error["message"], "CLOCK error message", 2048)
    return {
        **CLOCK_LABELS,
        "fault_scenario": fault,
        "fault_request": {"id": fault, "phase": None if fault == "none" else "PRE_SERVICE"},
        "clock_evidence": copy.deepcopy(evidence),
        "native_errors": copy.deepcopy(errors),
    }


def span(data, start, end):
    raw = data[start:end]
    return dict(
        byte_start=start,
        byte_end=end,
        raw_base64=base64.b64encode(raw).decode("ascii"),
        sha256=digest(raw),
    )


def sample_pattern(row):
    line = (
        f"{SAMPLE_PREFIX} {row['source']} E={row['event_before']:08X} A={row['event_after']:08X}"
        f" M={row['interrupt_mask']:08X} V={row['irq_vector']:08X}"
    )
    return re.escape(line.encode()) + rb"\r?\n"


def clock_spans(summary, stdout, uart):
    evidence = summary["clock_evidence"]
    observations, samples, marker = [], [], None
    if evidence is not None:
        for row in evidence["model_observations"]:
            start = row["stdout_offset"]
            observations.append(span(stdout, start, start + row["stdout_bytes"]))
        cursor = 0
        for row in evidence["samples"]:
            match = re.compile(rb"(?m)^" + sample_pattern(row)).search(uart, cursor)
            require(match is not None, "CLOCK recorded sample absent from raw UART")
            samples.append(span(uart, match.start(), match.end()))
            cursor = match.end()
        if observations:
            markers = list(re.finditer(rb"(?m)^" + FAULT_LINE, stdout))
            require(
                len(markers) == (summary["fault_scenario"] != "none"),
                "CLOCK fault marker inventory differs",
            )
            if markers:
                marker = span(stdout, markers[0].start(), markers[0].end())
    return dict(
        clock_observation_spans=observations, clock_sample_spans=samples, clock_fault_span=marker
    )


def validate_clock_spans(source, uart):
    evidence = source["clock_evidence"]
    observations = [] if evidence is None else evidence["model_observations"]
    samples = [] if evidence is None else evidence["samples"]

    def checked_span(value, filename, cursor, size):
        require(
            isinstance(value, dict)
            and set(value) == {"byte_start", "byte_end", "raw_base64", "sha256"},
            "invalid CLOCK span",
        )
        ref = source["evidence_inputs"].get(filename)
        require(isinstance(ref, dict), "missing CLOCK raw reference")
        start = integer(value["byte_start"], "CLOCK span start", cursor, ref["size_bytes"])
        end = integer(value["byte_end"], "CLOCK span end", start + 1, ref["size_bytes"])
        require(end - start <= size, "CLOCK span exceeds budget")
        raw = decode_base64(value["raw_base64"])
        require(
            len(raw) == end - start and digest(raw) == value["sha256"],
            "invalid CLOCK span hash/size",
        )
        return raw, start, end

    for key, rows in (("clock_observation_spans", observations), ("clock_sample_spans", samples)):
        require(
            isinstance(source.get(key), list) and len(source[key]) == len(rows),
            "CLOCK span inventory differs",
        )
    cursor = 0
    for value, row in zip(source["clock_observation_spans"], observations, strict=True):
        raw, start, cursor = checked_span(value, "backend.stdout.bin", cursor, 4096)
        require(
            start == row["stdout_offset"]
            and len(raw) == row["stdout_bytes"]
            and digest(raw) == row["stdout_sha256"],
            "CLOCK observation binding differs",
        )
        match = re.fullmatch(
            rb"SIM_CLOCK_OBS_" + row["phase"].encode() + rb"\r?\n" + FIELD * 5, raw
        )
        require(
            match is not None
            and list(map(int, match.groups())) == [row["registers"][key] for key in REGISTERS],
            "CLOCK model bytes differ from recorded fields",
        )

    require("clock_fault_span" in source, "missing CLOCK fault span field")
    marker = source["clock_fault_span"]
    if observations and source["fault_scenario"] != "none":
        spans = source["clock_observation_spans"]
        raw, _, end = checked_span(marker, "backend.stdout.bin", spans[1]["byte_end"], 32)
        require(
            re.fullmatch(FAULT_LINE, raw) is not None and end <= spans[2]["byte_start"],
            "invalid CLOCK fault marker/order",
        )
    else:
        require(marker is None, "unexpected CLOCK fault span")

    cursor = 0
    for value, row in zip(source["clock_sample_spans"], samples, strict=True):
        raw, start, cursor = checked_span(value, "uart.bin", cursor, 256)
        require(
            re.fullmatch(sample_pattern(row), raw) is not None
            and (start == 0 or uart[start - 1 : start] == b"\n")
            and uart[start:cursor] == raw,
            "CLOCK sample bytes differ from UART or recorded fields",
        )
