"""Tests for the notifications blueprint."""

from pathlib import Path
import shutil
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.automation import DOMAIN as AUTOMATION
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_mock_service

from custom_components.poland_power_outages.const import DOMAIN, EVENT_OUTAGE

from .conftest import get_state

SOURCE = (
    Path(__file__).parents[1]
    / "blueprints/automation/poland_power_outages/outage_notifications.yaml"
)
PATH = "poland_power_outages/outage_notifications.yaml"

PLANNED = {
    "event_type": "planned_outage_announced",
    "device_id": None,
    "entry_id": "entry",
    "location": "Pino Guowo 33",
    "outage_id": "900001",
    "kind": "planned",
    "proximity": "address",
    "start": "2026-12-05T08:00:00+01:00",
    "end": "2026-12-05T14:00:00+01:00",
    "windows": [
        {"start": "2026-12-05T08:00:00+01:00", "end": "2026-12-05T14:00:00+01:00"}
    ],
    "description": "Pino Guowo 30-40",
}

FAILURE = PLANNED | {
    "event_type": "failure_reported",
    "outage_id": "641927",
    "kind": "failure",
    "proximity": "street",
    "start": "2026-11-30T07:52:00+01:00",
    "end": "2026-11-30T09:00:00+01:00",
    "windows": [
        {"start": "2026-11-30T07:52:00+01:00", "end": "2026-11-30T09:00:00+01:00"}
    ],
}


@pytest.fixture
def hass_config_dir(hass_tmp_config_dir: str) -> str:
    target = Path(hass_tmp_config_dir) / "blueprints/automation" / PATH
    target.parent.mkdir(parents=True)
    shutil.copy(SOURCE, target)
    return hass_tmp_config_dir


@pytest.fixture(autouse=True)
async def warsaw(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Warsaw")
    freezer.move_to("2026-11-30T07:30:00+00:00")


def add_phone(hass: HomeAssistant, name: str) -> str:
    entry = MockConfigEntry(domain="mobile_app", title=name)
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("mobile_app", name)},
        name=name,
    )
    return device.id


@pytest.fixture
def pixel(hass: HomeAssistant) -> str:
    return add_phone(hass, "Pixel 9")


@pytest.fixture
def pixel_calls(hass: HomeAssistant) -> list[ServiceCall]:
    calls: list[ServiceCall] = async_mock_service(hass, "notify", "mobile_app_pixel_9")
    return calls


@pytest.fixture
def persistent_calls(hass: HomeAssistant) -> list[ServiceCall]:
    calls: list[ServiceCall] = async_mock_service(
        hass, "persistent_notification", "create"
    )
    return calls


async def setup_blueprint(hass: HomeAssistant, **inputs: Any) -> None:  # noqa: ANN401
    assert await async_setup_component(
        hass,
        AUTOMATION,
        {
            AUTOMATION: {
                "id": "outage_notifications",
                "alias": "Outage notifications",
                "use_blueprint": {"path": PATH, "input": inputs},
            }
        },
    )
    await hass.async_block_till_done()
    assert get_state(hass, "automation.outage_notifications").state == "on"


async def fire(hass: HomeAssistant, data: dict[str, Any]) -> None:
    hass.bus.async_fire(EVENT_OUTAGE, data)
    await hass.async_block_till_done()


def sent(calls: list[ServiceCall]) -> list[tuple[str, str]]:
    return [(call.data["title"], call.data["message"]) for call in calls]


async def test_planned_outage(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, notify_device=[pixel], language="en")
    await fire(hass, PLANNED)
    assert sent(pixel_calls) == [
        ("Planned power outage – Pino Guowo 33", "05.12 08:00–14:00.\nPino Guowo 30-40")
    ]
    assert pixel_calls[0].data["data"] == {
        "tag": "outage-900001",
        "group": "poland-power-outages",
        "priority": "normal",
        "ttl": 0,
        "push": {"interruption-level": "active"},
    }


