"""Tests for adding, changing and tuning a watched address."""

from collections.abc import Iterator
from dataclasses import replace
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import SOURCE_USER, ConfigFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.poland_power_outages.const import DEFAULT_OPTIONS, DOMAIN
from custom_components.poland_power_outages.geocoding import (
    GeocodedPlace,
    GeocoderError,
    GugikGeocoder,
    TooManyPlotsError,
)
from custom_components.poland_power_outages.operators.enea.operator import Enea
from custom_components.poland_power_outages.operators.energa.operator import Energa
from custom_components.poland_power_outages.operators.pge.api import (
    PgeDystrybucjaBlockedError,
    PgeDystrybucjaClient,
    PgeDystrybucjaConnectionError,
)
from custom_components.poland_power_outages.operators.pge.districts import DISTRICTS
from custom_components.poland_power_outages.operators.pge.operator import (
    PgeDystrybucja,
)
from custom_components.poland_power_outages.operators.stoen.operator import Stoen
from custom_components.poland_power_outages.operators.tauron.api import (
    TauronConnectionError,
)
from custom_components.poland_power_outages.operators.tauron.operator import Tauron
from custom_components.poland_power_outages.plots import Plot

from .conftest import load_fixture


def places(name: str) -> list[GeocodedPlace]:
    results = load_fixture(f"gugik/{name}.json")["results"] or {}
    found = [GeocodedPlace.from_api(results[key]) for key in sorted(results, key=int)]
    return [place for place in found if place is not None]


@pytest.fixture
def mock_geocoder() -> Iterator[AsyncMock]:
    with patch.object(GugikGeocoder, "async_search", autospec=True) as mock:
        yield mock


@pytest.fixture(autouse=True)
def mock_feed_check() -> Iterator[AsyncMock]:
    with patch.object(PgeDystrybucjaClient, "async_check", autospec=True) as mock:
        yield mock


@pytest.fixture(autouse=True)
def mock_pge_serves() -> Iterator[AsyncMock]:
    with patch.object(
        PgeDystrybucja, "async_serves", autospec=True, return_value=None
    ) as mock:
        yield mock


@pytest.fixture(autouse=True)
def mock_tauron_serves() -> Iterator[AsyncMock]:
    with patch.object(Tauron, "async_serves", autospec=True, return_value=None) as mock:
        yield mock


@pytest.fixture(autouse=True)
def mock_stoen_serves() -> Iterator[AsyncMock]:
    with patch.object(Stoen, "async_serves", autospec=True, return_value=None) as mock:
        yield mock


@pytest.fixture(autouse=True)
def mock_enea_serves() -> Iterator[AsyncMock]:
    with patch.object(Enea, "async_serves", autospec=True, return_value=None) as mock:
        yield mock


@pytest.fixture(autouse=True)
def mock_energa_serves() -> Iterator[AsyncMock]:
    with patch.object(Energa, "async_serves", autospec=True, return_value=None) as mock:
        yield mock


@pytest.fixture(autouse=True)
def mock_setup_entry() -> Iterator[AsyncMock]:
    with patch(
        "custom_components.poland_power_outages.async_setup_entry", return_value=True
    ) as mock:
        yield mock


async def start(hass: HomeAssistant) -> str:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return result["flow_id"]


async def choose_operator(
    hass: HomeAssistant, result: ConfigFlowResult
) -> ConfigFlowResult:
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "operator"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"operator": "pge"}
    )


async def test_single_match(hass: HomeAssistant, mock_geocoder: AsyncMock) -> None:
    mock_geocoder.return_value = places("village_house")
    flow_id = await start(hass)

    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    assert result["description_placeholders"] == {"address": "Pino Guowo 33"}
    result = await choose_operator(hass, result)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Pino Guowo 33"
    assert result["data"] == {
        "operator": "pge",
        "city": "Pino Guowo",
        "city_id": "9000625",
        "commune_id": "903405",
        "commune": "Stemin",
        "street": None,
        "street_id": None,
        "house_number": "33",
        "latitude": pytest.approx(16.60900),
        "longitude": pytest.approx(28.58900),
    }
    assert result["options"] == DEFAULT_OPTIONS
    assert result["result"].unique_id == "9000625--33"
    assert mock_geocoder.call_args.args[1:] == ("Pino Guowo 33",)


