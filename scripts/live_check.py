"""Ask every service the integration reads whether it still answers as expected.

Run daily by the Live check workflow, which files an issue when a service
fails, and by hand with ``mise run live-check``. Each service is asked as
the integration asks it, through the integration's own clients, about
public offices or whole lists; the outages read must mostly be readable.

A service that is down is told apart from one that changed: only the latter
needs a fix here. Exits with 1 if a service answered otherwise than expected,
with 3 if an operator's service is only down, and with 0 otherwise. GUGiK
being down does not count, as it does not answer GitHub's runners, unless
services are chosen with ``--only``.

Usage: live_check.py [--report FILE] [--only SERVICE ...]
"""

import argparse
import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from http import HTTPStatus
from pathlib import Path
import re
import sys
import time

from aiohttp import ClientError, ClientResponseError, ClientSession, TCPConnector
from homeassistant.util.ssl import client_context

from custom_components.poland_power_outages.const import TIMEZONE, USER_AGENT
from custom_components.poland_power_outages.geocoding import (
    GeocoderError,
    GugikGeocoder,
)
from custom_components.poland_power_outages.models import OutageKind
from custom_components.poland_power_outages.operators.enea.api import (
    EneaClient,
    EneaConnectionError,
)
from custom_components.poland_power_outages.operators.energa.api import (
    EnergaClient,
    EnergaConnectionError,
)
from custom_components.poland_power_outages.operators.pge.api import (
    PgeDystrybucjaClient,
    PgeDystrybucjaConnectionError,
)
from custom_components.poland_power_outages.operators.stoen.api import (
    StoenClient,
    StoenConnectionError,
)
from custom_components.poland_power_outages.operators.tauron.api import (
    TauronClient,
    TauronConnectionError,
)
from custom_components.poland_power_outages.plots import PlotFinder, PlotFinderError

TIMEOUT = 120.0
ENEA_DISTRICT = 7
TAURON_CITY = ("Katowice", "0937474")
OFFICE = "Warszawa, Plac Bankowy 3/5"
GUGIK = "GUGiK geocoder and land register"
EXIT_FAILED = 1
EXIT_DOWN = 3
_CONNECTION_ERRORS = (
    PgeDystrybucjaConnectionError,
    TauronConnectionError,
    EnergaConnectionError,
    EneaConnectionError,
    StoenConnectionError,
)
_CLIENT_ERROR = re.compile(r"\bHTTP 4\d\d\b")


class CheckFailedError(Exception):
    """A service answered, but not as expected."""


def _expect(condition: object, message: str) -> None:
    if not condition:
        raise CheckFailedError(message)


def _readable(read: int, skipped: int) -> str:
    _expect(read >= skipped, f"{skipped} of {read + skipped} outages unreadable")
    return f"{read} outages" + (f", {skipped} unreadable" if skipped else "")


async def check_pge(session: ClientSession) -> str:
    """Read PGE Dystrybucja's national feed."""
    feed = await PgeDystrybucjaClient(
        session, user_agent=USER_AGENT
    ).async_get_outages()
    _expect(feed.outages, "the national feed lists no outage")
    return _readable(len(feed.outages), feed.skipped)


async def check_tauron(session: ClientSession) -> str:
    """Find a city in TAURON's register and read its commune's outages."""
    client = TauronClient(session, user_agent=USER_AGENT)
    city = await client.async_get_city(*TAURON_CITY)
    now = datetime.now(TIMEZONE)
    found = await client.async_get_commune_outages(
        city, start=now - timedelta(days=1), end=now + timedelta(days=60)
    )
    _expect(found.in_service_area, f"{TAURON_CITY[0]} is outside TAURON's area")
    return f"{TAURON_CITY[0]}: " + _readable(len(found.outages), found.skipped)


async def check_energa(session: ClientSession) -> str:
    """Find the list's version on Energa's page and read the list."""
    client = EnergaClient(session, user_agent=USER_AGENT)
    version = await client.async_get_version()
    _expect(version, "the outages page names no version of the list")
    feed = await client.async_get_feed(version)
    _expect(feed.outages, "the list has no outage")
    return _readable(len(feed.outages), feed.skipped)


async def check_enea(session: ClientSession) -> str:
    """Read a district's planned outages and failures, and search."""
    client = EneaClient(session, user_agent=USER_AGENT)
    planned = await client.async_get_outages(ENEA_DISTRICT, OutageKind.PLANNED)
    failures = await client.async_get_outages(ENEA_DISTRICT, OutageKind.FAILURE)
    _expect(planned.outages, "the district lists no planned outage")
    _expect(
        all(outage.kind is OutageKind.PLANNED for outage in planned.outages),
        "the page of planned outages lists failures",
    )
    await client.async_search("Poznań")
    return (
        "planned "
        + _readable(len(planned.outages), planned.skipped)
        + (f"; failures {_readable(len(failures.outages), failures.skipped)}")
    )


async def check_stoen(session: ClientSession) -> str:
    """Read Stoen's planned outages and failures."""
    found = await StoenClient(session, user_agent=USER_AGENT).async_get_outages()
    return _readable(len(found.outages), found.skipped)