async def test_failure_is_time_sensitive(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, notify_device=[pixel])
    await fire(hass, FAILURE)
    assert sent(pixel_calls) == [
        (
            "Awaria zasilania – Pino Guowo 33",
            "Przewidywany powrót prądu: 09:00 (cała ulica).\nPino Guowo 30-40",
        )
    ]
    assert pixel_calls[0].data["data"]["priority"] == "high"
    assert pixel_calls[0].data["data"]["push"] == {
        "interruption-level": "time-sensitive"
    }


@pytest.mark.parametrize(
    ("data", "language", "title"),
    [
        (PLANNED, "pl", "Planowane wyłączenie prądu"),
        (FAILURE, "en", "Power failure"),
        (
            PLANNED | {"event_type": "outage_rescheduled"},
            "pl",
            "Zmiana terminu wyłączenia",
        ),
        (PLANNED | {"event_type": "outage_revoked"}, "en", "Outage cancelled"),
        (PLANNED | {"event_type": "outage_cleared"}, "pl", "Wyłączenie zakończone"),
        (
            FAILURE | {"event_type": "outage_cleared"},
            "en",
            "Failure cleared ahead of time",
        ),
        (
            PLANNED | {"event_type": "planned_outage_reminder"},
            "pl",
            "Przypomnienie o wyłączeniu prądu",
        ),
    ],
)
async def test_titles(
    hass: HomeAssistant,
    pixel: str,
    pixel_calls: list[ServiceCall],
    data: dict[str, Any],
    language: str,
    title: str,
) -> None:
    await setup_blueprint(hass, notify_device=[pixel], language=language)
    await fire(hass, data)
    assert pixel_calls[0].data["title"] == f"{title} – Pino Guowo 33"


async def test_every_window(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, notify_device=[pixel], language="en")
    await fire(
        hass,
        PLANNED
        | {
            "end": "2026-12-06T13:00:00+01:00",
            "windows": [
                {
                    "start": "2026-12-05T08:00:00+01:00",
                    "end": "2026-12-05T12:00:00+01:00",
                },
                {
                    "start": "2026-12-06T08:00:00+01:00",
                    "end": "2026-12-06T13:00:00+01:00",
                },
            ],
        },
    )
    assert sent(pixel_calls)[0][1] == (
        "05.12 08:00–12:00, 06.12 08:00–13:00.\nPino Guowo 30-40"
    )


async def test_without_windows_from_an_earlier_integration(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, notify_device=[pixel], language="en")
    data = PLANNED | {"end": "2026-12-06T13:00:00+01:00"}
    del data["windows"]
    await fire(hass, data)
    assert sent(pixel_calls)[0][1] == "05.12 08:00–06.12 13:00.\nPino Guowo 30-40"


async def test_without_a_description(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, notify_device=[pixel], language="en")
    await fire(hass, PLANNED | {"description": ""})
    assert sent(pixel_calls)[0][1] == "05.12 08:00–14:00."


async def test_rescheduled(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, notify_device=[pixel], language="en")
    await fire(
        hass,
        PLANNED
        | {
            "event_type": "outage_rescheduled",
            "proximity": "same_street",
            "previous_start": "2026-12-04T08:00:00+01:00",
        },
    )
    assert sent(pixel_calls)[0][1] == (
        "05.12 08:00–14:00 (same street) (was 04.12 08:00).\nPino Guowo 30-40"
    )


async def test_reminder_is_about_its_own_window(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    pixel: str,
    pixel_calls: list[ServiceCall],
) -> None:
    freezer.move_to("2026-12-05T19:00:00+00:00")
    await setup_blueprint(hass, notify_device=[pixel], language="en")
    await fire(
        hass,
        PLANNED
        | {
            "event_type": "planned_outage_reminder",
            "start": "2026-12-06T08:00:00+01:00",
            "end": "2026-12-06T13:00:00+01:00",
            "windows": [
                {
                    "start": "2026-12-05T08:00:00+01:00",
                    "end": "2026-12-05T12:00:00+01:00",
                },
                {
                    "start": "2026-12-06T08:00:00+01:00",
                    "end": "2026-12-06T13:00:00+01:00",
                },
            ],
        },
    )
    assert sent(pixel_calls)[0][1] == (
        "06.12 08:00–13:00. Starts in 12 h.\nPino Guowo 30-40"
    )
    assert pixel_calls[0].data["data"]["tag"] == "outage-reminder-900001"


