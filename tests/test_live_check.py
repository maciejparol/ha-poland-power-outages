"""Tests for the daily check of the operators' services, without the network."""

import asyncio
from datetime import datetime
import importlib.util
from pathlib import Path
import sys
from types import ModuleType
from unittest.mock import Mock

from aiohttp import ClientConnectionError, ClientResponseError, ClientSession
import pytest

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.geocoding import GeocoderError
from custom_components.poland_power_outages.operators.enea.api import (
    EneaConnectionError,
)
from custom_components.poland_power_outages.operators.tauron.api import (
    TauronBlockedError,
    TauronConnectionError,
)

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def live_check() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "live_check", ROOT / "scripts" / "live_check.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def answers(_session: ClientSession) -> str:
    return "12 outages"


async def breaks(_session: ClientSession) -> str:
    raise ValueError("no list | here")


async def hangs(_session: ClientSession) -> str:
    await asyncio.sleep(10)
    return "never"


def test_report(live_check: ModuleType) -> None:
    results = [
        live_check.Result("A", live_check.Status.OK, "12 outages", 0.42),
        live_check.Result("B", live_check.Status.FAILED, "Error: a | b", 1.0),
        live_check.Result("C", live_check.Status.DOWN, "HTTP 503", 1.0),
    ]
    report = live_check.render(results, datetime(2026, 12, 4, 6, 5, tzinfo=TIMEZONE))
    assert report.startswith("**Of 3 services, 1 failed and 1 down** (2026-12-04 06:05")
    assert "| A | ✅ | 12 outages | 0.4 s |" in report
    assert "| B | ❌ | Error: a \\| b | 1.0 s |" in report
    assert "| C | ⚠️ | HTTP 503 | 1.0 s |" in report
    assert live_check.render(results[:1], datetime.now(TIMEZONE)).startswith(
        "**All 1 services answer**"
    )


async def test_checks_are_caught(
    live_check: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live_check, "TIMEOUT", 0.01)
    results = await live_check.run_all({"A": answers, "B": breaks, "C": hangs})
    assert [(r.service, r.status.name) for r in results] == [
        ("A", "OK"),
        ("B", "FAILED"),
        ("C", "DOWN"),
    ]
    assert results[1].details == "ValueError: no list | here"
    assert results[2].details.startswith("TimeoutError")


def geocoder_error(cause: Exception) -> GeocoderError:
    err = GeocoderError("the geocoder")
    err.__cause__ = cause
    return err


def http_error(status: int) -> ClientResponseError:
    return ClientResponseError(Mock(), (), status=status)


@pytest.mark.parametrize(
    ("err", "status"),
    [
        (TauronConnectionError("the service answered HTTP 503"), "DOWN"),
        (TauronConnectionError("the service answered HTTP 451"), "FAILED"),
        (EneaConnectionError("the service shows its maintenance page"), "DOWN"),
        (TauronBlockedError("the service refused the request (HTTP 403)"), "FAILED"),
        (geocoder_error(TimeoutError()), "DOWN"),
        (geocoder_error(ClientConnectionError()), "DOWN"),
        (geocoder_error(http_error(502)), "DOWN"),
        (geocoder_error(http_error(404)), "FAILED"),
        (GeocoderError("unexpected answer"), "FAILED"),
    ],
)
def test_down_or_failed(live_check: ModuleType, err: Exception, status: str) -> None:
    assert live_check.failure_status(err).name == status


@pytest.mark.parametrize(
    ("operator", "gugik", "code"),
    [
        ("OK", "OK", 0),
        ("OK", "DOWN", 0),
        ("OK", "FAILED", 1),
        ("DOWN", "OK", 3),
        ("DOWN", "FAILED", 1),
        ("FAILED", "DOWN", 1),
    ],
)
def test_exit_code(
    live_check: ModuleType, operator: str, gugik: str, code: int
) -> None:
    results = [
        live_check.Result("A", live_check.Status[operator], "", 0),
        live_check.Result(live_check.GUGIK, live_check.Status[gugik], "", 0),
    ]
    assert live_check.exit_code(results) == code


def test_every_service_can_be_chosen(live_check: ModuleType) -> None:
    assert set(live_check.SERVICES.values()) == set(live_check.CHECKS)


async def times_out(_session: ClientSession) -> str:
    raise TimeoutError


@pytest.mark.parametrize(
    ("arguments", "code", "asked"),
    [
        ([], 0, ["Stoen Operator", "GUGiK geocoder and land register"]),
        (["--only", "gugik"], 3, ["GUGiK geocoder and land register"]),
        (["--only", "stoen"], 0, ["Stoen Operator"]),
    ],
)
def test_only(
    live_check: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    arguments: list[str],
    code: int,
    asked: list[str],
) -> None:
    """GUGiK being down counts only when it is chosen."""
    checks = {"Stoen Operator": answers, live_check.GUGIK: times_out}
    monkeypatch.setattr(live_check, "CHECKS", checks)
    monkeypatch.setattr(sys, "argv", ["live_check.py", *arguments])
    assert live_check.main() == code
    report = capsys.readouterr().out
    assert [name for name in checks if f"| {name} |" in report] == asked


def test_readable(live_check: ModuleType) -> None:
    assert live_check._readable(10, 0) == "10 outages"
    assert live_check._readable(10, 2) == "10 outages, 2 unreadable"
    with pytest.raises(live_check.CheckFailedError, match="3 of 5"):
        live_check._readable(2, 3)


@pytest.mark.parametrize(("check", "code"), [(answers, 0), (breaks, 1)])
def test_main(
    live_check: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    check: object,
    code: int,
) -> None:
    monkeypatch.setattr(live_check, "CHECKS", {"A": check})
    report = tmp_path / "report.md"
    monkeypatch.setattr(sys, "argv", ["live_check.py", "--report", str(report)])
    assert live_check.main() == code
    assert "| A |" in report.read_text(encoding="utf-8")
