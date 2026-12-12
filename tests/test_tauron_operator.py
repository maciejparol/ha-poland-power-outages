"""Tests for TAURON Dystrybucja as an operator."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, patch

from aiohttp import ClientSession
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, issue_registry as ir
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.poland_power_outages.const import (
    DEFAULT_OPTIONS,
    DOMAIN,
    TIMEZONE,
)
from custom_components.poland_power_outages.matching import Location, Proximity
from custom_components.poland_power_outages.operators import Area, AreaKind, Coverage
from custom_components.poland_power_outages.operators.tauron.api import (
    TauronClient,
    TauronNotFoundError,
)
from custom_components.poland_power_outages.operators.tauron.models import (
    TauronCity,
    TauronOutageList,
    TauronStreet,
)
from custom_components.poland_power_outages.operators.tauron.operator import Tauron

from .conftest import get_state, load_fixture, setup_entry

AT_ADDRESS = "89f41d39-6cdb-4063-a9dc-c0ebcdc4a248"
LIPOWA = "8c2d6f0a-5b7e-4d1c-a3f2-9e4b1c7d2a10"
FAILURE_NEARBY = "3b0e4c55-41f6-4a52-9d0a-6f1c2f7d9e01"
BRZOZOWO = "d1f5a3b2-7c4e-4f8a-b6d9-2e0c8a1f3b57"
# 2026-12-04 11:00 in Warsaw: the outage at Kruczka 2 is in progress.
DURING_OUTAGE = "2026-12-04T10:00:00+00:00"

KRUCZKA_2 = Location(
    city="Wyrzyki Dolne",
    city_id="9000731",
    street="Jana Kruczka",
    street_id="90417",
    house_number="2",
)


def answer(name: str) -> TauronOutageList:
    return TauronOutageList.from_api(
        load_fixture(f"tauron/{name}.json"), datetime.now(TIMEZONE)
    )


@dataclass
class Service:
    """The mocked methods of TAURON's client."""

    city: AsyncMock
    street: AsyncMock
    address: AsyncMock
    commune: AsyncMock


@pytest.fixture
def service() -> Iterator[Service]:
    """Answer as TAURON's service does for Wyrzyki Dolne, Jana Kruczka 2."""

    async def commune(*_args: Any, **_kwargs: Any) -> TauronOutageList:  # noqa: ANN401
        return answer("address_outages")

    with (
        patch.object(
            TauronClient,
            "async_get_city",
            autospec=True,
            return_value=TauronCity.from_api(load_fixture("tauron/city.json")),
        ) as city,
        patch.object(
            TauronClient,
            "async_get_street",
            autospec=True,
            return_value=TauronStreet.from_api(load_fixture("tauron/street.json")),
        ) as street,
        patch.object(
            TauronClient,
            "async_get_address_outages",
            autospec=True,
            return_value=answer("address_outages"),
        ) as address,
        patch.object(
            TauronClient,
            "async_get_commune_outages",
            autospec=True,
            side_effect=commune,
        ) as commune_mock,
    ):
        yield Service(city, street, address, commune_mock)


@pytest.fixture
def operator() -> Tauron:
    return Tauron(AsyncMock(spec=ClientSession), "Test/1.0")


async def test_watch(operator: Tauron, service: Service) -> None:
    watch = operator.watch(KRUCZKA_2, {})
    report = await watch.async_update()

    assert [(m.outage.id, m.proximity) for m in report.outages] == [
        (AT_ADDRESS, Proximity.ADDRESS),
        (LIPOWA, Proximity.SAME_LOCALITY),
        (FAILURE_NEARBY, Proximity.SAME_COMMUNE),
        (BRZOZOWO, Proximity.SAME_COMMUNE),
    ]
    assert report.coverage is Coverage.SERVED
    assert report.area == Area("Wyrzyki", AreaKind.COMMUNE)
    assert report.page == (
        "https://www.tauron-dystrybucja.pl/wylaczenia?city=Wyrzyki+Dolne&gaid=90731"
    )
    assert report.published == 4
    at_address = report.outages[0].outage
    assert at_address.description.startswith("Wyrzyki Dolne: Kruczka 2-2a")
    assert not at_address.revoked
    assert at_address.addresses == ()
    # The house number is sent once, to find the address point.
    assert service.address.call_args.args[1:] == (
        service.city.return_value,
        service.street.return_value,
        "2",
    )


async def test_resumes_without_the_register(operator: Tauron, service: Service) -> None:
    watch = operator.watch(KRUCZKA_2, {})
    await watch.async_update()
    assert watch.state["address_point_id"] == 7001234

    resumed = operator.watch(KRUCZKA_2, watch.state)
    report = await resumed.async_update()
    assert service.city.await_count == 1
    assert service.address.await_count == 1
    assert report.outages[0].proximity is Proximity.ADDRESS


async def test_corrupt_state_is_found_again(operator: Tauron, service: Service) -> None:
    watch = operator.watch(KRUCZKA_2, {"city": {"name": "x"}})
    await watch.async_update()
    assert service.city.await_count == 1


async def test_commune_is_shared(
    operator: Tauron, service: Service, freezer: FrozenDateTimeFactory
) -> None:
    neighbour = Location(city="Wyrzyki Dolne", city_id="9000731", house_number="7")
    await operator.watch(KRUCZKA_2, {}).async_update()
    await operator.watch(neighbour, {}).async_update()
    assert service.commune.await_count == 1

    freezer.tick(300)
    await operator.watch(neighbour, {}).async_update()
    assert service.commune.await_count == 2