async def test_every_phone(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    iphone = add_phone(hass, "iPhone (Anna)")
    iphone_calls = async_mock_service(hass, "notify", "mobile_app_iphone_anna")
    await setup_blueprint(hass, notify_device=[pixel, iphone])
    await fire(hass, PLANNED)
    assert len(pixel_calls) == len(iphone_calls) == 1


async def test_one_phone_from_an_earlier_version(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, notify_device=pixel)
    await fire(hass, PLANNED)
    assert len(pixel_calls) == 1


async def test_no_phone(
    hass: HomeAssistant, persistent_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, persistent=True, language="en")
    await fire(hass, PLANNED)
    assert sent(persistent_calls) == [
        ("Planned power outage – Pino Guowo 33", "05.12 08:00–14:00.\nPino Guowo 30-40")
    ]
    assert persistent_calls[0].data["notification_id"] == (
        "poland_power_outages_outage-900001"
    )


async def test_removed_phone_is_skipped(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(hass, notify_device=["0123456789abcdef", pixel])
    await fire(hass, PLANNED)
    assert len(pixel_calls) == 1


async def test_unreachable_phone_keeps_nothing_else_out(
    hass: HomeAssistant,
    pixel: str,
    persistent_calls: list[ServiceCall],
) -> None:
    own_calls = async_mock_service(hass, "test", "announce")
    await setup_blueprint(
        hass,
        notify_device=[pixel],
        persistent=True,
        custom_actions=[{"action": "test.announce"}],
    )
    await fire(hass, PLANNED)
    assert len(persistent_calls) == len(own_calls) == 1


async def test_actions_of_your_own(hass: HomeAssistant) -> None:
    own_calls = async_mock_service(hass, "test", "announce")
    await setup_blueprint(
        hass,
        language="en",
        custom_actions=[
            {
                "action": "test.announce",
                "data": {
                    "text": "{{ title }}: {{ message }}",
                    "tag": "{{ tag }}",
                    "failure": "{{ failure }}",
                    "reminder": "{{ reminder }}",
                    "location": "{{ location }}",
                    "outage": "{{ event.outage_id }}",
                },
            }
        ],
    )
    await fire(hass, FAILURE)
    assert own_calls[0].data == {
        "text": "Power failure: Power expected back: 09:00 (whole street).\n"
        "Pino Guowo 30-40",
        "tag": "outage-641927",
        "failure": True,
        "reminder": False,
        "location": "Pino Guowo 33",
        "outage": 641927,
    }


async def test_location_is_the_address_device(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Pino Guowo 33")
    entry.add_to_hass(hass)
    registry = dr.async_get(hass)
    address = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name="Pino Guowo 33",
    )
    registry.async_update_device(address.id, name_by_user="Home")
    await setup_blueprint(hass, notify_device=[pixel], language="en")
    await fire(hass, PLANNED | {"device_id": address.id})
    assert pixel_calls[0].data["title"] == "Planned power outage – Home"


async def test_only_chosen_addresses_and_news(
    hass: HomeAssistant, pixel: str, pixel_calls: list[ServiceCall]
) -> None:
    await setup_blueprint(
        hass,
        notify_device=[pixel],
        addresses=["chosen"],
        event_types=["failure_reported"],
    )
    await fire(hass, FAILURE | {"device_id": "another"})
    await fire(hass, PLANNED | {"device_id": "chosen"})
    assert pixel_calls == []
    await fire(hass, FAILURE | {"device_id": "chosen"})
    assert len(pixel_calls) == 1