async def test_plot_under_the_house(
    hass: HomeAssistant, mock_geocoder: AsyncMock, plot_finder: AsyncMock
) -> None:
    plot_finder.side_effect = None
    plot_finder.return_value = Plot("903405_2.0001.83", "83")
    mock_geocoder.return_value = places("village_house")
    flow_id = await start(hass)

    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert (result["data"]["plot"], result["data"]["plot_id"]) == (
        "83",
        "903405_2.0001.83",
    )
    assert plot_finder.call_args.args[1:] == (
        pytest.approx(16.609),
        pytest.approx(28.589),
    )


async def test_no_plot_for_a_street(
    hass: HomeAssistant, mock_geocoder: AsyncMock, plot_finder: AsyncMock
) -> None:
    mock_geocoder.return_value = places("town_street")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Chyrno, Trikuty"}
    )
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert "plot" not in result["data"]
    assert not plot_finder.called


async def test_plot_without_an_address(
    hass: HomeAssistant, plot_finder: AsyncMock
) -> None:
    (village,) = places("village_house")
    plot = Plot("903405_2.0001.24/35", "24/35")
    with patch.object(
        GugikGeocoder,
        "_async_find_plots",
        autospec=True,
        return_value=[replace(village, house_number=None, plot=plot)],
    ) as find:
        flow_id = await start(hass)
        result = await hass.config_entries.flow.async_configure(
            flow_id, {"address": "Pino Guowo, dz. 24/35"}
        )
    assert find.call_args.args[1:] == ("Pino Guowo 24/35",)
    assert result["description_placeholders"] == {"address": "Pino Guowo, dz. 24/35"}
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Pino Guowo, dz. 24/35"
    assert result["data"]["house_number"] is None
    assert (result["data"]["plot"], result["data"]["plot_id"]) == (
        "24/35",
        "903405_2.0001.24/35",
    )
    assert result["result"].unique_id == "9000625-plot-903405_2.0001.24/35"
    assert not plot_finder.called


@pytest.mark.parametrize(
    ("answer", "error"),
    [
        ({"return_value": []}, "plot_not_found"),
        ({"side_effect": TooManyPlotsError(11)}, "too_many_plots"),
    ],
)
async def test_plot_errors(
    hass: HomeAssistant, answer: dict[str, Any], error: str
) -> None:
    with patch.object(GugikGeocoder, "_async_find_plots", autospec=True, **answer):
        flow_id = await start(hass)
        result = await hass.config_entries.flow.async_configure(
            flow_id, {"address": "Stemin, dz. 1"}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"address": error}


async def test_ambiguous_address(hass: HomeAssistant, mock_geocoder: AsyncMock) -> None:
    candidates = places("ambiguous_village")
    mock_geocoder.return_value = candidates
    flow_id = await start(hass)

    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Nowa Rakno 5"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "place"

    result = await hass.config_entries.flow.async_configure(flow_id, {"place": "1"})
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["city_id"] == candidates[1].city_id
    assert result["title"] == "Nowa Rakno 5"


async def test_similar_address_is_confirmed(
    hass: HomeAssistant, mock_geocoder: AsyncMock
) -> None:
    """A single match that is not exact is not taken without asking."""
    (place,) = places("village_house")
    mock_geocoder.return_value = [replace(place, exact=False)]
    flow_id = await start(hass)

    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 3"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "place"

    result = await hass.config_entries.flow.async_configure(flow_id, {"place": "0"})
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Pino Guowo 33"


async def test_district_alone(hass: HomeAssistant, mock_geocoder: AsyncMock) -> None:
    """The geocoder does not know districts of Łódź, which the feed uses."""
    district = DISTRICTS[2]
    mock_geocoder.return_value = []
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": district.name.replace("-", " ").lower()}
    )
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == district.name
    assert result["data"]["city_id"] == district.city_id
    assert result["data"]["commune_id"] == district.commune_id
    assert result["data"]["street"] is None


