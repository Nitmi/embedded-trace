"""Offline sim-runner evidence adapter. Never load/execute the simulator package."""

from __future__ import annotations

import base64
import copy
import json
import re
from decimal import Decimal
from pathlib import Path

from .adapters import decode_base64
from .clock import observed, unix_ns
from .clock_simulation import (
    CLOCK_LABELS,
    CLOCK_PROFILE,
    SAMPLE_PREFIX,
    clock_spans,
    clock_summary,
    validate_clock_spans,
)
from .common import (
    MAX_FLASH_SOURCE_BYTES,
    MAX_RECORD_BYTES,
    MAX_SOURCE_BYTES,
    digest,
    integer,
    parse_json,
    read_file,
    require,
    text,
)
from .ecb import ECB_LABELS, ECB_PROFILE, ecb_spans, ecb_summary, validate_ecb_spans
from .egu import EGU_LABELS, EGU_PROFILE, egu_spans, egu_summary, validate_egu_spans
from .framing import Framer
from .gpiote import (
    GPIOTE_LABELS,
    GPIOTE_PROFILE,
    gpiote_spans,
    gpiote_summary,
    validate_gpiote_spans,
)
from .pdm import (
    PCM as PDM_PCM,
)
from .pdm import (
    PDM_LABELS,
    PDM_PROFILE,
    pdm_spans,
    pdm_summary,
    validate_pdm_spans,
)
from .pdm import (
    SAMPLE_PREFIX as PDM_SAMPLE_PREFIX,
)
from .ppi import PPI_LABELS, PPI_PROFILE, ppi_spans, ppi_summary, validate_ppi_spans
from .rtc import RTC_LABELS, RTC_PROFILE, rtc_spans, rtc_summary, validate_rtc_spans
from .uarte_dma import UARTE_LABELS, UARTE_PROFILE, uarte_spans, uarte_summary, validate_uarte_spans

FORMAT = "sim-runner-report"
SENSOR_PROFILE = "nrf52840-i2c-sensor-v1"
SPI_PROFILE = "nrf52840-spi-sensor-v1"
WATCHDOG_PROFILE = "nrf52840-watchdog-v1"
WATCHDOG_LABELS = {
    "model_coverage_complete": False,
    "physical_timing_verified": False,
    "physical_reset_verified": False,
    "low_power_behavior_verified": False,
    "watchdog_semantics": "Renode_1.17_running_state_dual_RR_magic_and_RequestReset",
    "fault_semantics": "fixed_model_timer_stop_or_LimitTimer_disable_not_physical_fault",
    "reset_evidence_semantics": "raw_watchdog_log_plus_guest_reboot_and_paused_snapshots",
    "timer_observation_semantics": "guest_250kHz_TIMER0_IRQ_capture_not_host_time",
}
WATCHDOG_FIELDS = (
    *WATCHDOG_LABELS,
    "fault_scenario",
    "fault_request",
    "watchdog_evidence",
    "watchdog_observation_spans",
    "watchdog_reset_spans",
    "watchdog_sample_spans",
    "native_errors",
)
SENSOR_PROFILES = (SENSOR_PROFILE, SPI_PROFILE)
SENSOR_LABELS = {
    "model_coverage_complete": False,
    "physical_timing_verified": False,
    "sensor_accuracy_verified": False,
    "i2c_electrical_behavior_verified": False,
    "sensor_observation_semantics": "paused_model_property_and_register_snapshot_not_measurement",
    "sensor_sample_semantics": "guest_TWI0_register0_signed_byte_not_calibrated_temperature",
    "timer_observation_semantics": "guest_250kHz_TIMER0_IRQ_capture_not_host_time",
}
SENSOR_FIELDS = (
    *SENSOR_LABELS,
    "fault_scenario",
    "fault_request",
    "sensor_evidence",
    "sensor_observation_spans",
    "native_errors",
)
SPI_LABELS = {
    "model_coverage_complete": False,
    "physical_timing_verified": False,
    "sensor_accuracy_verified": False,
    "spi_electrical_behavior_verified": False,
    "sensor_observation_semantics": "paused_LM74_property_SPI_enable_and_TIMER0_snapshot",
    "sensor_sample_semantics": "guest_SPI_two_byte_word_and_signed_Q4_not_calibrated_temperature",
    "frame_slip_semantics": "one_monitor_Transmit_consumes_model_byte_not_wire_fault",
    "timer_observation_semantics": "guest_250kHz_TIMER0_IRQ_capture_not_host_time",
}
SPI_FIELDS = (
    *SPI_LABELS,
    "fault_scenario",
    "fault_request",
    "sensor_evidence",
    "sensor_observation_spans",
    "spi_frame_slip_span",
    "native_errors",
)
WASM_PROFILE = "esp32c3-wasm-flash-v1"
WASM_COMPONENTS = {
    "component/" + n for n in ("esp_emu.js", "esp_emu_bg.wasm", "package.json", "LICENSE")
}
WASM_LIMITS = [
    "experimental_binary_only_core_not_independently_source_verified",
    "uart_api_returns_strings_original_uart_byte_fidelity_not_established",
    "embedded_rom_and_efuse_defaults_not_independently_dumped",
    "cycle_counter_and_cycles_per_us_are_model_claims_not_measured_timing",
    "no_radio_network_electrical_or_complete_chip_coverage",
]
WASM_FIELDS = (
    "backend",
    "backend_version",
    "runtime_archive_sha256",
    "virtual_time",
    "uart_timestamps_available",
    "uart_representation",
    "raw_uart_bytes_verified",
    "model_coverage_complete",
    "physical_timing_verified",
    "security_features_verified",
    "initial_state",
    "model_limits",
    "runtime_observation",
    "native_errors",
    "native_assertions",
)
FLASH_PROFILE = "esp32c3-idf-flash-v1"
S3_PROFILE = "esp32s3-idf-flash-v1"
FLASH_PROFILES = (FLASH_PROFILE, S3_PROFILE)
S3_FIELDS = (
    "backend",
    "backend_version",
    "runtime_archive_sha256",
    "virtual_time",
    "app_core_markers",
)
GPIO_PROFILE = "nrf52840-gpio-timer-v1"
FAULT_PROFILE = "nrf52840-gpio-timer-fault-v1"
FAULTS = ("none", "gpio-stuck-low", "gpio-stuck-high", "timer-stop", "timer-irq-mask")
FAULT_SCOPE = "fixed_paused_model_input_not_physical_fault_or_root_cause_proof"
FAULT_FIELDS = ("fault_scenario", "fault_scope", "fault_request", "fault_evidence", "native_errors")
GPIO_LABELS = {
    "gpio_observation_semantics": "paused_model_register_snapshot_not_electrical_waveform",
    "timer_observation_semantics": "guest_reported_250kHz_capture_in_TIMER0_IRQ_not_host_time",
}
GPIO_FIELDS = (
    "model_coverage_complete",
    "physical_timing_verified",
    *GPIO_LABELS,
    "gpio_evidence",
    "gpio_observation_spans",
)
OUTCOMES = {
    "passed": "succeeded",
    "passed_with_model_limits": "succeeded_with_model_limits",
    "failed": "failed",
}
BOUNDARIES = {
    "execution_kind": "simulation",
    "hardware_access": False,
    "physical_board_verified": False,
    "physical_firmware_identity_verified": False,
}


