"""Config flow: look up an address to watch and tune what is reported."""

import asyncio
import logging
from typing import Any, Final

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_ADDRESS, CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
import probatio

from .const import (
    CONF_CITY,
    CONF_CITY_ID,
    CONF_COMMUNE,
    CONF_COMMUNE_ID,
    CONF_HOUSE_NUMBER,
    CONF_INCLUDE_UNCERTAIN,
    CONF_LOOKAHEAD_DAYS,
    CONF_OPERATOR,
    CONF_OUTAGE_KINDS,
    CONF_REMINDER_HOURS,
    CONF_SCOPE,
    CONF_SHOW_REVOKED,
    CONF_STREET,
    CONF_STREET_ID,
    DEFAULT_OPTIONS,
    DOMAIN,
    USER_AGENT,
)
from .coordinator import OutagesConfigEntry, plot_data
from .geocoding import (
    GeocodedPlace,
    GeocoderError,
    GugikGeocoder,
    TooManyPlotsError,
)
from .house_numbers import normalize_house_number
from .matching import Scope
from .models import OutageKind
from .operators import OperatorBlockedError, OperatorError
from .operators.registry import OPERATORS
from .plots import PlotFinder, PlotFinderError, plot_query

CONF_PLACE = "place"
SUGGESTION_TIMEOUT: Final = 15.0

_LOGGER = logging.getLogger(__name__)


def location_unique_id(place: GeocodedPlace) -> str:
    """Identify a watched place, so the same address is not added twice."""
    if place.plot is not None and place.house_number is None:
        return f"{place.city_id}-plot-{place.plot.identifier}"
    house_number = normalize_house_number(place.house_number or "")
    return "-".join((place.city_id, place.street_id or "", house_number))


class OutagesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add an address to watch."""

    VERSION = 1
    MINOR_VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._places: list[GeocodedPlace] = []
        self._place: GeocodedPlace | None = None
        self._suggested: str | None = None
        self._operator: str | None = None

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: OutagesConfigEntry,
    ) -> OutagesOptionsFlow:
        """Return the options flow."""
        return OutagesOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the address."""
        return await self._async_step_address("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new address for an existing entry."""
        return await self._async_step_address("reconfigure", user_input)

    async def _async_step_address(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            geocoder = GugikGeocoder(async_get_clientsession(self.hass))
            try:
                places = await geocoder.async_find(user_input[CONF_ADDRESS])
            except GeocoderError:
                errors["base"] = "geocoder_unavailable"
            except TooManyPlotsError:
                errors[CONF_ADDRESS] = "too_many_plots"
            else:
                if not places:
                    errors[CONF_ADDRESS] = (
                        "plot_not_found"
                        if plot_query(user_input[CONF_ADDRESS])
                        else "address_not_found"
                    )
                elif len(places) == 1 and places[0].exact:
                    return await self._async_use_place(places[0])
                else:
                    self._places = places
                    return await self.async_step_place()

        suggested = user_input or {}
        if not suggested and self.source == SOURCE_RECONFIGURE:
            suggested = {CONF_ADDRESS: self._get_reconfigure_entry().title}
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema({probatio.Required(CONF_ADDRESS): TextSelector()}),
                suggested,
            ),
            errors=errors,
        )

    async def async_step_place(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick one of several matching places, or confirm a similar one."""
        if user_input is not None:
            return await self._async_use_place(
                self._places[int(user_input[CONF_PLACE])]
            )
        options = [
            SelectOptionDict(value=str(index), label=place.label)
            for index, place in enumerate(self._places)
        ]
        return self.async_show_form(
            step_id="place",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_PLACE): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
        )

    async def _async_use_place(self, place: GeocodedPlace) -> ConfigFlowResult:
        self._place = place
        unique_id = location_unique_id(place)
        if (
            self.source != SOURCE_RECONFIGURE
            or unique_id != self._get_reconfigure_entry().unique_id
        ):
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()
        return await self.async_step_operator()

    async def async_step_operator(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask which operator delivers electricity to the place."""
        place = self._place
        if place is None:  # pragma: no cover - only reached with a place
            return self.async_abort(reason="unknown")
        errors: dict[str, str] = {}
        if user_input is not None:
            key = user_input[CONF_OPERATOR]
            self._operator = key
            try:
                error = await self._async_check_operator(key, place)
            except OperatorError as err:
                _LOGGER.debug("%s did not answer the check: %s", key, err)
                return await self.async_step_unavailable()
            if error is None:
                return await self._async_finish(place, key)
            errors["base"] = error

        suggested = {CONF_OPERATOR: self._operator} if self._operator else {}
        if not suggested and self.source == SOURCE_RECONFIGURE:
            suggested = {
                CONF_OPERATOR: self._get_reconfigure_entry().data[CONF_OPERATOR]
            }
        elif not suggested:
            self._suggested = self._suggested or await self._async_suggest(place)
            suggested = {CONF_OPERATOR: self._suggested} if self._suggested else {}
        return self.async_show_form(
            step_id="operator",
            data_schema=self.add_suggested_values_to_schema(
                operator_schema(), suggested
            ),
            errors=errors,
            description_placeholders={"address": place.name},
        )

    async def async_step_unavailable(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer to go on although the operator's service does not answer."""
        if self._place is None or self._operator is None:  # pragma: no cover
            return self.async_abort(reason="unknown")
        return self.async_show_menu(
            step_id="unavailable",
            menu_options=["operator", "finish"],
            description_placeholders={
                "address": self._place.name,
                "operator": OPERATORS[self._operator].name,
            },
        )

    async def async_step_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Finish without waiting for the operator's service."""
        if self._place is None or self._operator is None:  # pragma: no cover
            return self.async_abort(reason="unknown")
        return await self._async_finish(self._place, self._operator)

    async def _async_suggest(self, place: GeocodedPlace) -> str | None:
        """Return the one operator that confirms it serves the place, if any."""
        keys = list(OPERATORS)
        answers = await asyncio.gather(
            *(self._async_serves(key, place) for key in keys)
        )
        serving = [key for key, answer in zip(keys, answers, strict=True) if answer]
        return serving[0] if len(serving) == 1 else None

    async def _async_serves(self, key: str, place: GeocodedPlace) -> bool | None:
        """Ask an operator whether it serves the place; None if it cannot tell."""
        operator = OPERATORS[key](async_get_clientsession(self.hass), USER_AGENT)
        try:
            async with asyncio.timeout(SUGGESTION_TIMEOUT):
                return await operator.async_serves(place.to_location())
        except OperatorError, TimeoutError:
            return None

    async def _async_check_operator(self, key: str, place: GeocodedPlace) -> str | None:
        """Return why the operator cannot be used for the place, if it cannot.

        Raises :class:`OperatorError` when its service does not answer.
        """
        operator = OPERATORS[key](async_get_clientsession(self.hass), USER_AGENT)
        try:
            await operator.async_check()
        except OperatorBlockedError as err:
            _LOGGER.debug("%s refused the check: %s", operator.name, err)
            return "feed_blocked"
        if await self._async_serves(key, place) is False:
            return "not_served"
        return None

    async def _async_plot(self, place: GeocodedPlace) -> dict[str, str | None]:
        """Look up the plot under a house; nothing if it cannot be told."""
        if place.plot is not None:
            return plot_data(place.plot)
        if place.house_number is None or place.latitude is None:
            return {}
        if place.longitude is None:  # pragma: no cover - given with latitude
            return {}
        try:
            finder = PlotFinder(async_get_clientsession(self.hass))
            plot = await finder.async_find(place.latitude, place.longitude)
        except PlotFinderError:
            return {}
        return plot_data(plot)

    async def _async_finish(
        self, place: GeocodedPlace, operator: str
    ) -> ConfigFlowResult:
        data = {
            CONF_OPERATOR: operator,
            CONF_CITY: place.city,
            CONF_CITY_ID: place.city_id,
            CONF_COMMUNE_ID: place.commune_id,
            CONF_COMMUNE: place.commune,
            CONF_STREET: place.street,
            CONF_STREET_ID: place.street_id,
            CONF_HOUSE_NUMBER: place.house_number,
            CONF_LATITUDE: place.latitude,
            CONF_LONGITUDE: place.longitude,
            **await self._async_plot(place),
        }
        if self.source == SOURCE_RECONFIGURE:
            return self.async_update_reload_and_abort(
                self._get_reconfigure_entry(),
                unique_id=location_unique_id(place),
                title=place.name,
                data=data,
            )
        return self.async_create_entry(
            title=place.name, data=data, options=dict(DEFAULT_OPTIONS)
        )


def operator_schema() -> probatio.Schema:
    """Return the choice among the operators the integration supports."""
    options = [
        SelectOptionDict(value=key, label=operator.name)
        for key, operator in OPERATORS.items()
    ]
    return probatio.Schema(
        {
            probatio.Required(CONF_OPERATOR): SelectSelector(
                SelectSelectorConfig(options=options, mode=SelectSelectorMode.LIST)
            )
        }
    )


OPTIONS_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_SCOPE): SelectSelector(
            SelectSelectorConfig(
                options=[scope.value for scope in Scope],
                translation_key=CONF_SCOPE,
                mode=SelectSelectorMode.DROPDOWN,
            )
        ),
        probatio.Required(CONF_INCLUDE_UNCERTAIN): BooleanSelector(),
        probatio.Required(CONF_OUTAGE_KINDS): SelectSelector(
            SelectSelectorConfig(
                options=[OutageKind.PLANNED.value, OutageKind.FAILURE.value],
                translation_key=CONF_OUTAGE_KINDS,
                multiple=True,
                mode=SelectSelectorMode.LIST,
            )
        ),
        probatio.Required(CONF_LOOKAHEAD_DAYS): NumberSelector(
            NumberSelectorConfig(
                min=1,
                max=60,
                step=1,
                unit_of_measurement="d",
                mode=NumberSelectorMode.BOX,
            )
        ),
        probatio.Required(CONF_SHOW_REVOKED): BooleanSelector(),
        probatio.Required(CONF_REMINDER_HOURS): NumberSelector(
            NumberSelectorConfig(
                min=0,
                max=72,
                step=1,
                unit_of_measurement="h",
                mode=NumberSelectorMode.BOX,
            )
        ),
    }
)


class OutagesOptionsFlow(OptionsFlowWithReload):
    """Tune which outages are reported."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input[CONF_OUTAGE_KINDS]:
                errors[CONF_OUTAGE_KINDS] = "no_outage_kinds"
            else:
                user_input[CONF_LOOKAHEAD_DAYS] = int(user_input[CONF_LOOKAHEAD_DAYS])
                user_input[CONF_REMINDER_HOURS] = int(user_input[CONF_REMINDER_HOURS])
                return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA,
                user_input or {**DEFAULT_OPTIONS, **self.config_entry.options},
            ),
            errors=errors,
        )
