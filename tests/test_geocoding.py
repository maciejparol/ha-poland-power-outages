"""Tests for resolving addresses with the GUGiK geocoder."""

from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poland_power_outages.const import (
    GEOCODER_URL,
    PLOT_SERVICE_URL,
)
from custom_components.poland_power_outages.geocoding import (
    GeocoderError,
    GugikGeocoder,
    TooManyPlotsError,
)
from custom_components.poland_power_outages.matching import Location

from .conftest import load_fixture


def mock_query(
    aioclient_mock: AiohttpClientMocker,
    query: str,
    *,
    exact_number: str | None = None,
    **response: Any,  # noqa: ANN401
) -> None:
    """Answer a query; a loose one must be mocked before the exact one."""
    params = {"request": "GetAddress", "address": query, "srid": "4326"}
    if exact_number is not None:
        params["exact_number"] = exact_number
    aioclient_mock.get(GEOCODER_URL, params=params, **response)


def item(
    street: str, number: str, accuracy: float, **accuracies: float
) -> dict[str, str]:
    """Return one address of the geocoder, with its accuracies."""
    return {
        "city": "Kukki",
        "simc": "9001181",
        "teryt": "904500",
        "street": street,
        "ulic": "90452",
        "number": number,
        "accuracy": str(accuracy),
        **{name: str(value) for name, value in accuracies.items()},
    }


def answer(*items: dict[str, str]) -> dict[str, Any]:
    return {"results": {str(index): data for index, data in enumerate(items, 1)}}


async def test_village_address(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock, "Pino Guowo 33", json=load_fixture("gugik/village_house.json")
    )

    (place,) = await GugikGeocoder(mocked_session).async_search("  Pino Guowo 33 ")

    assert place.label == "Pino Guowo 33 (Stemin, tresosz, krukice)"
    assert place.to_location() == Location(
        city="Pino Guowo",
        city_id="9000625",
        commune_id="903405",
        street=None,
        street_id=None,
        house_number="33",
        commune="Stemin",
        latitude=place.latitude,
        longitude=place.longitude,
    )
    assert place.latitude == pytest.approx(16.60900)
    assert place.longitude == pytest.approx(28.58900)


async def test_street_address(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "Kukki, Chusany 100",
        json=load_fixture("gugik/town_house.json"),
    )
    (place,) = await GugikGeocoder(mocked_session).async_search("Kukki, Chusany 100")
    assert (place.city_id, place.street_id, place.house_number) == (
        "9001181",
        "90452",
        "100",
    )
    assert place.postal_code == "99-013"