def wasm_summary(report: dict) -> dict:
    """Keep native declarations, including unknown outcomes; never rerun firmware policy."""
    require(
        report.get("schema_version") == "embedded-sim-runner.esp-wasm-report.v1"
        and report.get("backend") == "espressif-esp-emulator-wasm"
        and report.get("backend_version") == "0.50.0"
        and report.get("status") in ("failed", "passed_with_model_limits")
        and report.get("model_limits") == WASM_LIMITS
        and report.get("initial_state")
        == "fresh_instance_private_flash_builtin_rom_and_opaque_default_efuse"
        and report.get("uart_representation") == "ascii_subset_of_wasm_strings_encoded_utf8"
        and all(
            report.get(k) is False
            for k in (
                "uart_timestamps_available",
                "raw_uart_bytes_verified",
                "model_coverage_complete",
                "physical_timing_verified",
                "security_features_verified",
            )
        ),
        "invalid WASM identity/qualification/representation",
    )
    clock = report.get("virtual_time")
    require(
        isinstance(clock, dict)
        and set(clock) == {"domain", "elapsed_ns", "budget_enforced"}
        and clock["domain"] == "esp_emulator_unmeasured_device_clock"
        and clock["elapsed_ns"] is None
        and clock["budget_enforced"] is False,
        "invalid WASM unmeasured clock",
    )
    require(
        re.fullmatch(
            r"[0-9a-f]{64}", text(report.get("runtime_archive_sha256"), "WASM archive hash", 64)
        )
        is not None,
        "invalid WASM archive hash",
    )
    seen = report.get("runtime_observation")
    require(seen is None or isinstance(seen, dict), "invalid WASM observation")
    if seen is not None:
        require(
            set(seen)
            == {
                "schema_version",
                "node_version",
                "chip",
                "harts",
                "xtensa",
                "batches",
                "requested_instruction_upper_bound",
                "cycle_counter",
                "cycles_per_us_claim",
                "stop_reason",
                "uart_utf8_bytes",
                "uart_representation",
                "restart_performed",
                "physical_bridges",
            },
            "invalid WASM host fields",
        )
        require(
            seen["schema_version"] == "embedded-sim-runner.esp-wasm-host.v1"
            and seen["node_version"] == "24.15.0"
            and seen["chip"] == "esp32c3"
            and type(seen["harts"]) is int
            and seen["harts"] == 1
            and seen["xtensa"] is False
            and seen["restart_performed"] is False
            and seen["physical_bridges"] == []
            and seen["stop_reason"] in ("guest_restart_requested", "instruction_budget")
            and seen["uart_representation"] == report["uart_representation"],
            "invalid WASM host identity/stop/bridge declaration",
        )
        batches = integer(seen["batches"], "WASM batches", 1, 10000)
        require(
            integer(seen["requested_instruction_upper_bound"], "requested instruction bound")
            == batches * 10000,
            "invalid WASM instruction upper bound",
        )
        require(
            re.fullmatch(r"[0-9]{1,20}", text(seen["cycle_counter"], "model counter", 20))
            is not None,
            "invalid WASM model counter",
        )
        require(
            type(seen["cycles_per_us_claim"]) is int and seen["cycles_per_us_claim"] == 160,
            "invalid WASM model clock claim",
        )
        integer(seen["uart_utf8_bytes"], "encoded UART bytes", 0, MAX_SOURCE_BYTES)
    assertions, errors = report.get("assertions"), report.get("errors")
    require(assertions is None or isinstance(assertions, dict), "invalid WASM assertions")
    require(isinstance(errors, list) and len(errors) <= 16, "invalid WASM errors")
    for error in errors:
        require(isinstance(error, dict) and set(error) == {"code", "message"}, "invalid WASM error")
        text(error["code"], "error code", 128)
        text(error["message"], "error message", 2048)
    require(
        not report["ok"] or (seen is not None and assertions is not None),
        "passing WASM lacks native declarations",
    )
    return {
        k: copy.deepcopy(report[k])
        for k in WASM_FIELDS
        if k not in ("native_errors", "native_assertions")
    } | {"native_errors": copy.deepcopy(errors), "native_assertions": copy.deepcopy(assertions)}


def wasm_binding(report, plan, loaded, source):
    summary = wasm_summary(report)
    runtime, model = (parse_json(loaded[n]) for n in ("runtime-lock.json", "model.json"))
    require(
        plan.get("backend") == runtime.get("backend") == model.get("backend") == summary["backend"]
        and plan.get("backend_version")
        == runtime.get("version")
        == model.get("version")
        == summary["backend_version"]
        and runtime.get("schema_version") == "embedded-sim-runner.esp-wasm-runtime.v1"
        and runtime.get("archive_sha256")
        == model.get("archive_sha256")
        == summary["runtime_archive_sha256"]
        and runtime.get("files") == model.get("files")
        and runtime.get("node", {}).get("version") == model.get("node_version") == "24.15.0"
        and plan.get("initial_state") == summary["initial_state"]
        and plan.get("physical_bridges") == []
        and plan.get("retries") == 0
        and digest(loaded["runner.mjs"]) == plan.get("host_script_sha256")
        and len(loaded["flash-input.bin"]) == 4 * 1024 * 1024,
        "WASM runtime/model/initial-state binding differs",
    )
    files = runtime.get("files")
    require(isinstance(files, dict), "invalid WASM runtime files")
    for name in WASM_COMPONENTS:
        require(
            digest(loaded[name]) == files.get("www/pkg/" + name.split("/")[1]),
            "WASM saved component binding differs",
        )
    budget = integer(plan.get("instruction_budget"), "instruction budget", 10000, 100000000)
    require(budget % 10000 == 0, "invalid WASM instruction budget")
    seen = summary["runtime_observation"]
    if seen is not None:
        uart = loaded.get("uart.bin", b"")
        require(
            uart.isascii()
            and len(uart) == seen["uart_utf8_bytes"]
            and seen["requested_instruction_upper_bound"] <= budget
            and (
                seen["stop_reason"] != "instruction_budget"
                or seen["requested_instruction_upper_bound"] == budget
            )
            and json.dumps(parse_json(loaded.get("backend.stdout.bin", b"")), sort_keys=True)
            == json.dumps(seen, sort_keys=True),
            "WASM saved host summary/encoded UART differs",
        )
    source.update(summary)
    source["warnings"].update(model_coverage_incomplete=1, uart_byte_fidelity_unverified=1)


def model_limits(report: dict) -> dict:
    """Retain bounded native declarations, without rerunning firmware assertions."""
    require(
        report.get("model_coverage_complete") is False
        and report.get("security_features_verified") is False,
        "invalid Flash coverage claim",
    )
    assertions = report.get("assertions")
    diagnostics = assertions.get("model_diagnostics") if isinstance(assertions, dict) else []
    require(isinstance(diagnostics, list) and len(diagnostics) <= 6, "invalid model diagnostics")
    seen = set()
    for row in diagnostics:
        require(
            isinstance(row, dict) and set(row) == {"message", "count", "meaning"},
            "invalid model diagnostic",
        )
        message = text(row["message"], "diagnostic message", 256)
        text(row["meaning"], "diagnostic meaning", 256)
        integer(row["count"], "diagnostic count", 1, 256)
        require(message and message not in seen, "duplicate/empty model diagnostic")
        seen.add(message)
    if report["ok"]:
        require(
            (report["status"] == "passed_with_model_limits") is bool(diagnostics),
            "model diagnostic verdict mismatch",
        )
    return {
        "model_diagnostics": diagnostics,
        "model_coverage_complete": False,
        "security_features_verified": False,
    }


def gpio_summary(report: dict) -> dict:
    """Check bounded saved declarations, without evaluating the native test policy."""
    require(
        report.get("model_coverage_complete") is False
        and report.get("physical_timing_verified") is False
        and all(report.get(k) == v for k, v in GPIO_LABELS.items()),
        "invalid GPIO coverage or observation semantics",
    )
    fault = report.get("profile") == FAULT_PROFILE
    assertions = report.get("assertions")
    require(assertions is None or isinstance(assertions, dict), "invalid GPIO assertions")
    require(not report["ok"] or isinstance(assertions, dict), "passing GPIO lacks assertions")
    evidence = {"samples": None, "model_observations": None}
    if assertions is not None:
        for key, maximum, fields in (
            (
                "samples",
                64,
                ("sequence", "input", "output", "loopback", "timer_ticks", "irq_vector"),
            ),
            (
                "model_observations",
                16,
                ("phase", "requested_virtual_ms", "out_register", "in_register")
                + (("timer_counter", "interrupt_enable") if fault else ()),
            ),
        ):
            rows = assertions.get(key)
            if fault:
                maximum = 16 if key == "samples" else 4
            require(isinstance(rows, list) and len(rows) <= maximum, "invalid GPIO evidence rows")
            for row in rows:
                require(
                    isinstance(row, dict) and set(row) == set(fields),
                    "invalid GPIO evidence fields",
                )
                for field in fields:
                    integer(
                        row[field],
                        field,
                        0,
                        1 if field in ("input", "output", "loopback") else 2**32 - 1,
                    )
            evidence[key] = [dict(row) for row in rows]
        if fault:
            require(
                [row["phase"] for row in evidence["model_observations"]] in ([], [0, 1, 2, 3]),
                "invalid fault model observation inventory/order",
            )
    result = {
        "model_coverage_complete": False,
        "physical_timing_verified": False,
        **GPIO_LABELS,
        "gpio_evidence": evidence,
    }
    if fault:
        result.update(fault_summary(report))
    return result


