"""Data update coordinator of a watched address."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
import logging
from typing import Any, NotRequired, Self, TypedDict

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .const import (
    CONF_CITY,
    CONF_CITY_ID,
    CONF_COMMUNE,
    CONF_COMMUNE_ID,
    CONF_HOUSE_NUMBER,
    CONF_INCLUDE_UNCERTAIN,
    CONF_LOOKAHEAD_DAYS,
    CONF_OUTAGE_KINDS,
    CONF_PLOT,
    CONF_PLOT_ID,
    CONF_REMINDER_HOURS,
    CONF_SCOPE,
    CONF_SHOW_REVOKED,
    CONF_STREET,
    CONF_STREET_ID,
    DEFAULT_OPTIONS,
    DOMAIN,
    EVENT_OUTAGE,
    ISSUE_FEED_BLOCKED,
    ISSUE_NOT_SERVED,
    ISSUE_REGION_UNKNOWN,
    UPDATE_INTERVAL,
)
from .matching import Location, MatchedOutage, Proximity, Scope, reported_proximities
from .models import OutageKind
from .operators import (
    Area,
    Coverage,
    Operator,
    OperatorBlockedError,
    OperatorError,
    Report,
    Watch,
)
from .plots import Plot

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1

type OutagesConfigEntry = ConfigEntry[OutagesCoordinator]

DATA_OPERATORS: HassKey[dict[str, Operator]] = HassKey(f"{DOMAIN}_operators")


class OutageEventType(StrEnum):
    """What happened to an outage between two updates."""

    PLANNED_OUTAGE_ANNOUNCED = "planned_outage_announced"
    FAILURE_REPORTED = "failure_reported"
    OUTAGE_RESCHEDULED = "outage_rescheduled"
    OUTAGE_REVOKED = "outage_revoked"
    OUTAGE_CLEARED = "outage_cleared"
    PLANNED_OUTAGE_REMINDER = "planned_outage_reminder"


class KnownOutage(TypedDict):
    """What is remembered about an outage to tell what changed."""

    kind: str
    proximity: str
    description: str
    windows: list[list[str | None]]
    revoked: bool


class StoredState(TypedDict):
    """Persisted between restarts: what was seen, and what the operator keeps."""

    place: NotRequired[str]
    """The operator and address the rest is about, missing before 1.6.1."""

    preferences: str
    outages: dict[str, KnownOutage]
    watch: NotRequired[dict[str, Any]]
    """What the operator keeps about the location, such as its region."""

    reminded: NotRequired[list[str]]
    """Planned outage windows already reminded of, as ``"<id>@<start>"``."""


@dataclass(frozen=True, slots=True)
class OutageEvent:
    """A change worth telling automations about."""

    type: OutageEventType
    outage_id: str
    current: KnownOutage
    previous: KnownOutage | None = None
    window: tuple[str, str | None] | None = None
    """The one window a reminder is about; others describe the whole outage."""

    @property
    def attributes(self) -> dict[str, Any]:
        """Return the attributes of the event entity."""
        start, end = self.window or (
            self.current["windows"][0][0],
            self.current["windows"][-1][1],
        )
        attributes: dict[str, Any] = {
            "outage_id": self.outage_id,
            "kind": self.current["kind"],
            "proximity": self.current["proximity"],
            "start": start,
            "end": end,
            "windows": windows_attribute(self.current),
            "description": self.current["description"],
        }
        if (
            self.previous is not None
            and self.type is OutageEventType.OUTAGE_RESCHEDULED
        ):
            attributes["previous_start"] = self.previous["windows"][0][0]
            attributes["previous_end"] = self.previous["windows"][-1][1]
            attributes["previous_windows"] = windows_attribute(self.previous)
        return attributes


def windows_attribute(outage: KnownOutage) -> list[dict[str, str | None]]:
    """List every window of an outage."""
    return [{"start": start, "end": end} for start, end in outage["windows"]]


@dataclass(frozen=True, slots=True)
class Preferences:
    """What the user wants to hear about, from the options of the entry."""

    scope: Scope
    include_uncertain: bool
    kinds: frozenset[OutageKind]
    lookahead: timedelta
    show_revoked: bool
    reminder: timedelta
    """How long before a planned outage to remind of it; zero for never."""

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> Self:
        """Read the options, falling back to the defaults."""
        merged = {**DEFAULT_OPTIONS, **options}
        return cls(
            scope=Scope(merged[CONF_SCOPE]),
            include_uncertain=bool(merged[CONF_INCLUDE_UNCERTAIN]),
            kinds=frozenset(OutageKind(kind) for kind in merged[CONF_OUTAGE_KINDS]),
            lookahead=timedelta(days=int(merged[CONF_LOOKAHEAD_DAYS])),
            show_revoked=bool(merged[CONF_SHOW_REVOKED]),
            reminder=timedelta(hours=int(merged[CONF_REMINDER_HOURS])),
        )

    @property
    def proximities(self) -> frozenset[Proximity]:
        """Return the proximities that are reported."""
        return reported_proximities(
            self.scope, include_uncertain=self.include_uncertain
        )

    @property
    def key(self) -> str:
        """Identify the filter: events are only comparable under the same one."""
        kinds = ",".join(sorted(self.kinds))
        return f"{self.scope}|{self.include_uncertain}|{kinds}"

    def reports(self, matched: MatchedOutage) -> bool:
        """Return whether an outage passes the filter."""
        kind = matched.outage.kind
        return matched.proximity in self.proximities and (
            kind in self.kinds or kind is OutageKind.UNKNOWN
        )


@dataclass(frozen=True, slots=True)
class OutagesData:
    """Outages relevant to one location, as of one update."""

    outages: tuple[MatchedOutage, ...]
    """Reported outages that have not ended, by start, revoked ones included."""

    fetched_at: datetime = field(compare=False)
    skipped: int = field(compare=False)
    published: int = field(compare=False)

    def active(
        self, now: datetime, kind: OutageKind | None = None
    ) -> list[MatchedOutage]:
        """Return outages in progress, most specific first."""
        active = [
            item
            for item in self.outages
            if item.outage.is_active(now) and (kind is None or item.outage.kind is kind)
        ]
        return sorted(active, key=lambda item: item.proximity.rank)

    def upcoming(
        self, now: datetime, until: datetime | None = None
    ) -> list[tuple[MatchedOutage, datetime]]:
        """Return planned outages with a window starting after ``now``.

        Each outage comes with the start of its next window, earliest first.
        """
        upcoming: list[tuple[MatchedOutage, datetime]] = []
        for item in self.outages:
            if item.outage.revoked or item.outage.kind is OutageKind.FAILURE:
                continue
            starts = [w.start for w in item.outage.windows if w.start > now]
            if starts and (until is None or starts[0] <= until):
                upcoming.append((item, starts[0]))
        return sorted(upcoming, key=lambda pair: pair[1])

    def next_transition(self, now: datetime) -> datetime | None:
        """Return the next moment an outage starts or ends."""
        moments = [
            moment
            for item in self.outages
            if not item.outage.revoked
            for window in item.outage.windows
            for moment in (window.start, window.end)
            if moment is not None and moment > now
        ]
        return min(moments, default=None)


def remember(matched: MatchedOutage) -> KnownOutage:
    """Describe an outage as far as change detection needs it."""
    outage = matched.outage
    return {
        "kind": outage.kind.value,
        "proximity": matched.proximity.value,
        "description": outage.description,
        "windows": [
            [
                window.start.isoformat(),
                window.end.isoformat() if window.end else None,
            ]
            for window in outage.windows
        ],
        "revoked": outage.revoked,
    }


def detect_events(
    known: Mapping[str, KnownOutage],
    current: Iterable[MatchedOutage],
    now: datetime,
) -> tuple[list[OutageEvent], dict[str, KnownOutage]]:
    """Compare the outages with those seen before.

    Returns the events and the new state to remember.
    """
    events: list[OutageEvent] = []
    seen: dict[str, KnownOutage] = {}
    for matched in current:
        key = str(matched.outage.id)
        state = seen[key] = remember(matched)
        before = known.get(key)
        if before is None:
            if not matched.outage.revoked:
                events.append(
                    OutageEvent(
                        OutageEventType.FAILURE_REPORTED
                        if matched.outage.kind is OutageKind.FAILURE
                        else OutageEventType.PLANNED_OUTAGE_ANNOUNCED,
                        matched.outage.id,
                        state,
                    )
                )
        elif state["revoked"] and not before["revoked"]:
            events.append(
                OutageEvent(OutageEventType.OUTAGE_REVOKED, matched.outage.id, state)
            )
        elif state["windows"] != before["windows"]:
            events.append(
                OutageEvent(
                    OutageEventType.OUTAGE_RESCHEDULED,
                    matched.outage.id,
                    state,
                    before,
                )
            )
    for key, before in known.items():
        if key in seen or before["revoked"]:
            continue
        end = before["windows"][-1][1]
        # Gone before its end: fixed early, or taken off the feed.
        if end is None or dt_util.parse_datetime(end, raise_on_error=True) > now:
            events.append(OutageEvent(OutageEventType.OUTAGE_CLEARED, key, before))
    return events, seen


def location_from_data(data: Mapping[str, Any]) -> Location:
    """Build the watched location from the data of a config entry."""
    return Location(
        city=data[CONF_CITY],
        city_id=data.get(CONF_CITY_ID),
        commune_id=data.get(CONF_COMMUNE_ID),
        street=data.get(CONF_STREET),
        street_id=data.get(CONF_STREET_ID),
        house_number=data.get(CONF_HOUSE_NUMBER),
        plot=data.get(CONF_PLOT),
        plot_id=data.get(CONF_PLOT_ID),
        commune=data.get(CONF_COMMUNE),
        latitude=data.get(CONF_LATITUDE),
        longitude=data.get(CONF_LONGITUDE),
    )


def lacks_plot(data: Mapping[str, Any]) -> bool:
    """Return whether the plot under a house was not looked up yet."""
    return (
        CONF_PLOT_ID not in data
        and data.get(CONF_HOUSE_NUMBER) is not None
        and data.get(CONF_LATITUDE) is not None
        and data.get(CONF_LONGITUDE) is not None
    )


def plot_data(plot: Plot | None) -> dict[str, str | None]:
    """Return what a config entry keeps of the plot under its house."""
    return {
        CONF_PLOT: plot.number if plot else None,
        CONF_PLOT_ID: plot.identifier if plot else None,
    }


class OutagesCoordinator(DataUpdateCoordinator[OutagesData]):
    """Fetch the outages of one location from its operator and report on them."""

    config_entry: OutagesConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: OutagesConfigEntry,
        operator: Operator,
    ) -> None:
        """Initialize the coordinator of one watched location."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=UPDATE_INTERVAL,
        )
        self.operator = operator
        self.location = location_from_data(entry.data)
        self.area: Area | None = None
        self.outages_page = operator.outages_page
        self.preferences = Preferences.from_options(entry.options)
        self.events: list[OutageEvent] = []
        self._watch: Watch = operator.watch(self.location, {})
        self._store: Store[StoredState] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._place = f"{operator.key}|{entry.unique_id}"
        self._known: dict[str, KnownOutage] | None = None
        self._reminded: set[str] = set()
        self._unsub_reminder: CALLBACK_TYPE | None = None
        self._saved: StoredState | None = None

    @property
    def region_issue_id(self) -> str:
        """Return the id of the repair issue about an unknown area."""
        return f"{ISSUE_REGION_UNKNOWN}_{self.config_entry.entry_id}"

    @property
    def not_served_issue_id(self) -> str:
        """Return the id of the repair issue about an operator not serving."""
        return f"{ISSUE_NOT_SERVED}_{self.config_entry.entry_id}"

    @property
    def blocked_issue_id(self) -> str:
        """Return the id of the repair issue about the operator's refusal."""
        return f"{ISSUE_FEED_BLOCKED}_{self.operator.key}"

    async def _async_setup(self) -> None:
        stored = await self._store.async_load()
        # Reconfiguring keeps the entry, and with it the store of the old address.
        if not stored or stored.get("place") != self._place:
            return
        if stored["preferences"] == self.preferences.key:
            self._known = stored["outages"]
        self._watch = self.operator.watch(self.location, stored.get("watch") or {})
        self._reminded = set(stored.get("reminded", []))

    async def _async_update_data(self) -> OutagesData:
        self.events = []
        try:
            report = await self._watch.async_update()
        except OperatorBlockedError as err:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self.blocked_issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_FEED_BLOCKED,
                translation_placeholders={"operator": self.operator.name},
            )
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="feed_blocked",
                translation_placeholders={"operator": self.operator.name},
            ) from err
        except OperatorError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="feed_unavailable",
                translation_placeholders={
                    "operator": self.operator.name,
                    "error": str(err),
                },
            ) from err
        ir.async_delete_issue(self.hass, DOMAIN, self.blocked_issue_id)
        self._follow_area(report)

        now = dt_util.now()
        data = self.build_data(report, now)
        events, known = detect_events(self._known or {}, data.outages, now)
        due, upcoming = self._reminders(data, now)
        if self._known is not None:
            # Without history the first download is a baseline, not news. An
            # outage announced this close to its start needs no reminder too.
            announced = {
                event.outage_id
                for event in events
                if event.type is OutageEventType.PLANNED_OUTAGE_ANNOUNCED
            }
            self.events = [
                *events,
                *(event for _, event in due if event.outage_id not in announced),
            ]
        self._known = known
        current = {str(matched.outage.id) for matched in data.outages}
        self._reminded = {
            key for key in self._reminded if key.partition("@")[0] in current
        } | {key for key, _ in due}
        await self._async_save()
        self._fire_on_bus(self.events)
        self._schedule_reminder(upcoming)
        return data

    @callback
    def _follow_device(self) -> None:
        """Keep the device's area and link as the operator last reported them."""
        entry = self.config_entry
        registry = dr.async_get(self.hass)
        device = registry.async_get_device_by_identifier(
            (DOMAIN, entry.entry_id), entry.entry_id
        )
        model = self.area.name if self.area else None
        if device is not None and (
            device.model != model or device.configuration_url != self.outages_page
        ):
            registry.async_update_device(
                device.id, model=model, configuration_url=self.outages_page
            )

    @callback
    def _follow_area(self, report: Report) -> None:
        """Take the operator's area, and tell when it does not serve the location."""
        self.area = report.area
        self.outages_page = report.page or self.operator.outages_page
        self.update_interval = report.next_update or UPDATE_INTERVAL
        self._follow_device()
        issues = {
            Coverage.UNKNOWN: (self.region_issue_id, ISSUE_REGION_UNKNOWN),
            Coverage.NOT_SERVED: (self.not_served_issue_id, ISSUE_NOT_SERVED),
        }
        for coverage, (issue_id, translation_key) in issues.items():
            if coverage is not report.coverage:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=translation_key,
                translation_placeholders={
                    "location": self.config_entry.title,
                    "operator": self.operator.name,
                },
            )

    def _reminders(
        self, data: OutagesData, now: datetime
    ) -> tuple[list[tuple[str, OutageEvent]], datetime | None]:
        """Return the reminders due now, and when the next one is due."""
        lead = self.preferences.reminder
        due: list[tuple[str, OutageEvent]] = []
        upcoming: datetime | None = None
        if not lead:
            return due, upcoming
        for matched in data.outages:
            outage = matched.outage
            if outage.kind is not OutageKind.PLANNED or outage.revoked:
                continue
            for window in outage.windows:
                key = f"{outage.id}@{window.start.isoformat()}"
                if window.start <= now or key in self._reminded:
                    continue
                if (remind_at := window.start - lead) > now:
                    upcoming = min(upcoming or remind_at, remind_at)
                    continue
                end = window.end.isoformat() if window.end else None
                due.append(
                    (
                        key,
                        OutageEvent(
                            OutageEventType.PLANNED_OUTAGE_REMINDER,
                            outage.id,
                            remember(matched),
                            window=(window.start.isoformat(), end),
                        ),
                    )
                )
        return due, upcoming

    @callback
    def _schedule_reminder(self, when: datetime | None) -> None:
        if self._unsub_reminder is not None:
            self._unsub_reminder()
            self._unsub_reminder = None
        if when is not None:
            self._unsub_reminder = async_track_point_in_time(
                self.hass, self._async_remind, when
            )

    async def _async_remind(self, _now: datetime) -> None:
        """Fire the reminders that are due, between two downloads."""
        self._unsub_reminder = None
        due, upcoming = self._reminders(self.data, dt_util.now())
        if due:
            self._reminded |= {key for key, _ in due}
            self.events = [event for _, event in due]
            await self._async_save()
            self.async_update_listeners()
            self._fire_on_bus(self.events)
        self._schedule_reminder(upcoming)

    @callback
    def _fire_on_bus(self, events: list[OutageEvent]) -> None:
        """Repeat the events on the bus, where one automation sees every address."""
        if not events:
            return
        entry = self.config_entry
        device = dr.async_get(self.hass).async_get_device_by_identifier(
            (DOMAIN, entry.entry_id), entry.entry_id
        )
        location = (device.name_by_user or device.name) if device else None
        for event in events:
            self.hass.bus.async_fire(
                EVENT_OUTAGE,
                {
                    "event_type": event.type.value,
                    "device_id": device.id if device else None,
                    "entry_id": entry.entry_id,
                    "location": location or entry.title,
                    **event.attributes,
                },
            )

    async def async_shutdown(self) -> None:
        """Stop the reminders, then the coordinator."""
        self._schedule_reminder(None)
        await super().async_shutdown()

    async def _async_save(self) -> None:
        state: StoredState = {
            "place": self._place,
            "preferences": self.preferences.key,
            "outages": self._known or {},
            "watch": self._watch.state,
            "reminded": sorted(self._reminded),
        }
        if state != self._saved:
            self._saved = state
            await self._store.async_save(state)

    def build_data(self, report: Report, now: datetime) -> OutagesData:
        """Keep the outages the preferences ask for."""
        reported = [
            matched
            for matched in report.outages
            if self.preferences.reports(matched) and not matched.outage.has_ended(now)
        ]
        reported.sort(key=lambda matched: (matched.outage.start, matched.outage.id))
        return OutagesData(
            outages=tuple(reported),
            fetched_at=report.fetched_at,
            skipped=report.skipped,
            published=report.published,
        )


async def async_remove_store(hass: HomeAssistant, entry_id: str) -> None:
    """Forget what was seen at a location whose entry is being removed."""
    store: Store[StoredState] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")
    await store.async_remove()
    for issue in (ISSUE_REGION_UNKNOWN, ISSUE_NOT_SERVED):
        ir.async_delete_issue(hass, DOMAIN, f"{issue}_{entry_id}")