async def test_ambiguous_locality_keeps_service_order(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    data = load_fixture("gugik/ambiguous_village.json")
    mock_query(aioclient_mock, "Nowa Rakno 5", json=data)
    places = await GugikGeocoder(mocked_session).async_search("Nowa Rakno 5")
    assert len(places) == 15
    assert [p.city_id for p in places] == [
        data["results"][str(i)]["simc"] for i in range(1, 16)
    ]
    assert len({p.label for p in places}) == 15


async def test_street_without_area_names(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "Chyrno, Trikuty",
        json=load_fixture("gugik/town_street.json"),
    )
    (place,) = await GugikGeocoder(mocked_session).async_search("Chyrno, Trikuty")
    assert place.label == "Chyrno, Trikuty"
    assert place.house_number is None
    assert place.street_id == "90313"
    assert (place.voivodeship, place.county, place.commune) == (None, None, None)


async def test_not_found(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(aioclient_mock, "Xyzzyabc 1", json=load_fixture("gugik/not_found.json"))
    assert await GugikGeocoder(mocked_session).async_search("Xyzzyabc 1") == []


async def test_unusable_results_are_skipped(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "x",
        json={"results": {"1": {"city": "Bez kodu"}, "2": "junk", "3": {"simc": "1"}}},
    )
    assert await GugikGeocoder(mocked_session).async_search("x") == []


@pytest.mark.parametrize(
    ("response", "message"),
    [
        ({"status": 500}, "500"),
        ({"exc": TimeoutError()}, "did not answer"),
        ({"exc": ClientError()}, "ClientError"),
        ({"text": "<html>"}, "invalid JSON"),
        ({"json": ["a"]}, "unexpected answer"),
        ({"json": {"results": ["a"]}}, "unexpected answer"),
    ],
)
async def test_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    message: str,
) -> None:
    mock_query(aioclient_mock, "x", **response)
    with pytest.raises(GeocoderError, match=message):
        await GugikGeocoder(mocked_session).async_search("x")


async def test_missing_coordinates(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "x",
        json={"results": {"1": {"city": "Stemin", "simc": "123456", "x": "?"}}},
    )
    (place,) = await GugikGeocoder(mocked_session).async_search("x")
    assert place.city_id == "0123456"
    assert (place.latitude, place.longitude) == (None, None)


@pytest.mark.parametrize(
    ("query", "swapped"),
    [
        ("Chusany 100, Kukki", "Kukki, Chusany 100"),
        ("Chusany 100 Kukki", "Kukki, Chusany 100"),
        ("Chusany 100, 99-013 Kukki", "Kukki, Chusany 100"),
        ("al. 1 Maja 7, Nowa Kukki", "Nowa Kukki, al. 1 Maja 7"),
        ("al. 1 Maja 7 Kukki", "Kukki, al. 1 Maja 7"),
        ("Chusany, Kukki", "Kukki, Chusany"),
    ],
)
async def test_street_before_the_locality(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    query: str,
    swapped: str,
) -> None:
    """The geocoder finds nothing unless the locality comes first."""
    mock_query(aioclient_mock, query, json=load_fixture("gugik/not_found.json"))
    mock_query(
        aioclient_mock,
        query,
        exact_number="0",
        json=load_fixture("gugik/not_found.json"),
    )
    mock_query(aioclient_mock, swapped, json=load_fixture("gugik/town_house.json"))
    (place,) = await GugikGeocoder(mocked_session).async_find(query)
    assert place.city == "Kukki"


async def test_locality_first_is_not_swapped(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(GEOCODER_URL, json=load_fixture("gugik/not_found.json"))
    assert await GugikGeocoder(mocked_session).async_find("Kukki, Chusany 1") == []
    asked = {call[1].query["address"] for call in aioclient_mock.mock_calls}
    assert asked == {"Kukki, Chusany 1"}


async def test_exact_match_wins(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "Kukki, Chusany 100",
        json=answer(item("Chusany", "100", 1), item("Chusanowa", "100", 0.5)),
    )
    (place,) = await GugikGeocoder(mocked_session).async_search("Kukki, Chusany 100")
    assert place.street == "Chusany"
    assert place.exact


@pytest.mark.parametrize("flat", ["m. 5", "m 5", "M.5", "m5", "lok. 5", ", m. 5"])
async def test_flat_number_is_left_out(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession, flat: str
) -> None:
    """The geocoder would take the flat number for the house number."""
    mock_query(
        aioclient_mock, "Kukki, Chusany 100", json=load_fixture("gugik/town_house.json")
    )
    (place,) = await GugikGeocoder(mocked_session).async_search(
        f"Kukki, Chusany 100 {flat}"
    )
    assert place.house_number == "100"


async def test_flat_number_after_a_slash(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "Kukki, Chusany 100/5",
        json=load_fixture("gugik/not_found.json"),
    )
    mock_query(
        aioclient_mock, "Kukki, Chusany 100", json=load_fixture("gugik/town_house.json")
    )
    (place,) = await GugikGeocoder(mocked_session).async_search("Kukki, Chusany 100/5")
    assert (place.house_number, place.exact) == ("100", True)
    assert aioclient_mock.call_count == 2


async def test_compound_numbers_are_offered(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    """Some registers know a house only by a compound number, such as 46/47."""
    on_street = {"city_accuracy": 1, "street_part_accuracy": 1}
    mock_query(
        aioclient_mock,
        "Kukki, Chusany 47",
        exact_number="0",
        json=answer(
            item("Chusany", "47/49", 0.89, **on_street),
            item("Chusany", "46/47", 0.89, **on_street),
            item("Chusany", "4", 0.82, **on_street),
            item("Chusanowa", "47/48", 0.6, city_accuracy=1, street_part_accuracy=0.4),
        ),
    )
    mock_query(
        aioclient_mock, "Kukki, Chusany 47", json=load_fixture("gugik/not_found.json")
    )
    places = await GugikGeocoder(mocked_session).async_search("Kukki, Chusany 47")
    assert [(p.street, p.house_number, p.exact) for p in places] == [
        ("Chusany", "47/49", False),
        ("Chusany", "46/47", False),
    ]


async def test_similar_street_is_not_exact(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    """A similar street is offered, but not taken for the one asked for."""
    similar = answer(
        item("Chusany", "100", 0.64, city_accuracy=1, street_part_accuracy=0.3)
    )
    mock_query(aioclient_mock, "Kukki, Chusan 100", exact_number="0", json=similar)
    mock_query(aioclient_mock, "Kukki, Chusan 100", json=similar)
    (place,) = await GugikGeocoder(mocked_session).async_search("Kukki, Chusan 100")
    assert place.street == "Chusany"
    assert not place.exact


async def test_compound_number_of_a_longer_street_name(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    """A street written shorter than registered is offered to confirm."""
    longer = answer(
        item("Aleja Chusany", "52/54", 0.61, city_accuracy=1, street_part_accuracy=1)
    )
    mock_query(aioclient_mock, "Kukki, Chusany 52/54", exact_number="0", json=longer)
    mock_query(aioclient_mock, "Kukki, Chusany 52/54", json=longer)
    not_found = load_fixture("gugik/not_found.json")
    mock_query(aioclient_mock, "Kukki, Chusany 52", json=not_found)
    (place,) = await GugikGeocoder(mocked_session).async_search("Kukki, Chusany 52/54")
    assert (place.street, place.house_number, place.exact) == (
        "Aleja Chusany",
        "52/54",
        False,
    )


def mock_plots(aioclient_mock: AiohttpClientMocker, query: str, *rows: str) -> None:
    aioclient_mock.get(
        PLOT_SERVICE_URL,
        params={"request": "GetParcelByIdOrNr", "id": query},
        text="\n".join([str(len(rows)), *rows]) if rows else "-1 brak wyników",
    )


def plot_row(precinct: str, commune_id: str = "903405", number: str = "24/35") -> str:
    return (
        f"{commune_id}_2.0001.{number}|krukice|powiat tresosz|Stemin|{precinct}|"
        f"{number}|22.0,10.5,22.5,11.0"
    )


VILLAGE = {
    "results": {
        "1": {
            "city": "Pino Guowo",
            "simc": "9000625",
            "teryt": "903405",
            "jednostka": "{Polska,krukice,tresosz,Stemin}",
            "accuracy": "1",
        }
    }
}


async def test_plot_in_its_precinct(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    """A village's precinct is named after it."""
    mock_plots(aioclient_mock, "Pino Guowo 24/35", plot_row("Pino Guowo"))
    mock_query(aioclient_mock, "Pino Guowo", json=VILLAGE)
    (place,) = await GugikGeocoder(mocked_session).async_find("Pino Guowo, dz. 24/35")
    assert place.name == "Pino Guowo, dz. 24/35"
    assert place.label == "Pino Guowo, dz. 24/35 (Stemin, tresosz, krukice)"
    assert place.to_location() == Location(
        city="Pino Guowo",
        city_id="9000625",
        commune_id="903405",
        plot="24/35",
        plot_id="903405_2.0001.24/35",
        commune="Stemin",
        latitude=10.75,
        longitude=22.25,
    )
    assert (place.latitude, place.longitude) == (10.75, 22.25)
    assert place.exact


async def test_plot_in_a_town(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    """A town's precincts are codes: the nearest address tells the town."""
    mock_plots(aioclient_mock, "S-6 24/35", plot_row("S-6", commune_id="904505"))
    mock_query(aioclient_mock, "S-6", text="Blad zapytania.")
    aioclient_mock.get(
        GEOCODER_URL,
        params={
            "request": "GetAddressReverse",
            "location": "POINT(22.25 10.75)",
            "srid": "4326",
        },
        json=load_fixture("gugik/town_house.json"),
    )
    (place,) = await GugikGeocoder(mocked_session).async_find("S-6 dz. 24/35")
    assert place.name == "Kukki, dz. 24/35"
    assert (place.street, place.house_number, place.postal_code) == (None, None, None)
    assert place.plot is not None
    assert place.plot.identifier == "904505_2.0001.24/35"


async def test_plot_without_a_locality(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_plots(aioclient_mock, "S-6 24/35", plot_row("S-6"))
    not_found = load_fixture("gugik/not_found.json")
    mock_query(aioclient_mock, "S-6", json=not_found)
    aioclient_mock.get(
        GEOCODER_URL, params={"request": "GetAddressReverse"}, json=not_found
    )
    assert await GugikGeocoder(mocked_session).async_find("S-6 dz. 24/35") == []


async def test_too_many_plots(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    rows = [plot_row("Stemin", commune_id=f"9034{index:02}") for index in range(11)]
    mock_plots(aioclient_mock, "Stemin 24/35", *rows)
    with pytest.raises(TooManyPlotsError):
        await GugikGeocoder(mocked_session).async_find("Stemin, dz. 24/35")


async def test_plot_service_unavailable(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(PLOT_SERVICE_URL, status=503)
    with pytest.raises(GeocoderError, match="503"):
        await GugikGeocoder(mocked_session).async_find("Stemin, dz. 24/35")


async def test_names_with_spaces(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    """The geocoder quotes names with spaces in its list of units."""
    village = dict(VILLAGE["results"]["1"])
    village["jednostka"] = '{Polska,krukice,tresosz,"Stemin Wielki"}'
    mock_query(aioclient_mock, "Pino Guowo", json={"results": {"1": village}})
    (place,) = await GugikGeocoder(mocked_session).async_search("Pino Guowo")
    assert place.commune == "Stemin Wielki"
    assert place.label == "Pino Guowo (Stemin Wielki, tresosz, krukice)"