def fault_summary(report: dict) -> dict:
    """Preserve native analysis, including unknown effects, without rerunning policy."""
    scenario = report.get("fault_scenario")
    require(
        scenario in FAULTS and report.get("fault_scope") == FAULT_SCOPE, "invalid fault identity"
    )
    assertions = report.get("assertions")
    if assertions is not None:
        require(
            type(assertions.get("nominal_regression_passed")) is bool, "invalid nominal verdict"
        )
        failure = assertions.get("nominal_failure")
        require(failure is None or isinstance(failure, str), "invalid nominal failure")
        if failure is not None:
            text(failure, "nominal failure", 2048)
        effect = assertions.get("fault")
        require(
            isinstance(effect, dict)
            and set(effect) == {"id", "effect_observed", "status"}
            and effect["id"] == scenario
            and (effect["effect_observed"] is None or type(effect["effect_observed"]) is bool)
            and effect["status"] in ("not_evaluated", "not_requested", "observed", "not_observed"),
            "invalid native fault effect",
        )
        for key in (
            "ready_matches",
            "build_matches",
            "model_timer_nominal",
            "sample_summary_truncated",
        ):
            if key in assertions:
                require(type(assertions[key]) is bool, "invalid fault boolean declaration")
        if "sample_lines_seen" in assertions:
            integer(assertions["sample_lines_seen"], "sample lines", 0, MAX_SOURCE_BYTES)
    errors = report.get("errors")
    require(isinstance(errors, list) and len(errors) <= 16, "invalid native fault errors")
    for error in errors:
        require(
            isinstance(error, dict) and set(error) == {"code", "message"}, "invalid fault error"
        )
        text(error["code"], "native error code", 128)
        text(error["message"], "native error message", 2048)
    clock = report.get("virtual_time")
    require(
        isinstance(clock, dict)
        and set(clock) == {"domain", "requested_ms", "completed"}
        and clock["domain"] == "renode_emulation"
        and type(clock["requested_ms"]) is int
        and clock["requested_ms"] == 82
        and type(clock["completed"]) is bool,
        "invalid fault virtual time declaration",
    )
    return {
        "fault_scenario": scenario,
        "fault_scope": FAULT_SCOPE,
        "fault_request": {
            "id": scenario,
            "requested_virtual_ms": None if scenario == "none" else 22,
        },
        "fault_evidence": copy.deepcopy(assertions),
        "native_errors": copy.deepcopy(errors),
    }


def s3_summary(report: dict) -> dict:
    """Retain bounded native declarations; CPU/readiness policy remains native."""
    require(
        report.get("schema_version") == "embedded-sim-runner.qemu-s3-flash-report.v1"
        and report.get("backend") == "espressif-qemu-xtensa",
        "invalid S3 backend identity",
    )
    text(report.get("backend_version"), "S3 backend version", 64)
    archive = text(report.get("runtime_archive_sha256"), "S3 archive hash", 64)
    require(re.fullmatch(r"[0-9a-f]{64}", archive) is not None, "invalid S3 archive hash")
    clock = report.get("virtual_time")
    require(
        isinstance(clock, dict)
        and set(clock) == {"domain", "elapsed_ns", "budget_enforced"}
        and clock["domain"] == "qemu_device_clock_unmeasured"
        and clock["elapsed_ns"] is None
        and clock["budget_enforced"] is False,
        "invalid S3 unmeasured clock declaration",
    )
    assertions = report.get("assertions")
    require(assertions is None or isinstance(assertions, dict), "invalid S3 assertions")
    require(not report["ok"] or isinstance(assertions, dict), "passing S3 assertions missing")
    cores = None if assertions is None else assertions.get("app_core_markers")
    require(
        assertions is None or (isinstance(cores, list) and len(cores) <= 2),
        "invalid S3 core marker declarations",
    )
    if cores is not None:
        for core in cores:
            integer(core, "S3 app core marker", 0, 1)
    return {key: copy.deepcopy(report[key]) for key in S3_FIELDS if key != "app_core_markers"} | {
        "app_core_markers": None if cores is None else list(cores)
    }


def gpio_pattern(phase: int, fault=False):
    if fault:
        return (
            rb"(?m)^SIM_FAULT_OBS_"
            + str(phase).encode("ascii")
            + rb"\r?\n([0-9]{1,10})\r?\n([0-9]{1,10})\r?\n([0-9]{1,10})\r?\n([0-9]{1,10})\r?\n"
        )
    return (
        rb"(?m)^SIM_GPIO_OBS_"
        + str(phase).encode("ascii")
        + rb"\r?\n([0-9]{1,10})\r?\n([0-9]{1,10})\r?$"
    )


def gpio_spans(summary: dict, stdout: bytes) -> list:
    spans = []
    fault = "fault_scenario" in summary
    fields = ("out_register", "in_register") + (
        ("timer_counter", "interrupt_enable") if fault else ()
    )
    for row in summary["gpio_evidence"]["model_observations"] or []:
        matches = list(re.finditer(gpio_pattern(row["phase"], fault), stdout))
        require(len(matches) == 1, "GPIO model observation missing/duplicate in stdout")
        match = matches[0]
        require(
            [int(v) for v in match.groups()] == [row[k] for k in fields],
            "GPIO model observation differs from raw stdout",
        )
        raw = match[0]
        spans.append(
            {
                "phase": row["phase"],
                "byte_start": match.start(),
                "byte_end": match.end(),
                "raw_base64": base64.b64encode(raw).decode("ascii"),
                "sha256": digest(raw),
            }
        )
    return spans


def validate_gpio_spans(source: dict) -> None:
    """Validate saved span layout only; query/report never reopen backend stdout."""
    spans = source.get("gpio_observation_spans")
    rows = source["gpio_evidence"]["model_observations"] or []
    require(isinstance(spans, list) and len(spans) == len(rows), "invalid GPIO observation spans")
    cursor = 0
    phases = set()
    fault = source.get("profile") == FAULT_PROFILE
    fields = ("out_register", "in_register") + (
        ("timer_counter", "interrupt_enable") if fault else ()
    )
    for span, row in zip(spans, rows, strict=True):
        require(
            isinstance(span, dict)
            and set(span) == {"phase", "byte_start", "byte_end", "raw_base64", "sha256"}
            and span["phase"] == row["phase"]
            and span["phase"] not in phases,
            "invalid GPIO observation span identity",
        )
        integer(span["phase"], "GPIO phase", 0, 2**32 - 1)
        phases.add(span["phase"])
        ref = source["evidence_inputs"].get("backend.stdout.bin")
        require(isinstance(ref, dict), "GPIO observation stdout reference missing")
        start = integer(span["byte_start"], "GPIO span start", cursor, ref["size_bytes"])
        end = integer(span["byte_end"], "GPIO span end", start + 1, ref["size_bytes"])
        require(end - start <= 128, "GPIO observation span exceeds limit")
        raw = decode_base64(span["raw_base64"])
        match = re.fullmatch(gpio_pattern(row["phase"], fault), raw)
        require(
            len(raw) == end - start
            and digest(raw) == span["sha256"]
            and match is not None
            and [int(v) for v in match.groups()] == [row[k] for k in fields],
            "GPIO observation span content differs",
        )
        cursor = end


