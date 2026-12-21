"""Tests for the client of Enea Operator's outage pages."""

from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poland_power_outages.models import OutageKind
from custom_components.poland_power_outages.operators import OperatorBlockedError
from custom_components.poland_power_outages.operators.enea.api import (
    EneaClient,
    EneaConnectionError,
    EneaResponseError,
)
from custom_components.poland_power_outages.operators.enea.const import (
    PRINT_URL,
    SEARCH_URL,
)

from .conftest import FIXTURES


def page(name: str) -> str:
    return (FIXTURES / f"enea/{name}.html").read_text(encoding="utf-8")


async def test_planned_and_failures(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(
        PRINT_URL, params={"rejon": "7", "page": "awarie"}, text=page("failures")
    )
    aioclient_mock.get(PRINT_URL, params={"rejon": "7"}, text=page("planned"))
    client = EneaClient(mocked_session, user_agent="Test/1.0")
    planned = await client.async_get_outages(7, OutageKind.PLANNED)
    failures = await client.async_get_outages(7, OutageKind.FAILURE)
    assert len(planned.outages) == 3
    assert len(failures.outages) == 2
    headers = aioclient_mock.mock_calls[0][3]
    assert headers["User-Agent"] == "Test/1.0"


async def test_each_request_in_a_session_of_its_own(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    """The site shows the list viewed last in a session: never share one."""
    aioclient_mock.get(PRINT_URL, text=page("planned"))
    client = EneaClient(mocked_session)
    with pytest.MonkeyPatch.context() as patch:
        sent: list[Any] = []
        get = mocked_session.get

        def spy(*args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
            sent.append(kwargs.get("cookies"))
            return get(*args, **kwargs)

        patch.setattr(mocked_session, "get", spy)
        await client.async_get_outages(7, OutageKind.PLANNED)
        await client.async_get_outages(7, OutageKind.PLANNED)
    first, second = (cookies["PHPSESSID"] for cookies in sent)
    assert first != second


async def test_check(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(PRINT_URL, text=page("failures"))
    await EneaClient(mocked_session).async_check()


async def test_search(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(
        SEARCH_URL,
        params={"rejon": "7", "term": "Pino Guowo"},
        json=[
            {"id": "1cbcc72c", "label": "Pino Guowo, 2026-12-04: Pino Guowo: ul. A 1."},
            {"id": 5, "label": None},
            "x",
        ],
    )
    aioclient_mock.get(
        SEARCH_URL,
        params={"rejon": "", "term": "Kukki"},
        json=[{"id": "0", "label": "[nie znaleziono...    ]"}],
    )
    client = EneaClient(mocked_session)
    assert await client.async_search("Pino Guowo", 7) == [
        "Pino Guowo, 2026-12-04: Pino Guowo: ul. A 1."
    ]
    assert await client.async_search("Kukki") == []


@pytest.mark.parametrize(
    ("response", "message"),
    [({"text": "<html>"}, "invalid JSON"), ({"json": {"id": 1}}, "unexpected")],
)
async def test_search_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    message: str,
) -> None:
    aioclient_mock.get(SEARCH_URL, **response)
    with pytest.raises(EneaResponseError, match=message):
        await EneaClient(mocked_session).async_search("Kukki")


@pytest.mark.parametrize(
    ("response", "error", "message"),
    [
        ({"status": 403}, OperatorBlockedError, "refused"),
        ({"status": 500}, EneaConnectionError, "HTTP 500"),
        ({"exc": TimeoutError()}, EneaConnectionError, "did not answer"),
        ({"exc": ClientError()}, EneaConnectionError, "ClientError"),
    ],
)
async def test_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    error: type[Exception],
    message: str,
) -> None:
    aioclient_mock.get(PRINT_URL, **response)
    with pytest.raises(error, match=message):
        await EneaClient(mocked_session).async_get_outages(7, OutageKind.PLANNED)


async def test_maintenance_page(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    """The page shown with HTTP 200 during maintenance is not an empty list."""
    aioclient_mock.get(PRINT_URL, text=page("maintenance"))
    aioclient_mock.get(SEARCH_URL, text=page("maintenance"))
    client = EneaClient(mocked_session)
    for kind in OutageKind:
        with pytest.raises(EneaConnectionError, match="maintenance"):
            await client.async_get_outages(7, kind)
    with pytest.raises(EneaConnectionError, match="maintenance"):
        await client.async_check()
    with pytest.raises(EneaConnectionError, match="maintenance"):
        await client.async_search("Kukki")