async def test_street_in_a_district(
    hass: HomeAssistant, mock_geocoder: AsyncMock
) -> None:
    """A street in a district is looked up in the whole city."""
    district = DISTRICTS[2]
    mock_geocoder.side_effect = [[], places("town_house")]
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": f"{district.name}, Chusany 100"}
    )
    assert mock_geocoder.call_args.args[1] == f"{district.city}, Chusany 100"
    result = await choose_operator(hass, result)
    assert result["title"] == "Kukki, Chusany 100"


async def test_street_address(hass: HomeAssistant, mock_geocoder: AsyncMock) -> None:
    mock_geocoder.return_value = places("town_house")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Kukki, Chusany 100"}
    )
    result = await choose_operator(hass, result)
    assert result["title"] == "Kukki, Chusany 100"
    assert result["result"].unique_id == "9001181-90452-100"


@pytest.mark.parametrize(
    ("outcome", "errors"),
    [
        ([], {"address": "address_not_found"}),
        (GeocoderError("down"), {"base": "geocoder_unavailable"}),
    ],
)
async def test_errors_then_success(
    hass: HomeAssistant,
    mock_geocoder: AsyncMock,
    outcome: object,
    errors: dict[str, str],
) -> None:
    if isinstance(outcome, Exception):
        mock_geocoder.side_effect = outcome
    else:
        mock_geocoder.return_value = outcome
    flow_id = await start(hass)

    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Xyzzy 1"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors

    mock_geocoder.side_effect = None
    mock_geocoder.return_value = places("village_house")
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_already_watched(
    hass: HomeAssistant, mock_geocoder: AsyncMock, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    mock_geocoder.return_value = places("village_house")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure(
    hass: HomeAssistant, mock_geocoder: AsyncMock, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    schema = result["data_schema"].schema
    suggested = next(iter(schema)).description["suggested_value"]
    assert suggested == "Pino Guowo 33"

    mock_geocoder.return_value = places("town_house")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": "Kukki, Chusany 100"}
    )
    assert result["data_schema"] is not None
    (field,) = result["data_schema"].schema
    assert field.description["suggested_value"] == "pge"
    result = await choose_operator(hass, result)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.title == "Kukki, Chusany 100"
    assert config_entry.unique_id == "9001181-90452-100"
    assert config_entry.data["street_id"] == "90452"
    assert config_entry.options == DEFAULT_OPTIONS


async def test_reconfigure_onto_another_entry(
    hass: HomeAssistant, mock_geocoder: AsyncMock, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    other = MockConfigEntry(domain=DOMAIN, unique_id="9001181-90452-100", data={})
    other.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    mock_geocoder.return_value = places("town_house")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": "Kukki, Chusany 100"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert config_entry.unique_id == "9000625--33"


async def test_reconfigure_same_address(
    hass: HomeAssistant, mock_geocoder: AsyncMock, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    mock_geocoder.return_value = places("village_house")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": "Pino Guowo 33"}
    )
    result = await choose_operator(hass, result)
    assert result["reason"] == "reconfigure_successful"


async def test_options(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    chosen = {
        "scope": "locality",
        "include_uncertain": False,
        "outage_kinds": [],
        "lookahead_days": 30.0,
        "show_revoked": True,
        "reminder_hours": 6.0,
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], chosen
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"outage_kinds": "no_outage_kinds"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], chosen | {"outage_kinds": ["failure"]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert config_entry.options == chosen | {
        "outage_kinds": ["failure"],
        "lookahead_days": 30,
        "reminder_hours": 6,
    }


async def test_feed_must_not_refuse(
    hass: HomeAssistant, mock_geocoder: AsyncMock, mock_feed_check: AsyncMock
) -> None:
    mock_geocoder.return_value = places("village_house")
    mock_feed_check.side_effect = PgeDystrybucjaBlockedError("HTTP 403")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Any 1"}
    )

    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "operator"
    assert result["errors"] == {"base": "feed_blocked"}

    mock_feed_check.side_effect = None
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def reach_unavailable(hass: HomeAssistant) -> ConfigFlowResult:
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "unavailable"
    assert result["menu_options"] == ["operator", "finish"]
    assert result["description_placeholders"] == {
        "address": "Pino Guowo 33",
        "operator": "PGE Dystrybucja",
    }
    return result


async def test_added_while_the_operator_is_down(
    hass: HomeAssistant, mock_geocoder: AsyncMock, mock_feed_check: AsyncMock
) -> None:
    mock_geocoder.return_value = places("village_house")
    mock_feed_check.side_effect = PgeDystrybucjaConnectionError("HTTP 503")
    result = await reach_unavailable(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "finish"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Pino Guowo 33"
    assert result["data"]["operator"] == "pge"


async def test_operator_chosen_again_after_no_answer(
    hass: HomeAssistant, mock_geocoder: AsyncMock, mock_feed_check: AsyncMock
) -> None:
    mock_geocoder.return_value = places("village_house")
    mock_feed_check.side_effect = PgeDystrybucjaConnectionError("HTTP 503")
    result = await reach_unavailable(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "operator"}
    )
    assert result["data_schema"] is not None
    (field,) = result["data_schema"].schema
    assert field.description["suggested_value"] == "pge"

    mock_feed_check.side_effect = None
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_operator_not_serving_is_refused(
    hass: HomeAssistant,
    mock_geocoder: AsyncMock,
    mock_feed_check: AsyncMock,
    mock_pge_serves: AsyncMock,
) -> None:
    mock_geocoder.return_value = places("village_house")
    mock_pge_serves.return_value = False
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    result = await choose_operator(hass, result)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "operator"
    assert result["errors"] == {"base": "not_served"}


async def test_operators_offered(hass: HomeAssistant, mock_geocoder: AsyncMock) -> None:
    """Every supported operator is offered, none chosen for the user."""
    mock_geocoder.return_value = places("village_house")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    assert result["data_schema"] is not None
    (field,) = result["data_schema"].schema
    assert "suggested_value" not in (field.description or {})
    selector = result["data_schema"].schema[field]
    assert [option["label"] for option in selector.config["options"]] == [
        "PGE Dystrybucja",
        "TAURON Dystrybucja",
        "Energa Operator",
        "Enea Operator",
        "Stoen Operator",
    ]


@pytest.mark.parametrize(
    ("answer", "suggested"),
    [
        (True, "tauron"),
        (False, None),
        (None, None),
        (TauronConnectionError("down"), None),
        (TimeoutError(), None),
    ],
)
async def test_operator_suggested(
    hass: HomeAssistant,
    mock_geocoder: AsyncMock,
    mock_tauron_serves: AsyncMock,
    answer: object,
    suggested: str | None,
) -> None:
    """An operator that confirms it serves the address is chosen for the user."""
    if isinstance(answer, BaseException):
        mock_tauron_serves.side_effect = answer
    else:
        mock_tauron_serves.return_value = answer
    mock_geocoder.return_value = places("village_house")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    assert result["data_schema"] is not None
    (field,) = result["data_schema"].schema
    assert (field.description or {}).get("suggested_value") == suggested
    location = mock_tauron_serves.call_args.args[1]
    assert (location.city_id, location.house_number) == ("9000625", "33")


async def test_no_suggestion_when_both_claim(
    hass: HomeAssistant,
    mock_geocoder: AsyncMock,
    mock_pge_serves: AsyncMock,
    mock_tauron_serves: AsyncMock,
) -> None:
    mock_pge_serves.return_value = True
    mock_tauron_serves.return_value = True
    mock_geocoder.return_value = places("village_house")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    assert result["data_schema"] is not None
    (field,) = result["data_schema"].schema
    assert "suggested_value" not in (field.description or {})


async def test_pge_suggested(
    hass: HomeAssistant, mock_geocoder: AsyncMock, mock_pge_serves: AsyncMock
) -> None:
    mock_pge_serves.return_value = True
    mock_geocoder.return_value = places("village_house")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    assert result["data_schema"] is not None
    (field,) = result["data_schema"].schema
    assert field.description["suggested_value"] == "pge"


async def test_tauron_chosen(hass: HomeAssistant, mock_geocoder: AsyncMock) -> None:
    mock_geocoder.return_value = places("village_house")
    flow_id = await start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"address": "Pino Guowo 33"}
    )
    with patch.object(Tauron, "async_check", autospec=True) as check:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"operator": "tauron"}
        )
    assert check.called
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["operator"] == "tauron"
