"""Offline nRF52840 PDM declarations and raw IRQ, PCM and DMA evidence."""

import base64
import copy
import re

from .adapters import decode_base64
from .common import MAX_SOURCE_BYTES, digest, integer, require, text

PDM_PROFILE = "nrf52840-pdm-v1"
PDM_FAULTS = ("none", "pdm-short-maxcnt", "pdm-channel-swap")
PDM_LABELS = {
    "model_coverage_complete": False,
    "physical_timing_verified": False,
    "physical_audio_verified": False,
    "pdm_semantics": "Renode_1.17_synthetic_PCM_stereo_DMA_and_END_IRQ29",
}
PDM_FIELDS = (
    *PDM_LABELS,
    "fault_scenario",
    "fault_request",
    "pdm_evidence",
    "native_errors",
    "pdm_observation_spans",
    "pdm_sample_spans",
    "pdm_fault_span",
    "pdm_pcm",
)
PHASES = ("ARMED", "CONFIGURED", "AFTER")
BUFFER_WORDS = ("guard_before", "word0", "word1", "word2", "word3", "guard_after")
REGISTERS = ("started", "stopped", "end", "mode", "sample_ptr", "sample_maxcnt", *BUFFER_WORDS)
SAMPLE_KEYS = ("irq_vector", "event_end_before", "event_end_after", *BUFFER_WORDS)
# Signed little-endian synthetic samples, repeated 64 times in the native fixture.
PCM = {
    name: {"sha256": digest(raw), "bytes": len(raw)}
    for name, raw in {"left.pcm": b"\xc7\xcf" * 64, "right.pcm": b"\x45\x23" * 64}.items()
}
SAMPLE_PREFIX = "SIM_NRF_PDM_SAMPLE"
FAULT_LINE = rb"SIM_PDM_FAULT\r?\n"
LIFECYCLE = (
    rb"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{4}\] \[INFO\] "
    rb"nrf52840-pdm: Machine (?:paused|resumed)\.\r?\n"
)
FIELD = rb"(?:" + LIFECYCLE + rb"){0,4}([0-9]{1,10})\r?\n"


