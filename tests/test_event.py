"""Tests for outage news delivered through the event entity."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.poland_power_outages.const import DOMAIN, EVENT_OUTAGE
from custom_components.poland_power_outages.models import Outage
from custom_components.poland_power_outages.operators.energa.api import EnergaClient
from custom_components.poland_power_outages.operators.energa.models import EnergaFeed
from custom_components.poland_power_outages.operators.pge.feed import parse_outage

from .conftest import PINO_GUOWO_33, get_state

EVENT = "event.pino_guowo_33_outage_updates"
KUKKI_CHUSANY_100 = PINO_GUOWO_33 | {
    "city": "Kukki",
    "city_id": "9001181",
    "commune_id": "906101",
    "street": "Chusany",
    "street_id": "90452",
    "house_number": "100",
}


def planned(outage_id: str = "900001", **changes: Any) -> Outage:  # noqa: ANN401
    return parse_outage(
        {
            "id": outage_id,
            "type": 2,
            "regionIdentifier": "21",
            "regionName": "Trynina-Steno",
            "description": "Pino Guowo",
            "startAt": "2026-12-05 08:00:00",
            "stopAt": "2026-12-05 14:00:00",
            "addresses": [
                {
                    "numbers": "30-40",
                    "teryt": {
                        "cityName": "Pino Guowo",
                        "citySym": "9000625",
                        "communeCode": "903405",
                    },
                }
            ],
        }
        | changes
    )


async def poll(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def last_event(hass: HomeAssistant) -> dict[str, Any]:
    return dict(get_state(hass, EVENT).attributes)


async def test_first_download_is_a_baseline(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    assert get_state(hass, EVENT).state == "unknown"


async def test_lifecycle(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    feed_outages.append(planned())
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["event_type"] == "planned_outage_announced"
    assert event["outage_id"] == "900001"
    assert event["proximity"] == "address"
    assert event["start"] == "2026-12-05T08:00:00+01:00"
    assert event["windows"] == [
        {"start": "2026-12-05T08:00:00+01:00", "end": "2026-12-05T14:00:00+01:00"}
    ]

    feed_outages[-1] = planned(
        startAt="2026-12-06 08:00:00", stopAt="2026-12-06 12:00:00"
    )
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["event_type"] == "outage_rescheduled"
    assert event["start"] == "2026-12-06T08:00:00+01:00"
    assert event["previous_start"] == "2026-12-05T08:00:00+01:00"
    assert event["previous_windows"] == [
        {"start": "2026-12-05T08:00:00+01:00", "end": "2026-12-05T14:00:00+01:00"}
    ]

    feed_outages[-1] = planned(
        startAt="2026-12-06 08:00:00", stopAt="2026-12-06 12:00:00", revoked=True
    )
    await poll(hass, freezer)
    assert last_event(hass)["event_type"] == "outage_revoked"

    # The failure disappears before its expected end at 09:00.
    feed_outages[:] = [o for o in feed_outages if o.id != "641927"]
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["event_type"] == "outage_cleared"
    assert event["kind"] == "failure"
    assert get_state(hass, "binary_sensor.pino_guowo_33_power_outage").state == "off"


async def test_failure_reported(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    feed_outages.append(
        planned("900002", type=1, startAt="2026-11-30 08:33:00", stopAt=None)
    )
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["event_type"] == "failure_reported"
    assert event["end"] is None


async def test_every_window_of_an_outage(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    feed_outages.append(
        planned(
            "900009",
            dateRanges=[
                {"startAt": "2026-12-06 08:00:00", "stopAt": "2026-12-06 13:00:00"},
                {"startAt": "2026-12-05 08:00:00", "stopAt": "2026-12-05 12:00:00"},
            ],
        )
    )
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["start"] == "2026-12-05T08:00:00+01:00"
    assert event["end"] == "2026-12-06T13:00:00+01:00"
    assert event["windows"] == [
        {"start": "2026-12-05T08:00:00+01:00", "end": "2026-12-05T12:00:00+01:00"},
        {"start": "2026-12-06T08:00:00+01:00", "end": "2026-12-06T13:00:00+01:00"},
    ]


async def test_every_change_is_its_own_event(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    seen: list[str] = []

    # A callback runs in the event loop, in order; a plain function would run
    # in the executor, where the two appends can swap.
    @callback
    def record(event: Event[EventStateChangedData]) -> None:
        state = event.data["new_state"]
        if event.data["entity_id"] == EVENT and state is not None:
            seen.append(state.attributes["outage_id"])

    unsubscribe = hass.bus.async_listen(EVENT_STATE_CHANGED, record)
    feed_outages.extend([planned("900003"), planned("900004")])
    await poll(hass, freezer)
    unsubscribe()
    assert seen == ["900003", "900004"]


async def test_no_repeats_after_restart(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    feed_outages.append(planned())
    await poll(hass, freezer)
    assert last_event(hass)["event_type"] == "planned_outage_announced"
    fired_at = get_state(hass, EVENT).state

    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert get_state(hass, EVENT).state == fired_at


async def test_changed_preferences_start_a_new_baseline(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    hass.config_entries.async_update_entry(
        loaded_entry, options=loaded_entry.options | {"scope": "commune"}
    )
    await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    # Outages elsewhere in the commune are now reported, but they are not news.
    assert get_state(hass, EVENT).state == "unknown"


@pytest.mark.parametrize(
    ("unique_id", "data"),
    [
        ("9001181-90452-100", KUKKI_CHUSANY_100),
        ("9000625--33", PINO_GUOWO_33 | {"operator": "energa"}),
    ],
    ids=["another address", "another operator"],
)
async def test_reconfigured_entry_starts_a_new_baseline(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    unique_id: str,
    data: dict[str, Any],
) -> None:
    stored = hass_storage[f"{DOMAIN}.{loaded_entry.entry_id}"]
    assert list(stored["data"]["outages"]) == ["641927"]
    fired = bus_events(hass)

    hass.config_entries.async_update_entry(loaded_entry, unique_id=unique_id, data=data)
    with (
        patch.object(EnergaClient, "async_get_version", return_value=None),
        patch.object(
            EnergaClient,
            "async_get_feed",
            return_value=EnergaFeed((), 0, dt_util.now(), None),
        ),
    ):
        assert await hass.config_entries.async_reload(loaded_entry.entry_id)
        await hass.async_block_till_done()
    assert loaded_entry.runtime_data.data.outages == ()
    # The failure at the old address has not been cleared: it is not watched.
    assert fired == []


def bus_events(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Collect the outage events fired on the bus from now on."""
    fired: list[dict[str, Any]] = []

    @callback
    def record(event: Event) -> None:
        fired.append(dict(event.data))

    hass.bus.async_listen(EVENT_OUTAGE, record)
    return fired