def sensor_summary(report: dict) -> dict:
    """Validate recorded structure, not the firmware's signed-temperature regression policy."""
    spi = report.get("profile") == SPI_PROFILE
    labels = SPI_LABELS if spi else SENSOR_LABELS
    require(
        report.get("schema_version")
        == (
            "embedded-sim-runner.spi-sensor-report.v1"
            if spi
            else "embedded-sim-runner.sensor-report.v1"
        )
        and report.get("profile") in SENSOR_PROFILES
        and all(type(report.get(k)) is type(v) and report[k] == v for k, v in labels.items()),
        "invalid sensor identity/qualification",
    )
    fault = report.get("fault_scenario")
    require(
        type(fault) is str
        and fault
        in (
            ("none", "temperature-stuck", "frame-slip")
            if spi
            else ("none", "temperature-stuck", "temperature-offset")
        ),
        "invalid sensor fault",
    )
    clock = report.get("virtual_time")
    require(
        isinstance(clock, dict)
        and set(clock) == {"domain", "requested_ms", "completed"}
        and clock["domain"] == "renode_emulation"
        and type(clock["requested_ms"]) is int
        and clock["requested_ms"] == 82
        and type(clock["completed"]) is bool,
        "invalid sensor clock",
    )
    evidence = report.get("assertions")
    require(evidence is None or isinstance(evidence, dict), "invalid sensor evidence")
    require(not report["ok"] or isinstance(evidence, dict), "passing sensor lacks evidence")
    if evidence is not None:
        require(
            type(evidence.get("nominal_regression_passed")) is bool,
            "invalid sensor nominal verdict",
        )
        failure = evidence.get("nominal_failure")
        require(failure is None or isinstance(failure, str), "invalid sensor failure")
        if failure is not None:
            text(failure, "sensor failure", 2048)
        effect = evidence.get("fault")
        require(
            isinstance(effect, dict)
            and set(effect) == {"id", "effect_observed", "status"}
            and effect["id"] == fault
            and (effect["effect_observed"] is None or type(effect["effect_observed"]) is bool)
            and effect["status"]
            in (
                "not_evaluated",
                "not_requested",
                "observed",
                "not_observed",
                *(("unknown",) if spi else ()),
            ),
            "invalid sensor effect",
        )
        for key in ("ready_matches", "build_matches", "model_nominal", "sample_summary_truncated"):
            if key in evidence:
                require(type(evidence[key]) is bool, "invalid sensor boolean")
        if "sample_lines_seen" in evidence:
            integer(evidence["sample_lines_seen"], "sensor line count", 0, MAX_SOURCE_BYTES)
        require(
            evidence.get("fault_scenario") == fault
            and all(
                type(evidence.get(k)) is type(v) and evidence[k] == v for k, v in labels.items()
            ),
            "sensor assertion context differs",
        )
        samples = evidence.get("samples")
        require(isinstance(samples, list) and len(samples) <= 16, "invalid sensor samples")
        for row in samples:
            require(
                isinstance(row, dict)
                and set(row)
                == {
                    "sequence",
                    "raw_word" if spi else "raw_byte",
                    "temperature_q4" if spi else "celsius",
                    "timer_ticks",
                    "irq_vector",
                    "error",
                },
                "invalid sensor sample fields",
            )
            for field in ("sequence", "timer_ticks", "irq_vector", "error"):
                integer(row[field], field, 0, 2**32 - 1)
            integer(
                row["raw_word" if spi else "raw_byte"], "sensor raw value", 0, 65535 if spi else 255
            )
            integer(
                row["temperature_q4" if spi else "celsius"],
                "sensor signed value",
                -(2**31),
                2**31 - 1,
            )
        observations = evidence.get("model_observations")
        require(
            isinstance(observations, list) and len(observations) in (0, 4),
            "invalid sensor observation inventory",
        )
        for index, row in enumerate(observations):
            require(
                isinstance(row, dict)
                and set(row)
                == {
                    "phase",
                    "requested_virtual_ms",
                    "temperature_q4" if spi else "temperature_celsius",
                    "spi_enabled" if spi else "i2c_address",
                    "timer_counter",
                    "stdout_offset",
                    "stdout_bytes",
                    "stdout_sha256",
                },
                "invalid sensor observation fields",
            )
            require(
                integer(row["phase"], "sensor phase", 0, 3) == index
                and integer(row["requested_virtual_ms"], "sensor boundary", 20, 80)
                == 20 + 20 * index,
                "sensor observation order/boundary differs",
            )
            integer(
                row["temperature_q4" if spi else "temperature_celsius"],
                "sensor property",
                -880 if spi else -128,
                2400 if spi else 127,
            )
            integer(
                row["spi_enabled" if spi else "i2c_address"],
                "sensor bus state",
                0,
                1 if spi else 127,
            )
            integer(row["timer_counter"], "sensor counter", 0, 2**32 - 1)
            integer(row["stdout_offset"], "sensor stdout offset", 0, MAX_SOURCE_BYTES)
            integer(row["stdout_bytes"], "sensor stdout bytes", 1, 128)
            require(
                re.fullmatch(r"[0-9a-f]{64}", text(row["stdout_sha256"], "sensor span hash", 64))
                is not None,
                "invalid sensor span hash",
            )
        if spi:
            require("frame_slip_observation" in evidence, "missing SPI frame observation field")
            slip = evidence["frame_slip_observation"]
            require(slip is None or isinstance(slip, dict), "invalid SPI slip observation")
            if slip is not None:
                require(
                    fault == "frame-slip"
                    and set(slip)
                    == {
                        "requested_virtual_ms",
                        "discarded_byte",
                        "stdout_offset",
                        "stdout_bytes",
                        "stdout_sha256",
                    },
                    "unexpected SPI slip fields",
                )
                require(
                    type(slip["requested_virtual_ms"]) is int
                    and slip["requested_virtual_ms"] == 22,
                    "invalid SPI slip boundary",
                )
                integer(slip["discarded_byte"], "discarded model byte", 0, 255)
                integer(slip["stdout_offset"], "slip stdout offset", 0, MAX_SOURCE_BYTES)
                integer(slip["stdout_bytes"], "slip stdout bytes", 1, 128)
                require(
                    re.fullmatch(r"[0-9a-f]{64}", text(slip["stdout_sha256"], "slip span hash", 64))
                    is not None,
                    "invalid SPI slip hash",
                )
    errors = report.get("errors")
    require(isinstance(errors, list) and len(errors) <= 16, "invalid sensor errors")
    for error in errors:
        require(
            isinstance(error, dict) and set(error) == {"code", "message"}, "invalid sensor error"
        )
        text(error["code"], "sensor error code", 128)
        text(error["message"], "sensor error", 2048)
    return {
        **labels,
        "fault_scenario": fault,
        "fault_request": {"id": fault, "requested_virtual_ms": None if fault == "none" else 22},
        "sensor_evidence": copy.deepcopy(evidence),
        "native_errors": copy.deepcopy(errors),
    }


def validate_sensor_spans(source):
    """Check saved byte-span layout; never reopen an original source or rerun policy."""
    evidence = source["sensor_evidence"]
    rows = [] if evidence is None else evidence["model_observations"]
    spans = source.get("sensor_observation_spans")
    require(isinstance(spans, list) and len(spans) == len(rows), "invalid sensor spans")
    cursor = 0
    spi = "frame_slip_semantics" in source
    for span, row in zip(spans, rows, strict=True):
        require(
            isinstance(span, dict)
            and set(span) == {"phase", "byte_start", "byte_end", "raw_base64", "sha256"}
            and type(span["phase"]) is int
            and span["phase"] == row["phase"],
            "invalid sensor span fields",
        )
        ref = source["evidence_inputs"].get("backend.stdout.bin")
        require(isinstance(ref, dict), "sensor stdout reference missing")
        start = integer(span["byte_start"], "sensor span start", cursor, ref["size_bytes"])
        end = integer(span["byte_end"], "sensor span end", start + 1, ref["size_bytes"])
        require(end - start <= 128, "sensor span exceeds budget")
        raw = decode_base64(span["raw_base64"])
        pattern = (
            (rb"SIM_SPI_OBS_" if spi else rb"SIM_SENSOR_OBS_")
            + str(row["phase"]).encode()
            + (
                rb"\r?\n(-?[0-9]{1,3}(?:\.[0-9]{1,4})?)\r?\n"
                if spi
                else rb"\r?\n(-?[0-9]{1,3})\r?\n"
            )
            + rb"([0-9]{1,10})\r?\n([0-9]{1,10})\r?\n"
        )
        match = re.fullmatch(pattern, raw)
        require(
            match is not None
            and len(raw) == end - start == row["stdout_bytes"]
            and start == row["stdout_offset"]
            and digest(raw) == span["sha256"] == row["stdout_sha256"]
            and (
                [Decimal(match[1].decode()) * 16, int(match[2]), int(match[3])]
                if spi
                else [int(v) for v in match.groups()]
            )
            == [
                row[k]
                for k in (
                    ("temperature_q4", "spi_enabled", "timer_counter")
                    if spi
                    else ("temperature_celsius", "i2c_address", "timer_counter")
                )
            ],
            "sensor span differs from recorded observation",
        )
        cursor = end
    if spi:
        validate_spi_slip_span(source)


def validate_spi_slip_span(source):
    evidence = source["sensor_evidence"]
    row = None if evidence is None else evidence["frame_slip_observation"]
    require("spi_frame_slip_span" in source, "missing SPI slip span field")
    span = source["spi_frame_slip_span"]
    if row is None:
        require(span is None, "unexpected SPI slip span")
        return
    require(
        isinstance(span, dict) and set(span) == {"byte_start", "byte_end", "raw_base64", "sha256"},
        "invalid SPI slip span fields",
    )
    ref = source["evidence_inputs"].get("backend.stdout.bin")
    require(isinstance(ref, dict), "SPI slip stdout reference missing")
    start = integer(span["byte_start"], "slip start", 0, ref["size_bytes"])
    end = integer(span["byte_end"], "slip end", start + 1, ref["size_bytes"])
    raw = decode_base64(span["raw_base64"])
    match = re.fullmatch(rb"SIM_SPI_SLIP\r?\n([0-9]{1,3})\r?\n", raw)
    observations = source["sensor_observation_spans"]
    require(
        match is not None
        and len(raw) == end - start == row["stdout_bytes"] <= 128
        and start == row["stdout_offset"]
        and digest(raw) == span["sha256"] == row["stdout_sha256"]
        and int(match[1]) == row["discarded_byte"]
        and len(observations) == 4
        and observations[0]["byte_end"] <= start
        and end <= observations[1]["byte_start"],
        "SPI slip span differs from native observation",
    )