def pdm_summary(report):
    require(
        report.get("schema_version") == "embedded-sim-runner.pdm-report.v1"
        and report.get("profile") == PDM_PROFILE
        and all(type(report.get(k)) is type(v) and report[k] == v for k, v in PDM_LABELS.items()),
        "invalid PDM identity/qualification",
    )
    fault, budget, evidence = (
        report.get(k) for k in ("fault_scenario", "virtual_time", "assertions")
    )
    require(type(fault) is str and fault in PDM_FAULTS, "invalid PDM fault")
    require(
        isinstance(budget, dict)
        and set(budget) == {"domain", "requested_ms", "completed"}
        and budget["domain"] == "renode_emulation"
        and type(budget["requested_ms"]) is int
        and budget["requested_ms"] == 2
        and type(budget["completed"]) is bool,
        "invalid PDM virtual budget",
    )
    require(
        isinstance(evidence, dict) or evidence is None and not report["ok"],
        "invalid PDM evidence",
    )
    if evidence is not None:
        require(
            set(evidence)
            == {
                *PDM_LABELS,
                "nominal_regression_passed",
                "fault",
                "samples",
                "model_observations",
                "fault_scenario",
            }
            and type(evidence["nominal_regression_passed"]) is bool
            and evidence["fault_scenario"] == fault
            and all(
                type(evidence[k]) is type(v) and evidence[k] == v for k, v in PDM_LABELS.items()
            ),
            "invalid PDM assertion context",
        )
        effect = evidence["fault"]
        require(
            isinstance(effect, dict) and set(effect) == {"id", "effect_observed", "status"},
            "invalid PDM effect fields",
        )
        state = effect["effect_observed"]
        require(
            effect["id"] == fault
            and (state is None or type(state) is bool)
            and effect["status"]
            == ("not_evaluated" if state is None else "observed" if state else "not_observed")
            and (fault != "none" or state is None),
            "invalid PDM effect",
        )
        samples, observations = evidence["samples"], evidence["model_observations"]
        require(isinstance(samples, list) and len(samples) <= 1, "invalid PDM samples")
        for row in samples:
            require(
                isinstance(row, dict) and set(row) == set(SAMPLE_KEYS),
                "invalid PDM sample",
            )
            for key in SAMPLE_KEYS:
                integer(row[key], key, 0, 2**32 - 1)
        require(
            isinstance(observations, list) and len(observations) in (0, 3),
            "invalid PDM observations",
        )
        for index, row in enumerate(observations):
            require(
                isinstance(row, dict)
                and set(row)
                == {"phase", "registers", "stdout_offset", "stdout_bytes", "stdout_sha256"}
                and row["phase"] == PHASES[index],
                "invalid PDM observation fields",
            )
            registers = row["registers"]
            require(
                isinstance(registers, dict) and set(registers) == set(REGISTERS),
                "invalid PDM register inventory",
            )
            for value in registers.values():
                integer(value, "PDM register", 0, 2**32 - 1)
            integer(row["stdout_offset"], "PDM offset", 0, MAX_SOURCE_BYTES)
            integer(row["stdout_bytes"], "PDM bytes", 1, 4096)
            require(
                isinstance(row["stdout_sha256"], str)
                and re.fullmatch(r"[0-9a-f]{64}", row["stdout_sha256"]),
                "invalid PDM record hash",
            )
    require(
        not report["ok"]
        or (
            fault == "none"
            and evidence["nominal_regression_passed"]
            and len(evidence["samples"]) == 1
            and len(evidence["model_observations"]) == 3
        ),
        "PDM success requires nominal native evidence",
    )
    errors = report.get("errors")
    require(isinstance(errors, list) and len(errors) <= 16, "invalid PDM errors")
    for error in errors:
        require(isinstance(error, dict) and set(error) == {"code", "message"}, "invalid PDM error")
        text(error["code"], "PDM error code", 128)
        text(error["message"], "PDM error message", 2048)
    return {
        **PDM_LABELS,
        "fault_scenario": fault,
        "fault_request": {"id": fault, "phase": None if fault == "none" else "pre_start"},
        "pdm_evidence": copy.deepcopy(evidence),
        "pdm_pcm": copy.deepcopy(PCM),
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
    line = " ".join([SAMPLE_PREFIX, *(f"{row[key]:08X}" for key in SAMPLE_KEYS)])
    return re.escape(line.encode()) + rb"\r?\n"


def pdm_spans(summary, stdout, uart):
    evidence = summary["pdm_evidence"]
    observations, samples, marker = [], [], None
    if evidence is not None:
        for row in evidence["model_observations"]:
            start = row["stdout_offset"]
            observations.append(span(stdout, start, start + row["stdout_bytes"]))
        cursor = 0
        for row in evidence["samples"]:
            match = re.compile(rb"(?m)^" + sample_pattern(row)).search(uart, cursor)
            require(match is not None, "PDM recorded sample absent from raw UART")
            samples.append(span(uart, match.start(), match.end()))
            cursor = match.end()
        if observations:
            markers = list(re.finditer(rb"(?m)^" + FAULT_LINE, stdout))
            require(
                len(markers) == (summary["fault_scenario"] != "none"),
                "PDM fault marker inventory differs",
            )
            if markers:
                marker = span(stdout, markers[0].start(), markers[0].end())
    return dict(pdm_observation_spans=observations, pdm_sample_spans=samples, pdm_fault_span=marker)


def validate_pdm_spans(source, uart):
    for name, fixture in PCM.items():
        ref = source["evidence_inputs"].get(name)
        require(
            isinstance(ref, dict)
            and ref["sha256"] == fixture["sha256"]
            and ref["size_bytes"] == fixture["bytes"],
            "PDM PCM fixture binding differs",
        )
    evidence = source["pdm_evidence"]
    observations = [] if evidence is None else evidence["model_observations"]
    samples = [] if evidence is None else evidence["samples"]

    def checked_span(value, filename, cursor, size):
        require(
            isinstance(value, dict)
            and set(value) == {"byte_start", "byte_end", "raw_base64", "sha256"},
            "invalid PDM span",
        )
        ref = source["evidence_inputs"].get(filename)
        require(isinstance(ref, dict), "missing PDM raw reference")
        start = integer(value["byte_start"], "PDM span start", cursor, ref["size_bytes"])
        end = integer(value["byte_end"], "PDM span end", start + 1, ref["size_bytes"])
        require(end - start <= size, "PDM span exceeds budget")
        raw = decode_base64(value["raw_base64"])
        require(
            len(raw) == end - start and digest(raw) == value["sha256"],
            "invalid PDM span hash/size",
        )
        return raw, start, end

    for key, rows in (("pdm_observation_spans", observations), ("pdm_sample_spans", samples)):
        require(
            isinstance(source.get(key), list) and len(source[key]) == len(rows),
            "PDM span inventory differs",
        )
    cursor = 0
    for value, row in zip(source["pdm_observation_spans"], observations, strict=True):
        raw, start, cursor = checked_span(value, "backend.stdout.bin", cursor, 4096)
        require(
            start == row["stdout_offset"]
            and len(raw) == row["stdout_bytes"]
            and digest(raw) == row["stdout_sha256"],
            "PDM observation binding differs",
        )
        match = re.fullmatch(
            rb"SIM_PDM_OBS_" + row["phase"].encode() + rb"\r?\n" + FIELD * len(REGISTERS), raw
        )
        require(
            match is not None
            and list(map(int, match.groups())) == [row["registers"][key] for key in REGISTERS],
            "PDM model bytes differ from recorded fields",
        )

    require("pdm_fault_span" in source, "missing PDM fault span field")
    marker = source["pdm_fault_span"]
    if observations and source["fault_scenario"] != "none":
        spans = source["pdm_observation_spans"]
        raw, _, end = checked_span(marker, "backend.stdout.bin", spans[0]["byte_end"], 32)
        require(
            re.fullmatch(FAULT_LINE, raw) is not None and end <= spans[1]["byte_start"],
            "invalid PDM fault marker/order",
        )
    else:
        require(marker is None, "unexpected PDM fault span")

    cursor = 0
    for value, row in zip(source["pdm_sample_spans"], samples, strict=True):
        raw, start, cursor = checked_span(value, "uart.bin", cursor, 256)
        require(
            re.fullmatch(sample_pattern(row), raw) is not None
            and (start == 0 or uart[start - 1 : start] == b"\n")
            and uart[start:cursor] == raw,
            "PDM sample bytes differ from UART or recorded fields",
        )