async def test_events_are_also_on_the_bus(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    """One automation can listen to every address through the bus."""
    fired = bus_events(hass)
    feed_outages.append(planned())
    await poll(hass, freezer)

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, loaded_entry.entry_id), loaded_entry.entry_id
    )
    assert device is not None
    assert fired == [
        {
            "event_type": "planned_outage_announced",
            "device_id": device.id,
            "entry_id": loaded_entry.entry_id,
            "location": "Pino Guowo 33",
            **{k: v for k, v in last_event(hass).items() if k in fired[0]},
        }
    ]
    assert fired[0]["outage_id"] == "900001"


async def test_reminder_before_a_planned_outage(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    fired = bus_events(hass)
    feed_outages.append(
        planned("900005", startAt="2026-11-30 22:00:00", stopAt="2026-11-30 23:30:00")
    )
    await poll(hass, freezer)
    assert [event["event_type"] for event in fired] == ["planned_outage_announced"]

    # Twelve hours before 22:00 in Warsaw.
    freezer.move_to("2026-11-30T09:00:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    event = last_event(hass)
    assert event["event_type"] == "planned_outage_reminder"
    assert event["start"] == "2026-11-30T22:00:00+01:00"
    assert event["end"] == "2026-11-30T23:30:00+01:00"
    assert [event["event_type"] for event in fired][-1] == "planned_outage_reminder"

    # Neither the next download nor a restart repeats it.
    await poll(hass, freezer)
    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    await poll(hass, freezer)
    reminders = [e for e in fired if e["event_type"] == "planned_outage_reminder"]
    assert len(reminders) == 1


async def test_no_separate_reminder_for_a_late_announcement(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    """Announced within the reminder time, the announcement is enough."""
    fired = bus_events(hass)
    feed_outages.append(
        planned("900006", startAt="2026-11-30 15:00:00", stopAt="2026-11-30 16:00:00")
    )
    await poll(hass, freezer)
    await poll(hass, freezer)
    assert [event["event_type"] for event in fired] == ["planned_outage_announced"]


async def test_reminders_can_be_turned_off(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    hass.config_entries.async_update_entry(
        loaded_entry, options={**loaded_entry.options, "reminder_hours": 0}
    )
    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    fired = bus_events(hass)
    feed_outages.append(
        planned("900007", startAt="2026-11-30 22:00:00", stopAt="2026-11-30 23:00:00")
    )
    await poll(hass, freezer)
    freezer.move_to("2026-11-30T20:00:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert [event["event_type"] for event in fired] == ["planned_outage_announced"]


async def test_reminder_between_downloads(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    """A reminder is due at its time, not at the next download."""
    fired = bus_events(hass)
    # Polled at 08:35 in Warsaw; twelve hours before 20:37 is 08:37.
    feed_outages.append(
        planned("900008", startAt="2026-11-30 20:37:00", stopAt="2026-11-30 21:00:00")
    )
    await poll(hass, freezer)
    freezer.tick(timedelta(minutes=2))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert [event["event_type"] for event in fired] == [
        "planned_outage_announced",
        "planned_outage_reminder",
    ]
    assert last_event(hass)["event_type"] == "planned_outage_reminder"