def sensor_spans(summary, stdout, slip_span=None):
    evidence = summary["sensor_evidence"]
    rows = [] if evidence is None else evidence["model_observations"]
    spans = []
    for row in rows:
        start, size = row["stdout_offset"], row["stdout_bytes"]
        raw = stdout[start : start + size]
        spans.append(
            dict(
                phase=row["phase"],
                byte_start=start,
                byte_end=start + size,
                raw_base64=base64.b64encode(raw).decode("ascii"),
                sha256=digest(raw),
            )
        )
    validate_sensor_spans(
        {
            **summary,
            "sensor_observation_spans": spans,
            **({"spi_frame_slip_span": slip_span} if "frame_slip_semantics" in summary else {}),
            "evidence_inputs": {"backend.stdout.bin": {"size_bytes": len(stdout)}},
        }
    )
    return spans


def spi_slip_span(summary, stdout):
    evidence = summary["sensor_evidence"]
    row = None if evidence is None else evidence["frame_slip_observation"]
    if row is None:
        return None
    start, size = row["stdout_offset"], row["stdout_bytes"]
    raw = stdout[start : start + size]
    return dict(
        byte_start=start,
        byte_end=start + size,
        raw_base64=base64.b64encode(raw).decode("ascii"),
        sha256=digest(raw),
    )


def watchdog_summary(report):
    """Validate bounded recorded fields; never evaluate feeding/reset acceptance policy."""
    require(
        report.get("schema_version") == "embedded-sim-runner.watchdog-report.v1"
        and report.get("profile") == WATCHDOG_PROFILE
        and all(
            type(report.get(k)) is type(v) and report[k] == v for k, v in WATCHDOG_LABELS.items()
        ),
        "invalid watchdog identity/qualification",
    )
    fault = report.get("fault_scenario")
    require(
        type(fault) is str and fault in ("none", "feed-timer-stop", "watchdog-stop"),
        "invalid watchdog fault",
    )
    clock = report.get("virtual_time")
    require(
        isinstance(clock, dict)
        and set(clock) == {"domain", "requested_ms", "completed"}
        and clock["domain"] == "renode_emulation"
        and type(clock["requested_ms"]) is int
        and clock["requested_ms"] == 82
        and type(clock["completed"]) is bool,
        "invalid watchdog clock",
    )
    evidence = report.get("assertions")
    require(evidence is None or isinstance(evidence, dict), "invalid watchdog evidence")
    require(not report["ok"] or isinstance(evidence, dict), "passing watchdog lacks evidence")
    if evidence is not None:
        require(
            set(evidence)
            == {
                "nominal_regression_passed",
                "nominal_failure",
                "fault",
                "boots",
                "model_observations",
                "reset_observations",
                "fault_scenario",
                *WATCHDOG_LABELS,
            }
            and type(evidence.get("nominal_regression_passed")) is bool
            and evidence["fault_scenario"] == fault
            and all(
                type(evidence.get(k)) is type(v) and evidence[k] == v
                for k, v in WATCHDOG_LABELS.items()
            ),
            "invalid watchdog assertion context",
        )
        failure = evidence["nominal_failure"]
        require(failure is None or isinstance(failure, str), "invalid watchdog failure")
        if failure is not None:
            text(failure, "watchdog failure", 2048)
        effect = evidence["fault"]
        require(
            isinstance(effect, dict)
            and set(effect) == {"id", "effect_observed", "status"}
            and effect["id"] == fault
            and (effect["effect_observed"] is None or type(effect["effect_observed"]) is bool)
            and effect["status"] in ("not_evaluated", "not_requested", "observed", "not_observed"),
            "invalid watchdog effect",
        )
        boots = evidence["boots"]
        require(isinstance(boots, list) and len(boots) <= 4, "invalid watchdog boots")
        total = 0
        for boot in boots:
            require(
                isinstance(boot, dict)
                and set(boot) == {"samples"}
                and isinstance(boot["samples"], list),
                "invalid watchdog boot",
            )
            total += len(boot["samples"])
            require(total <= 64, "watchdog sample budget exceeded")
            for sample in boot["samples"]:
                require(
                    isinstance(sample, dict)
                    and set(sample)
                    == {
                        "sequence",
                        "partial_requests",
                        "complete_requests",
                        "running",
                        "timer_ticks",
                        "irq_vector",
                    },
                    "invalid watchdog sample fields",
                )
                for key, value in sample.items():
                    integer(value, key, 0, 2**32 - 1)
        observations = evidence["model_observations"]
        require(
            isinstance(observations, list) and len(observations) in (0, 4),
            "invalid watchdog observation inventory",
        )
        for index, row in enumerate(observations):
            require(
                isinstance(row, dict)
                and set(row)
                == {
                    "phase",
                    "requested_virtual_ms",
                    "running",
                    "requests",
                    "reload_value",
                    "reload_enabled",
                    "watchdog_counter",
                    "timer_counter",
                    "stdout_offset",
                    "stdout_bytes",
                    "stdout_sha256",
                },
                "invalid watchdog observation fields",
            )
            require(
                type(row["phase"]) is int
                and row["phase"] == index
                and type(row["requested_virtual_ms"]) is int
                and row["requested_virtual_ms"] == 20 + index * 20,
                "invalid watchdog phase",
            )
            for key in (
                "running",
                "requests",
                "reload_value",
                "reload_enabled",
                "watchdog_counter",
                "timer_counter",
            ):
                integer(row[key], key, 0, 2**32 - 1)
            watchdog_record(row)
        resets = evidence["reset_observations"]
        require(isinstance(resets, list) and len(resets) <= 3, "invalid watchdog reset inventory")
        for row in resets:
            require(
                isinstance(row, dict)
                and set(row) == {"stdout_offset", "stdout_bytes", "stdout_sha256", "callback"},
                "invalid watchdog reset fields",
            )
            watchdog_record(row)
            require(
                isinstance(row["callback"], dict)
                and set(row["callback"]) == {"stdout_offset", "stdout_bytes", "stdout_sha256"},
                "invalid watchdog callback fields",
            )
            watchdog_record(row["callback"])
    errors = report.get("errors")
    require(isinstance(errors, list) and len(errors) <= 16, "invalid watchdog errors")
    for error in errors:
        require(
            isinstance(error, dict) and set(error) == {"code", "message"}, "invalid watchdog error"
        )
        text(error["code"], "watchdog error code", 128)
        text(error["message"], "watchdog error message", 2048)
    return {
        **WATCHDOG_LABELS,
        "fault_scenario": fault,
        "fault_request": {"id": fault, "requested_virtual_ms": None if fault == "none" else 22},
        "watchdog_evidence": copy.deepcopy(evidence),
        "native_errors": copy.deepcopy(errors),
    }


def watchdog_record(row):
    integer(row["stdout_offset"], "watchdog offset", 0, MAX_SOURCE_BYTES)
    integer(row["stdout_bytes"], "watchdog bytes", 1, 256)
    require(
        isinstance(row["stdout_sha256"], str)
        and re.fullmatch(r"[0-9a-f]{64}", row["stdout_sha256"]) is not None,
        "invalid watchdog record hash",
    )


def watchdog_span(data, start, size):
    raw = data[start : start + size]
    return dict(
        byte_start=start,
        byte_end=start + size,
        raw_base64=base64.b64encode(raw).decode("ascii"),
        sha256=digest(raw),
    )


def watchdog_spans(summary, stdout, uart, prefix):
    evidence = summary["watchdog_evidence"]
    observations, resets, samples = [], [], []
    if evidence is not None:
        observations = [
            watchdog_span(stdout, r["stdout_offset"], r["stdout_bytes"])
            for r in evidence["model_observations"]
        ]
        resets = [
            dict(
                reset=watchdog_span(stdout, r["stdout_offset"], r["stdout_bytes"]),
                callback=watchdog_span(
                    stdout, r["callback"]["stdout_offset"], r["callback"]["stdout_bytes"]
                ),
            )
            for r in evidence["reset_observations"]
        ]
        cursor = 0
        for boot_index, boot in enumerate(evidence["boots"]):
            for sample_index, row in enumerate(boot["samples"]):
                pattern = (
                    re.escape(prefix.encode())
                    + (
                        f" {row['sequence']:08X} A={row['partial_requests']:08X}"
                        f" B={row['complete_requests']:08X} S={row['running']:08X}"
                        f" T={row['timer_ticks']:08X} V={row['irq_vector']:08X}"
                    ).encode()
                    + rb"\r?\n"
                )
                match = re.search(rb"(?m)^" + pattern, uart[cursor:])
                require(match is not None, "watchdog recorded sample absent from raw UART")
                start = cursor + match.start()
                samples.append(
                    dict(
                        boot=boot_index,
                        sample=sample_index,
                        **watchdog_span(uart, start, len(match[0])),
                    )
                )
                cursor += match.end()
    return dict(
        watchdog_observation_spans=observations,
        watchdog_reset_spans=resets,
        watchdog_sample_spans=samples,
    )