async def check_gugik(session: ClientSession) -> str:
    """Geocode a public office and find the plot under it."""
    found = await GugikGeocoder(session).async_find(OFFICE)
    place = next((place for place in found if place.exact), None)
    if place is None or place.latitude is None or place.longitude is None:
        raise CheckFailedError(f"{OFFICE} is not found")
    plot = await PlotFinder(session).async_find(place.latitude, place.longitude)
    if plot is None:
        raise CheckFailedError(f"no plot under {OFFICE}")
    return f"{place.name}, plot {plot.number}"


CHECKS: dict[str, Callable[[ClientSession], Awaitable[str]]] = {
    "PGE Dystrybucja": check_pge,
    "TAURON Dystrybucja": check_tauron,
    "Energa Operator": check_energa,
    "Enea Operator": check_enea,
    "Stoen Operator": check_stoen,
    GUGIK: check_gugik,
}
SERVICES = {
    "pge": "PGE Dystrybucja",
    "tauron": "TAURON Dystrybucja",
    "energa": "Energa Operator",
    "enea": "Enea Operator",
    "stoen": "Stoen Operator",
    "gugik": GUGIK,
}
"""What ``--only`` takes, by the names in the report."""


class Status(Enum):
    """How a check ended, as marked in the report."""

    OK = "✅"
    DOWN = "⚠️"
    """No answer, a server error or a maintenance page: nothing to fix here."""

    FAILED = "❌"


def failure_status(err: Exception) -> Status:
    """Tell a service that is down from one that answers otherwise.

    A 4xx answer is not an outage: the address or the request may have changed.
    """
    if isinstance(err, GeocoderError | PlotFinderError):
        cause = err.__cause__
        if isinstance(cause, ClientResponseError):
            down = cause.status >= HTTPStatus.INTERNAL_SERVER_ERROR
        else:
            down = isinstance(cause, TimeoutError | ClientError)
    elif isinstance(err, _CONNECTION_ERRORS):
        down = _CLIENT_ERROR.search(str(err)) is None
    else:
        down = isinstance(err, TimeoutError)
    return Status.DOWN if down else Status.FAILED


@dataclass(frozen=True, slots=True)
class Result:
    """How one service answered."""

    service: str
    status: Status
    details: str
    seconds: float


async def run_check(
    session: ClientSession,
    service: str,
    check: Callable[[ClientSession], Awaitable[str]],
) -> Result:
    """Run one check, catching whatever it raises."""
    started = time.monotonic()
    try:
        async with asyncio.timeout(TIMEOUT):
            details = await check(session)
    except Exception as err:  # noqa: BLE001
        return Result(
            service,
            status=failure_status(err),
            details=f"{type(err).__name__}: {err}",
            seconds=time.monotonic() - started,
        )
    return Result(
        service,
        status=Status.OK,
        details=details,
        seconds=time.monotonic() - started,
    )


async def run_all(
    checks: dict[str, Callable[[ClientSession], Awaitable[str]]],
) -> list[Result]:
    """Run every check, one after another, with Home Assistant's TLS settings."""
    async with ClientSession(connector=TCPConnector(ssl=client_context())) as session:
        return [
            await run_check(session, service, check)
            for service, check in checks.items()
        ]


def render(results: list[Result], moment: datetime) -> str:
    """Return the results as a Markdown report."""
    failed = sum(result.status is Status.FAILED for result in results)
    down = sum(result.status is Status.DOWN for result in results)
    counts = [f"{failed} failed"] * bool(failed) + [f"{down} down"] * bool(down)
    summary = (
        f"Of {len(results)} services, {' and '.join(counts)}"
        if counts
        else f"All {len(results)} services answer"
    )
    lines = [
        f"**{summary}** ({moment:%Y-%m-%d %H:%M} Warsaw time).",
        "",
        "| Service | Result | Details | Time |",
        "| --- | --- | --- | --- |",
    ]
    for result in results:
        details = result.details.replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {result.service} | {result.status.value} | {details} "
            f"| {result.seconds:.1f} s |"
        )
    return "\n".join(lines) + "\n"


def exit_code(results: list[Result], *, chosen: bool = False) -> int:
    """Return what the results mean to the workflow, or to whoever chose them."""
    if any(result.status is Status.FAILED for result in results):
        return EXIT_FAILED
    if any(r.status is Status.DOWN and (chosen or r.service != GUGIK) for r in results):
        return EXIT_DOWN
    return 0


def main() -> int:
    """Run the checks, print and save the report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", type=Path, help="also write the report here")
    parser.add_argument(
        "--only", nargs="+", choices=SERVICES, help="ask only these services"
    )
    arguments = parser.parse_args()
    names = [SERVICES[key] for key in arguments.only or ()] or list(CHECKS)
    results = asyncio.run(run_all({name: CHECKS[name] for name in names}))
    report = render(results, datetime.now(TIMEZONE))
    sys.stdout.write(report)
    if arguments.report:
        arguments.report.write_text(report, encoding="utf-8")
    return exit_code(results, chosen=bool(arguments.only))


if __name__ == "__main__":
    sys.exit(main())