async def test_village_without_streets(operator: Tauron, service: Service) -> None:
    village = Location(city="Wyrzyki Dolne", city_id="9000731", house_number="7")
    report = await operator.watch(village, {}).async_update()
    assert not service.street.called
    assert not service.address.called
    proximities = {m.outage.id: m.proximity for m in report.outages}
    assert proximities[AT_ADDRESS] is Proximity.UNCERTAIN


async def test_street_not_in_register(operator: Tauron, service: Service) -> None:
    """The text still names the street, by its surname."""
    service.street.side_effect = TauronNotFoundError("enum/geo/street")
    report = await operator.watch(KRUCZKA_2, {}).async_update()
    assert not service.address.called
    assert report.outages[0].outage.id == AT_ADDRESS
    assert report.outages[0].proximity is Proximity.ADDRESS


async def test_not_in_register(operator: Tauron, service: Service) -> None:
    service.city.side_effect = TauronNotFoundError("enum/geo/city")
    report = await operator.watch(KRUCZKA_2, {}).async_update()
    assert report.coverage is Coverage.NOT_SERVED
    assert report.outages == ()
    assert not service.commune.called


async def test_outside_the_area(operator: Tauron, service: Service) -> None:
    service.commune.side_effect = None
    service.commune.return_value = answer("not_served")
    report = await operator.watch(KRUCZKA_2, {}).async_update()
    assert report.coverage is Coverage.NOT_SERVED


async def test_without_codes(operator: Tauron, service: Service) -> None:
    unknown = Location(city="Wyrzyki Dolne", city_id=None)
    report = await operator.watch(unknown, {}).async_update()
    assert report.coverage is Coverage.NOT_SERVED
    assert await operator.async_serves(unknown) is None
    assert not service.city.called


async def test_serves(operator: Tauron, service: Service) -> None:
    assert await operator.async_serves(KRUCZKA_2) is True
    service.commune.side_effect = None
    service.commune.return_value = answer("not_served")
    operator.communes = type(operator.communes)(operator.client)
    assert await operator.async_serves(KRUCZKA_2) is False
    service.city.side_effect = TauronNotFoundError("enum/geo/city")
    assert await operator.async_serves(KRUCZKA_2) is False


async def test_check(operator: Tauron) -> None:
    with patch.object(TauronClient, "async_check", autospec=True) as check:
        await operator.async_check()
    assert check.called


async def test_watched_in_home_assistant(
    hass: HomeAssistant,
    warsaw: None,
    freezer: FrozenDateTimeFactory,
    service: Service,
) -> None:
    freezer.move_to(DURING_OUTAGE)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Wyrzyki Dolne, Jana Kruczka 2",
        data={
            "operator": "tauron",
            "city": "Wyrzyki Dolne",
            "city_id": "9000731",
            "commune_id": "901701",
            "street": "Jana Kruczka",
            "street_id": "90417",
            "house_number": "2",
        },
        options=dict(DEFAULT_OPTIONS),
    )
    await setup_entry(hass, entry)

    outage = get_state(hass, "binary_sensor.wyrzyki_dolne_jana_kruczka_2_power_outage")
    assert outage.state == "on"
    assert outage.attributes["outage_id"] == AT_ADDRESS
    assert outage.attributes["proximity"] == "address"
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device is not None
    assert device.manufacturer == "TAURON Dystrybucja"
    assert device.model == "Wyrzyki"
    assert device.configuration_url is not None
    assert device.configuration_url.endswith("?city=Wyrzyki+Dolne&gaid=90731")
    assert not ir.async_get(hass).async_get_issue(
        DOMAIN, f"not_served_{entry.entry_id}"
    )

    registry = dr.async_get(hass)
    registry.async_update_device(device.id, model=None, configuration_url=None)
    freezer.tick(300)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    synced = registry.async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert synced is not None
    assert synced.model == "Wyrzyki"
    assert synced.configuration_url is not None
    assert synced.configuration_url.endswith("?city=Wyrzyki+Dolne&gaid=90731")


async def test_reconfigured_address_is_looked_up_again(
    hass: HomeAssistant,
    warsaw: None,
    freezer: FrozenDateTimeFactory,
    service: Service,
) -> None:
    freezer.move_to(DURING_OUTAGE)
    data = {
        "operator": "tauron",
        "city": "Wyrzyki Dolne",
        "city_id": "9000731",
        "street": "Jana Kruczka",
        "street_id": "90417",
        "house_number": "2",
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Wyrzyki Dolne, Jana Kruczka 2",
        unique_id="9000731-90417-2",
        data=data,
        options=dict(DEFAULT_OPTIONS),
    )
    await setup_entry(hass, entry)
    assert service.city.await_count == 1

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert service.city.await_count == 1

    hass.config_entries.async_update_entry(
        entry,
        unique_id="9000999--3",
        data=data
        | {
            "city": "Kępa",
            "city_id": "9000999",
            "street": None,
            "street_id": None,
            "house_number": "3",
        },
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert service.city.await_count == 2
    assert service.city.call_args.args[1:] == ("Kępa", "9000999")
    assert entry.runtime_data.data.outages == ()


async def test_not_served_in_home_assistant(
    hass: HomeAssistant,
    warsaw: None,
    freezer: FrozenDateTimeFactory,
    service: Service,
) -> None:
    freezer.move_to(DURING_OUTAGE)
    service.city.side_effect = TauronNotFoundError("enum/geo/city")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Kępa 3",
        data={"operator": "tauron", "city": "Kępa", "city_id": "9000999"},
        options=dict(DEFAULT_OPTIONS),
    )
    await setup_entry(hass, entry)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"not_served_{entry.entry_id}")
    assert issue is not None
    assert issue.translation_placeholders == {
        "location": "Kępa 3",
        "operator": "TAURON Dystrybucja",
    }
    assert get_state(hass, "binary_sensor.kepa_3_power_outage").state == "off"