def validate_watchdog_spans(source, uart=None):
    """Validate raw representation and bounds; keep recorded fault/regression policy unchanged."""
    evidence = source["watchdog_evidence"]
    obs = [] if evidence is None else evidence["model_observations"]
    resets = [] if evidence is None else evidence["reset_observations"]
    sample_rows = (
        []
        if evidence is None
        else [
            (bi, si, s)
            for bi, b in enumerate(evidence["boots"])
            for si, s in enumerate(b["samples"])
        ]
    )

    def raw_span(span, filename, row=None, cursor=0, extra=()):
        require(
            isinstance(span, dict)
            and set(span) == {"byte_start", "byte_end", "raw_base64", "sha256", *extra},
            "invalid watchdog span fields",
        )
        ref = source["evidence_inputs"].get(filename)
        require(isinstance(ref, dict), "missing watchdog raw reference")
        start = integer(span["byte_start"], "watchdog span start", cursor, ref["size_bytes"])
        end = integer(span["byte_end"], "watchdog span end", start + 1, ref["size_bytes"])
        raw = decode_base64(span["raw_base64"])
        require(
            len(raw) == end - start <= 256 and digest(raw) == span["sha256"],
            "invalid watchdog span hash/size",
        )
        if row is not None:
            require(
                start == row["stdout_offset"]
                and len(raw) == row["stdout_bytes"]
                and digest(raw) == row["stdout_sha256"],
                "watchdog raw span binding differs",
            )
        return raw, end

    for field, rows in (
        ("watchdog_observation_spans", obs),
        ("watchdog_reset_spans", resets),
        ("watchdog_sample_spans", sample_rows),
    ):
        require(
            isinstance(source.get(field), list) and len(source[field]) == len(rows),
            "watchdog span inventory differs",
        )
    cursor = 0
    for span, row in zip(source["watchdog_observation_spans"], obs, strict=True):
        raw, cursor = raw_span(span, "backend.stdout.bin", row, cursor)
        match = re.fullmatch(
            rb"SIM_WDT_OBS_" + str(row["phase"]).encode() + rb"\r?\n" + rb"([0-9]{1,10})\r?\n" * 6,
            raw,
        )
        require(
            match is not None
            and list(map(int, match.groups()))
            == [
                row[k]
                for k in (
                    "running",
                    "requests",
                    "reload_value",
                    "reload_enabled",
                    "watchdog_counter",
                    "timer_counter",
                )
            ],
            "watchdog model bytes differ from recorded fields",
        )
    cursor = 0
    for pair, row in zip(source["watchdog_reset_spans"], resets, strict=True):
        require(
            isinstance(pair, dict) and set(pair) == {"reset", "callback"},
            "invalid watchdog reset span pair",
        )
        raw, cursor = raw_span(pair["reset"], "backend.stdout.bin", row, cursor)
        require(
            re.fullmatch(rb"[^\r\n]*\[INFO\] watchdog: Reseting machine\r?\n", raw) is not None,
            "watchdog reset raw record differs",
        )
        raw, cursor = raw_span(pair["callback"], "backend.stdout.bin", row["callback"], cursor)
        require(
            re.fullmatch(rb"SIM_WDT_RESET_MACRO\r?\n", raw) is not None,
            "watchdog reset callback differs",
        )
    cursor = 0
    for span, (bi, si, row) in zip(source["watchdog_sample_spans"], sample_rows, strict=True):
        require(
            isinstance(span, dict)
            and type(span.get("boot")) is int
            and span["boot"] == bi
            and type(span.get("sample")) is int
            and span["sample"] == si,
            "watchdog sample span index differs",
        )
        raw, cursor = raw_span(span, "uart.bin", cursor=cursor, extra=("boot", "sample"))
        match = re.fullmatch(
            rb"[ -~]{1,160} ([0-9A-F]{8}) A=([0-9A-F]{8}) B=([0-9A-F]{8})"
            rb" S=([0-9A-F]{8}) T=([0-9A-F]{8}) V=([0-9A-F]{8})\r?\n",
            raw,
        )
        require(
            match is not None
            and [int(v, 16) for v in match.groups()]
            == [
                row[k]
                for k in (
                    "sequence",
                    "partial_requests",
                    "complete_requests",
                    "running",
                    "timer_ticks",
                    "irq_vector",
                )
            ],
            "watchdog guest bytes differ from recorded fields",
        )
        if uart is not None:
            require(
                uart[span["byte_start"] : cursor] == raw, "watchdog sample span differs from UART"
            )


def import_report(raw: bytes, path: Path, source: dict, events: list[dict]) -> int:
    require(
        len(raw) <= MAX_RECORD_BYTES, "simulation report exceeds record limit", "LIMIT_EXCEEDED"
    )
    report = parse_json(raw)
    clock = report.get("schema_version") == "embedded-sim-runner.clock-report.v1"
    pdm = report.get("schema_version") == "embedded-sim-runner.pdm-report.v1"
    ecb = report.get("schema_version") == "embedded-sim-runner.ecb-report.v1"
    uarte = report.get("schema_version") == "embedded-sim-runner.uarte-dma-report.v1"
    ppi = report.get("schema_version") == "embedded-sim-runner.ppi-report.v1"
    gpiote = report.get("schema_version") == "embedded-sim-runner.gpiote-report.v1"
    egu = report.get("schema_version") == "embedded-sim-runner.egu-report.v1"
    rtc = report.get("schema_version") == "embedded-sim-runner.rtc-report.v1"
    watchdog = report.get("schema_version") == "embedded-sim-runner.watchdog-report.v1"
    spi = report.get("schema_version") == "embedded-sim-runner.spi-sensor-report.v1"
    sensor = spi or report.get("schema_version") == "embedded-sim-runner.sensor-report.v1"
    wasm = report.get("schema_version") == "embedded-sim-runner.esp-wasm-report.v1"
    fault = report.get("schema_version") == "embedded-sim-runner.gpio-fault-report.v1"
    gpio = fault or report.get("schema_version") == "embedded-sim-runner.gpio-timer-report.v1"
    s3 = report.get("schema_version") == "embedded-sim-runner.qemu-s3-flash-report.v1"
    flash = s3 or report.get("schema_version") == "embedded-sim-runner.qemu-flash-report.v1"
    qemu = report.get("schema_version") == "embedded-sim-runner.qemu-report.v1"
    require(
        pdm
        or clock
        or ecb
        or uarte
        or ppi
        or gpiote
        or egu
        or rtc
        or watchdog
        or wasm
        or sensor
        or gpio
        or flash
        or qemu
        or report.get("schema_version") == "embedded-sim-runner.report.v1",
        "unsupported simulation report",
    )
    for key, value in BOUNDARIES.items():
        require(
            type(report.get(key)) is type(value) and report[key] == value,
            "invalid simulation boundary",
        )
    profile = (
        PDM_PROFILE
        if pdm
        else CLOCK_PROFILE
        if clock
        else ECB_PROFILE
        if ecb
        else UARTE_PROFILE
        if uarte
        else PPI_PROFILE
        if ppi
        else GPIOTE_PROFILE
        if gpiote
        else EGU_PROFILE
        if egu
        else RTC_PROFILE
        if rtc
        else WATCHDOG_PROFILE
        if watchdog
        else SPI_PROFILE
        if spi
        else SENSOR_PROFILE
        if sensor
        else WASM_PROFILE
        if wasm
        else FAULT_PROFILE
        if fault
        else GPIO_PROFILE
        if gpio
        else S3_PROFILE
        if s3
        else FLASH_PROFILE
        if flash
        else "esp32c3-ram-uart-v1"
        if qemu
        else "nrf52840-uart-v1"
    )
    require(report.get("profile") == profile, "unsupported simulation profile")
    require(
        report.get("status") in OUTCOMES
        and report.get("ok") is (report["status"] != "failed")
        and (flash or wasm or report["status"] != "passed_with_model_limits"),
        "simulation verdict mismatch",
    )
    required = (
        {"plan.json", "runtime-lock.json", "model.json", "runner.mjs", "flash-input.bin"}
        | WASM_COMPONENTS
        if wasm
        else {
            "plan.json",
            "runtime-lock.json",
            "model.json",
            "flash-input.bin",
            "flash-work.bin",
            "esp32s3_rev0_rom.bin" if s3 else "esp32c3-rom.bin",
            "efuse-initial.bin",
            "efuse-work.bin",
        }
        if flash
        else {"plan.json", "runtime-lock.json", "firmware.elf", "model.json"}
        if qemu
        else {
            "plan.json",
            "runtime-lock.json",
            "firmware.bin",
            "model.repl",
            "run.resc",
            "renode.config",
        }
    )
    if pdm:
        required.update(PDM_PCM)
    artifacts = report.get("artifacts")
    require(
        isinstance(artifacts, dict)
        and required
        <= set(artifacts)
        <= required | {"uart.bin", "backend.stdout.bin", "backend.stderr.bin"},
        "invalid simulation artifact inventory",
    )
    loaded = {}
    refs = {}
    total = 0
    budget = MAX_FLASH_SOURCE_BYTES if flash or wasm else MAX_SOURCE_BYTES
    for name, record in artifacts.items():
        require(isinstance(record, dict), "invalid artifact record")
        # Never follow recorded absolute paths; only the adjacent fixed filenames.
        limit = PDM_PCM[name]["bytes"] if pdm and name in PDM_PCM else MAX_SOURCE_BYTES
        data, ref = read_file(path.parent / name, limit, record.get("sha256"))
        require(
            len(data) == integer(record.get("bytes"), "artifact bytes", 0, MAX_SOURCE_BYTES),
            "artifact size differs",
        )
        total += len(data)
        require(
            total + len(raw) <= budget,
            "simulation evidence exceeds source byte budget",
            "LIMIT_EXCEEDED",
        )
        loaded[name], refs[name] = data, ref
    plan = parse_json(loaded["plan.json"])
    require(
        digest(loaded["plan.json"]) == report.get("plan_sha256"), "simulation plan binding differs"
    )
    require(
        digest(loaded["runtime-lock.json"])
        == report.get("runtime_lock_sha256")
        == plan["runtime_lock"]["sha256"],
        "runtime binding differs",
    )
    require(
        digest(
            loaded[
                "flash-input.bin" if flash or wasm else "firmware.elf" if qemu else "firmware.bin"
            ]
        )
        == plan["firmware"]["sha256"],
        "firmware binding differs",
    )
    require(
        digest(loaded["model.json" if flash or wasm or qemu else "model.repl"])
        == plan["model_sha256"],
        "model binding differs",
    )
    require(
        plan.get("profile") == profile
        and plan.get("schema_version")
        == (
            "embedded-sim-runner.pdm-plan.v1"
            if pdm
            else "embedded-sim-runner.clock-plan.v1"
            if clock
            else "embedded-sim-runner.ecb-plan.v1"
            if ecb
            else "embedded-sim-runner.uarte-dma-plan.v1"
            if uarte
            else "embedded-sim-runner.ppi-plan.v1"
            if ppi
            else "embedded-sim-runner.gpiote-plan.v1"
            if gpiote
            else "embedded-sim-runner.egu-plan.v1"
            if egu
            else "embedded-sim-runner.rtc-plan.v1"
            if rtc
            else "embedded-sim-runner.watchdog-plan.v1"
            if watchdog
            else "embedded-sim-runner.spi-sensor-plan.v1"
            if spi
            else "embedded-sim-runner.sensor-plan.v1"
            if sensor
            else "embedded-sim-runner.esp-wasm-plan.v1"
            if wasm
            else "embedded-sim-runner.gpio-fault-plan.v1"
            if fault
            else "embedded-sim-runner.gpio-timer-plan.v1"
            if gpio
            else "embedded-sim-runner.qemu-s3-flash-plan.v1"
            if s3
            else "embedded-sim-runner.qemu-flash-plan.v1"
            if flash
            else "embedded-sim-runner.qemu-plan.v1"
            if qemu
            else "embedded-sim-runner.plan.v1"
        ),
        "simulation plan profile differs",
    )
    for key, value in BOUNDARIES.items():
        require(
            type(plan.get(key)) is type(value) and plan[key] == value,
            "invalid plan simulation boundary",
        )
    if wasm:
        wasm_binding(report, plan, loaded, source)
    if pdm:
        summary = pdm_summary(report)
        require(
            plan.get("runner_version") == "0.18.0"
            and all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in PDM_LABELS.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("scenario", {}).get("pcm") == PDM_PCM
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 2
            and plan["assertions"]["heartbeat_prefix"] == PDM_SAMPLE_PREFIX
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "PDM plan request/context/script differs",
        )
        uart = loaded.get("uart.bin", b"")
        source.update(summary)
        source.update(pdm_spans(summary, loaded.get("backend.stdout.bin", b""), uart))
        validate_pdm_spans({**source, "evidence_inputs": refs}, uart)
        source["warnings"]["model_coverage_incomplete"] = 1
    if clock:
        summary = clock_summary(report)
        require(
            plan.get("runner_version") in ("0.17.0", "0.18.0")
            and all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in CLOCK_LABELS.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 40
            and plan["assertions"]["heartbeat_prefix"] == SAMPLE_PREFIX
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "CLOCK plan request/context/script differs",
        )
        uart = loaded.get("uart.bin", b"")
        source.update(summary)
        source.update(clock_spans(summary, loaded.get("backend.stdout.bin", b""), uart))
        validate_clock_spans({**source, "evidence_inputs": refs}, uart)
        source["warnings"]["model_coverage_incomplete"] = 1
    if ecb:
        summary = ecb_summary(report)
        require(
            plan.get("runner_version") in ("0.16.0", "0.17.0", "0.18.0")
            and all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in ECB_LABELS.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 40
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "ECB plan request/context/script differs",
        )
        source.update(summary)
        source.update(
            ecb_spans(
                summary,
                loaded.get("backend.stdout.bin", b""),
                loaded.get("uart.bin", b""),
                plan["assertions"]["heartbeat_prefix"],
            )
        )
        validate_ecb_spans({**source, "evidence_inputs": refs}, loaded.get("uart.bin", b""))
        source["warnings"]["model_coverage_incomplete"] = 1
    if uarte:
        summary = uarte_summary(report)
        require(
            plan.get("runner_version") in ("0.15.0", "0.16.0", "0.17.0", "0.18.0")
            and all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in UARTE_LABELS.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 40
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "UARTE plan request/context/script differs",
        )
        source.update(summary)
        source.update(
            uarte_spans(
                summary,
                loaded.get("backend.stdout.bin", b""),
                loaded.get("uart.bin", b""),
                plan["assertions"]["heartbeat_prefix"],
            )
        )
        validate_uarte_spans({**source, "evidence_inputs": refs}, loaded.get("uart.bin", b""))
        source["warnings"]["model_coverage_incomplete"] = 1
    if ppi:
        summary = ppi_summary(report)
        require(
            plan.get("runner_version") in ("0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0")
            and all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in PPI_LABELS.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 40
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "PPI plan request/context/script differs",
        )
        source.update(summary)
        source.update(
            ppi_spans(
                summary,
                loaded.get("backend.stdout.bin", b""),
                loaded.get("uart.bin", b""),
                plan["assertions"]["heartbeat_prefix"],
            )
        )
        validate_ppi_spans({**source, "evidence_inputs": refs}, loaded.get("uart.bin", b""))
        source["warnings"]["model_coverage_incomplete"] = 1
    if gpiote:
        summary = gpiote_summary(report)
        require(
            plan.get("runner_version")
            in ("0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0")
            and all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in GPIOTE_LABELS.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 40
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "GPIOTE plan request/context/script differs",
        )
        source.update(summary)
        source.update(
            gpiote_spans(
                summary,
                loaded.get("backend.stdout.bin", b""),
                loaded.get("uart.bin", b""),
                plan["assertions"]["heartbeat_prefix"],
            )
        )
        validate_gpiote_spans({**source, "evidence_inputs": refs}, loaded.get("uart.bin", b""))
        source["warnings"]["model_coverage_incomplete"] = 1
    if egu:
        summary = egu_summary(report)
        require(
            plan.get("runner_version")
            in ("0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0")
            and all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in EGU_LABELS.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 40
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "EGU plan request/context/script differs",
        )
        source.update(summary)
        source.update(
            egu_spans(
                summary,
                loaded.get("backend.stdout.bin", b""),
                loaded.get("uart.bin", b""),
                plan["assertions"]["heartbeat_prefix"],
            )
        )
        validate_egu_spans({**source, "evidence_inputs": refs}, loaded.get("uart.bin", b""))
        source["warnings"]["model_coverage_incomplete"] = 1
    if rtc:
        summary = rtc_summary(report)
        require(
            plan.get("runner_version")
            in ("0.11.0", "0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0")
            and all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in RTC_LABELS.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 162
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "RTC plan request/context/script differs",
        )
        source.update(summary)
        source.update(
            rtc_spans(
                summary,
                loaded.get("backend.stdout.bin", b""),
                loaded.get("uart.bin", b""),
                plan["assertions"]["heartbeat_prefix"],
            )
        )
        validate_rtc_spans({**source, "evidence_inputs": refs}, loaded.get("uart.bin", b""))
        source["warnings"]["model_coverage_incomplete"] = 1
    if watchdog:
        summary = watchdog_summary(report)
        require(
            plan.get("runner_version")
            in (
                "0.10.0",
                "0.11.0",
                "0.12.0",
                "0.13.0",
                "0.14.0",
                "0.15.0",
                "0.16.0",
                "0.17.0",
                "0.18.0",
            )
            and all(
                type(plan.get(k)) is type(v) and plan[k] == v for k, v in WATCHDOG_LABELS.items()
            )
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 82
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "watchdog plan request/context/script differs",
        )
        source.update(summary)
        source.update(
            watchdog_spans(
                summary,
                loaded.get("backend.stdout.bin", b""),
                loaded.get("uart.bin", b""),
                plan["assertions"]["heartbeat_prefix"],
            )
        )
        validate_watchdog_spans({**source, "evidence_inputs": refs}, loaded.get("uart.bin", b""))
        source["warnings"]["model_coverage_incomplete"] = 1
    if sensor:
        summary = sensor_summary(report)
        labels = SPI_LABELS if spi else SENSOR_LABELS
        require(
            all(type(plan.get(k)) is type(v) and plan[k] == v for k, v in labels.items())
            and plan.get("fault_scenario") == summary["fault_scenario"]
            and plan.get("scenario", {}).get("fault") == summary["fault_request"]
            and plan.get("backend") == "renode"
            and type(plan.get("virtual_ms")) is int
            and plan["virtual_ms"] == 82
            and digest(loaded["run.resc"]) == plan.get("script_sha256"),
            "sensor plan request/context/script differs",
        )
        source.update(summary)
        stdout = loaded.get("backend.stdout.bin", b"")
        if spi:
            require(
                plan.get("runner_version")
                in (
                    "0.9.0",
                    "0.10.0",
                    "0.11.0",
                    "0.12.0",
                    "0.13.0",
                    "0.14.0",
                    "0.15.0",
                    "0.16.0",
                    "0.17.0",
                    "0.18.0",
                ),
                "unsupported SPI producer",
            )
            source["spi_frame_slip_span"] = spi_slip_span(summary, stdout)
        source["sensor_observation_spans"] = sensor_spans(
            summary, stdout, source.get("spi_frame_slip_span")
        )
        source["warnings"]["model_coverage_incomplete"] = 1
    if gpio:
        summary = gpio_summary(report)
        require(
            all(
                type(plan.get(k)) is type(v) and plan[k] == v
                for k, v in summary.items()
                if k
                in (
                    "model_coverage_complete",
                    "physical_timing_verified",
                    *GPIO_LABELS,
                    "fault_scenario",
                    "fault_scope",
                )
            ),
            "GPIO plan coverage/semantics differ",
        )
        require(
            digest(loaded["run.resc"]) == plan.get("script_sha256"), "GPIO script binding differs"
        )
        source.update(summary)
        if fault:
            require(
                plan.get("scenario", {}).get("fault") == summary["fault_request"],
                "fault request differs from saved plan",
            )
        source["gpio_observation_spans"] = gpio_spans(
            summary, loaded.get("backend.stdout.bin", b"")
        )
        source["warnings"]["model_coverage_incomplete"] = 1
    if flash:
        require(
            digest(loaded["esp32s3_rev0_rom.bin" if s3 else "esp32c3-rom.bin"])
            == plan.get("rom_sha256")
            and digest(loaded["efuse-initial.bin"]) == plan.get("efuse_initial_sha256")
            and all(
                len(loaded[name]) == 4 * 1024 * 1024
                for name in ("flash-input.bin", "flash-work.bin")
            )
            and all(len(loaded[name]) == 1024 for name in ("efuse-initial.bin", "efuse-work.bin")),
            "Flash/ROM/eFuse binding or size differs",
        )
        limits = model_limits(report)
        stderr_lines = (
            loaded.get("backend.stderr.bin", b"").decode("utf-8", errors="replace").splitlines()
        )
        require(
            all(
                stderr_lines.count(row["message"]) == row["count"]
                for row in limits["model_diagnostics"]
            ),
            "saved diagnostic count differs",
        )
        source.update(limits)
    if s3:
        summary = s3_summary(report)
        runtime = parse_json(loaded["runtime-lock.json"])
        model = parse_json(loaded["model.json"])
        require(
            isinstance(runtime, dict)
            and isinstance(model, dict)
            and isinstance(runtime.get("files"), dict),
            "invalid S3 runtime/model document",
        )
        require(
            plan.get("backend") == runtime.get("backend") == summary["backend"]
            and plan.get("backend_version") == runtime.get("version") == summary["backend_version"]
            and runtime.get("archive_sha256") == summary["runtime_archive_sha256"]
            and runtime.get("executable") == "bin/qemu-system-xtensa.exe"
            and runtime.get("files", {}).get("share/qemu/esp32s3_rev0_rom.bin")
            == plan["rom_sha256"]
            and model.get("profile") == profile
            and model.get("backend") == summary["backend"],
            "S3 runtime/ROM/model identity binding differs",
        )
        source.update(summary)
    first = {
        "index": 1,
        "timestamp": report.get("host_started_utc"),
        "ns": unix_ns(report.get("host_started_utc")),
    }
    last = {
        "index": 1,
        "timestamp": report.get("host_finished_utc"),
        "ns": unix_ns(report.get("host_finished_utc")),
    }
    window = observed(first, last)
    if last["ns"] < first["ns"]:
        source["warnings"]["wall_clock_regressions"] = 1
    if report["ok"]:
        process = report.get("process", {})
        require(
            process.get("exit_code") == 0
            and process.get("error") is None
            and process.get("forced_termination") is False,
            "passed simulation has failed process",
        )
        require(
            process.get("cleanup")
            == {"process_exited": True, "job_active_processes": 0, "capture_threads_stopped": True},
            "passed simulation cleanup incomplete",
        )
        require(
            report.get("input_hashes_current") is True
            and report.get("errors") == []
            and "uart.bin" in loaded,
            "passed simulation lacks complete evidence",
        )
    source.update(
        execution_kind="simulation",
        physical_board_verified=False,
        capture_outcome=OUTCOMES[report["status"]],
        time_semantics="simulation_run_host_window_not_uart_event_time",
        host_window=window,
        evidence_inputs=refs,
        extra_input_bytes=total,
        recorded_status=report["status"],
        native_assertions_reexecuted=False,
        virtual_time=copy.deepcopy(report.get("virtual_time")),
        profile=profile,
        saved_records=[
            {"index": 1, "artifact": "selected_report", "byte_start": 0, "byte_end": len(raw)}
        ],
    )
    source["integrity"].update(
        saved_artifacts_hash_verified=True, finish_payload_hash_verified=None
    )
    if gpio:
        validate_gpio_spans(source)
    framer = Framer(source, events)
    framer.metadata(report, last)
    uart = loaded.get("uart.bin")
    count = 1
    if uart is not None:
        # File chunks are explicitly synthetic containers, not native UART records.
        for offset in range(0, max(1, len(uart)), 65536):
            count += 1
            chunk = uart[offset : offset + 65536]
            source["saved_records"].append(
                {
                    "index": count,
                    "artifact": "uart.bin",
                    "byte_start": offset,
                    "byte_end": offset + len(chunk),
                }
            )
            ctx = {**first, "index": count}
            if chunk:
                framer.feed("simulation.uart", "saved_uart", chunk, ctx)
            else:
                framer.metadata({"artifact": "uart.bin", "bytes": 0}, {**last, "index": count})
        framer.finish()
    for event in events:
        if event.get("source_id") == source["id"] and event["kind"] == "line":
            event["time"] = dict(window)
    source["record_count"] = count
    source["payload_bytes"] = len(uart or b"")
    return total
