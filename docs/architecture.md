# Architecture

How the integration turns the outage lists of Polish distribution system
operators into entities, events and a dashboard, and why it is built the way it is. Read this before a larger
change; [CONTRIBUTING.md](../CONTRIBUTING.md) covers the setup and the checks.

## At a glance

```mermaid
flowchart LR
    subgraph internet[Internet]
        feed[(PGE Dystrybucja<br>outage feed)]
        tauron[(TAURON Dystrybucja<br>outage service)]
        energa[(Energa Operator<br>outages page and list)]
        enea[(Enea Operator<br>district pages and search)]
        stoen[(Stoen Operator<br>public portal API)]
        gugik[(GUGiK<br>geocoder, land register)]
    end

    subgraph ha[Home Assistant]
        flow[Config flow] -- "address → TERYT codes and plot, once" --> gugik
        flow -- "up? serves the address?" --> feed
        flow -- "up? serves the address?" --> tauron
        flow -- "up?" --> energa
        flow -- "up? named in a planned outage?" --> enea
        flow -- "up?" --> stoen
        pge[Operator PGE<br>region feed cache, matching] -- "region list, every 5 min" --> feed
        tau[Operator TAURON<br>commune cache, messages] -- "commune list, every 5 min" --> tauron
        ene[Operator Energa<br>list cache, messages] -- "version every 5 min, list when it changes" --> energa
        nea[Operator Enea<br>district cache] -- "district pages, every 5 min" --> enea
        sto[Operator Stoen<br>list cache] -- "all outages, every 5 min" --> stoen
        coord[Coordinator<br>one per address] -- "Watch: update" --> pge
        coord -- "Watch: update" --> tau
        coord -- "Watch: update" --> ene
        coord -- "Watch: update" --> nea
        coord -- "Watch: update" --> sto
        pge --> match[house_numbers]
        tau --> text[handwritten]
        nea --> text
        text --> match
        ene --> match
        sto --> match
        coord <--> store[(Store<br>seen outages, operator state)]
        coord --> entities[Binary sensors · Sensors<br>Calendar · Event]
        coord --> repairs[Repair issues]
        coord --> ws[WebSocket<br>subscription]
    end

    ws --> card[Dashboard card<br>and strategy]
```

One config entry watches one address. Everything that knows nothing about
Home Assistant lives in its own module and is tested on its own.

Each operator has a package in `operators/`, which reads what it publishes
and relates it to a watched location. The rest of the integration talks to
operators only through the contract in `operators/__init__.py`:

- an `Operator` (one per Home Assistant, shared by its locations) checks its
  service and starts a `Watch` of a location;
- a `Watch` updates into a `Report`: every related outage with its
  `Proximity`, when it was fetched, the operator's area of the location (a
  region or a commune), whether the operator serves it, the outages page
  with the location filled in where the operator's site takes it, and when
  to update next if not as usual; its `state` is kept across restarts.

The config entry names its operator, which the user chooses; an operator
that can tell it serves the address (`Operator.async_serves`) is suggested.
PGE Dystrybucja, TAURON Dystrybucja, Energa Operator, Enea Operator and
Stoen Operator are registered in
`operators/registry.py`.

| Module | Home Assistant? | Responsibility |
| --- | --- | --- |
| `models.py` | no | The shared model every operator is read into: `Outage`, `OutageAddress`, `TimeWindow`, times in Europe/Warsaw. |
| `house_numbers.py` | no | Parses free-text house number lists into numbers, ranges, sides of a street and plots. |
| `matching.py` | no | The watched `Location`, the `Proximity` scale every operator relates outages on, and the `Scope` that decides what is reported. |
| `handwritten.py` | no | Finds a watched place in an outage text written by hand, as TAURON's and Enea's dispatchers write them: the locality, then the street within its part of the text, then the house numbers or the plot. |
| `operators/` | no | The contract between the integration and its operators (`Operator`, `Watch`, `Report`, errors), and the registry of operators. |
| `geocoding.py` | aiohttp | The GUGiK client: free text to localities, streets and TERYT codes. |
| `plots.py` | aiohttp | The ULDK client: the plot of land under a point, and plots by identifier or by precinct and number. |
| `operators/pge/` | aiohttp | PGE Dystrybucja: the feed client with its errors and a two-byte reachability check (`api`), reading entries into the shared model (`feed`), learning the region of a location (`regions`), and the districts of Łódź (`districts`); matching by TERYT code (`matching`); the operator, which shares region feeds between locations and learns their regions (`operator`). |
| `operators/tauron/` | aiohttp | TAURON Dystrybucja: its register looked up by TERYT code, and outages by address or commune (`api`, `models`); the operator, which reads the outages of a location's commune, shared between its locations, and relates them by address point or by text (`operator`). |
| `operators/energa/` | aiohttp | Energa Operator: its outages page for the list's current version, and the list itself (`api`, `models`); the places read from an outage's text and related to a location (`messages`); the operator, which shares the list and reads it again only when it changes (`operator`). |
| `operators/enea/` | aiohttp | Enea Operator: the pages for printing a district's planned outages and failures, and the search of planned outages (`api`, `models`); the operator, which finds a location's district, shares the district's pages and relates their outages by text (`operator`). |
| `operators/stoen/` | aiohttp | Stoen Operator: the public API of its outage portal, planned outages page by page and the failures (`api`, `models`); the operator, which shares the list and relates outages by street and house, and failures also by their outline (`operator`). |
| `coordinator.py` | yes | Updating through the operator, filtering by the options, event detection, reminders, persistence, repair issues. |
| `entity.py` and the platforms | yes | Entities, and their refresh at outage window boundaries. |
| `config_flow.py` | yes | Address lookup, choice among ambiguous places, the operator the user names, reconfiguration, options. |
| `websocket_api.py`, `frontend.py` | yes | Data for the card, and serving the card itself. |
| `frontend/` | browser | The card and the dashboard strategy (TypeScript, Lit). |

## One update, step by step

1. The coordinator asks its operator's `Watch` for a `Report`. For PGE
   Dystrybucja that is its region's list: locations in the same region share
   one download for four minutes; the server caches the feed for five, so
   polling faster gains nothing. For TAURON Dystrybucja it is its commune's
   list, shared the same way between the locations in the commune. For
   Energa Operator it is its one list, downloaded again only when its
   outages page names a new version. For Enea Operator it is its district's
   planned outages and failures, for Stoen Operator all of Warsaw's.
2. Each entry becomes an `Outage`. Entries that cannot be read are skipped and
   counted, never fatal.
3. The operator relates every outage to the location; for PGE,
   `match_outages` does it by TERYT code, for TAURON and Enea
   `handwritten.classify_message` finds the place in the outage's text. The coordinator drops outages
   whose proximity is not reported under the current `Scope`, or whose kind
   is switched off, or which have ended.
4. `detect_events` compares the result with what was stored after the last
   update and yields `planned_outage_announced`, `failure_reported`,
   `outage_rescheduled`, `outage_revoked` and `outage_cleared`.
5. The new state is saved, listeners are notified: entities write their
   state, the event entity fires once per event, and every subscribed card
   receives the outages.

## Matching

PGE lists affected places with [TERYT](https://eteryt.stat.gov.pl/) codes:
SIMC for localities and ULIC for street names. Matching compares codes and
falls back to normalized names only when a code is missing. A ULIC code
names a street *name*, shared by every "Polna" in the country, so a street
matches only together with its locality.

The feed lists Łódź by its five districts, each with a SIMC and a commune
code of its own, while the geocoder only knows the whole city.
`operators/pge/districts.py` holds the five: a location in Łódź matches any of them, and
the config flow accepts a district by name.

The outline polygons in the feed are not used: in a sample, most affected
addresses lay outside their outage's outline.

House numbers are free text: lists, ranges (`1 - 6`, `od nr 1 do 17`),
sides of a street written before or after a range (`nr parzyste od 2 do 18`,
`2-34 parzyste`), to the end of a street (`od 32 do końca`), forms like
`K/520`, `16/A` or `7 M`, and prose. Parsing is deliberately generous: every
number in the text counts, and a list that is only prose counts as
*uncertain*. Plots (`dz. 24/35`), stations and cable joints are no house
numbers but may be any house: a list that names only those is *uncertain*
too. A false alarm is better than a missed outage.

The plot under the watched house is the exception. The config flow looks it
up once in GUGiK's land register service (ULDK), from the address point the
geocoder gave, and an entry added before that gets it in the background at
its next start. A plot number is unique only within its precinct, which
streets do not divide: a listed plot is the `address` where the text names
no street or the watched one, but not after another street, whose plot it
may be in another precinct of the same town.

A plot can also be watched without an address. The geocoder finds it in
ULDK and places it in the locality its precinct is named after, in the same
commune, or else in the locality of the nearest address point, as town
precincts are named by codes. Its street is not known: an outage that names
the plot is `address`, one of the whole locality `locality`, one of a whole
street `uncertain`, and one that lists other numbers `same_locality`.

A location without a house number watches its whole street or locality:
an outage of any house in it affects the place itself, so it is `address`,
and `street` or `locality` only when all of it is affected. Numbers listed
without a street are `uncertain` for a watched street, which they may not be
on.

The `Proximity` scale, from most to least specific: `address`, `street`,
`locality`, `uncertain`, `same_street`, `same_locality`, `same_commune`. The
first four affect the location itself; the rest are reported only under a
wider `Scope`.

TAURON Dystrybucja and Enea Operator write the affected places as free
text only, each region in its own way. Their text is not parsed into addresses: it is searched
for the watched place, the locality first (also declined after *w*, as in
*w Nowym Targu*), then the street within that locality's part of the text,
then the house numbers or the plot under the house after the street. Other
plots, stations, estates, hamlets and prose make the result *uncertain*. Where TAURON lists the address
points of an outage and knows the watched house, that decides first. The
search is `handwritten.py`, shared by both.

A street's house numbers end where the next name begins, and a number may
begin one: *3 Maja*, *40 Lecia*, *1 Pułku*, *3-go Maja*. A number followed
by a month, an anniversary, a military unit or an ordinal ending does; one
followed by a locality (*Kukki:*, *Kukki ul.*) or a line break does not.
Where the text cannot tell, as in *Lipowa 2, 74 Kukki 12*, both readings
are tried: if they disagree whether the watched house is affected, it is
*uncertain*. `mise run corpus:evaluate` lists the streets operators name
with a number first that the search would not know.

Stoen Operator serves the capital only, by its TERYT code, so its outages
name streets alone, each with its house numbers, and are related by
`matching.relate_listing` like PGE's; street names are compared by
`matching.same_street`, which allows a first name or a prefix on either side.
A failure whose outline covers the location's address point, which never
leaves Home Assistant, is `uncertain` where its houses do not name it.

Energa Operator writes the places from its records, always the same way,
so its text is parsed into places: a locality, then *ulica* or *ulice* and
its streets with their houses, or the houses right after a locality without
streets. A name in a list of streets may also be the next locality, one
without streets, so it is read as either. Plots carry their precinct
(`0008.78/1`) and match the plot under the house only in the same precinct.
Only outages in the location's county, by TERYT code, and commune, by name,
are related to it; the rules for each place are those of PGE, shared in
`matching.relate_listing`.

## PGE's regions

Filtering the feed by region cuts a download from megabytes to tens of
kilobytes, but there is no published list of regions. The first update
therefore downloads the national list and picks the region that most
outages in the same locality, then commune, then county belong to. The
region is stored and verified against the national list once a day. Until
it is known, the national list is polled every 30 minutes, then twice as
long after each check that finds nothing, up to every 6 hours, and a repair
issue explains that the address may be outside PGE Dystrybucja's area.

The feed also takes a TERYT filter (`type=teryt&citySym=…&streetSym=…`),
which PGE's pages use. It is not used: it selects outages by their area on
the map, not by the addresses they list, and missed outages that name the
very address in a test. PGE's locality search (`falcon.gkpge.pl`) knows
only the localities PGE serves; it suggests PGE as the operator of an
address during setup.

## Events

Each reported outage is remembered as a small fingerprint: kind, proximity,
description, windows and whether it was revoked. The first update after
setup is a baseline and fires nothing; so does the first update after the
options change, since the set of reported outages changes with them. The
fingerprints are stored, so a restart does not repeat news. The store names
the operator and address it is about: once the entry is reconfigured to
another, all of it is dropped, the operator's `state` included. An outage
that disappears before the end of its last window is *cleared*; one that
ends on time disappears silently.

Every event is repeated on the event bus as `poland_power_outages_event`
with the device, entry and name of the address, so one automation (the
blueprint, for one) serves all addresses.

Reminders are time-based events: `planned_outage_reminder` fires the
configured number of hours before each window of a reported planned outage.
The coordinator schedules the next one, fires those due at each update too
(after a restart within the reminder time), and stores which windows it has
reminded of, so none is repeated.

## Time

States depend on the clock as much as on the feed: an outage starts at
08:00 whether or not an update happens at 08:00. Every entity schedules a
refresh at the next window boundary of any reported outage, so binary
sensors, the restoration sensor and the calendar change on the minute.

## The card

The card is bundled with esbuild into `www/`. It is not committed: the
release workflow builds it into the zip, so HACS installs it with the
integration. `frontend.py` serves it under a URL that
carries a hash of its content and registers it as an extra module, so it
loads on every dashboard without a resource, is cached for a month, and is
replaced right after an update.

The card subscribes to `poland_power_outages/subscribe_outages` for its
device and receives the outages after every update. When the config entry
reloads, the subscription ends with `{"reload": true}` and the card
subscribes again. Status, countdowns and formatting are computed in the
browser, in Home Assistant's time zone and clock format.

The dashboard strategy builds a section per address and a shared calendar,
and regenerates when the entity or device registry changes.

## Tests

- The Python suite runs against Home Assistant through
  `pytest-homeassistant`, which Home Assistant publishes with each of its
  releases. Fixtures are recordings of each
  operator's live service and of the geocoder, with every place name, code
  and coordinate replaced by consistent stand-ins.
- `test_house_numbers.py` checks every list of a full national snapshot:
  no number written by PGE may be lost.
- The card is tested with vitest in happy-dom; formatting tests pin the time
  zone to Europe/Warsaw. Property-based tests (fast-check) check the status
  and formatting invariants on generated outages and dates.
- `tests/fuzz/` fuzzes, with Atheris, everything that reads the operators'
  publications:
  - `house_numbers`: the house number parser, seeded with every list of
    the national snapshot; no number it recognizes may be lost.
  - `entries`: every operator's reader of entries, with real ones mutated
    into any shape, and Enea's blocks with text spliced in. An entry may
    only be rejected as unreadable, never fail the update.
  - `messages`: any text, seeded with the operators' texts, searched for
    places taken from it; whatever Energa's reader finds in a text must be
    matched again when watched.
  - `written`: texts put together from localities, streets, houses and
    plots the way TAURON's and Enea's dispatchers and Energa's records
    write them; every house written must be matched at its address.

  CI fuzzes each for a minute on every change and a quarter of an hour
  weekly; `mise run fuzz` runs them locally in an x86-64 container, the
  only platform Atheris is published for.
- `scripts/corpus.py` keeps a corpus of real outages in `.corpus/`, outside
  git, and measures matching on it: for a sample of the addresses outages
  name, listed or picked out of their text and looked up with GUGiK's
  geocoder, each outage must match its own address as `address`. Each run
  is compared with the one before, so a change to matching shows what it
  fixes and what it breaks. See CONTRIBUTING.md.
- `scripts/live_check.py` asks every operator's service, and GUGiK's, through
  the integration's own clients, about public offices and whole lists, and
  fails if one answers otherwise than expected or most of its outages cannot
  be read. One that is down, with no answer, a server error or a maintenance
  page, is only marked so, as there is nothing to fix here. The *Live check*
  workflow runs it daily and on changes to it: it files an issue labelled
  `live check`, updates it while operators' services fail or are down and
  closes it once all answer again. GUGiK being down does not keep the issue
  open: it answers elsewhere but not GitHub's runners, so `--only gugik` checks it
  from another machine, where its being down does count. The services are
  undocumented; this is how a change to one is noticed before users report it.

## Decisions

| Decision | Why |
| --- | --- |
| PGE: codes, not polygons | The polygons miss most addresses; TERYT codes match exactly. |
| Generous parsing, *uncertain* | Missing an outage is worse than an occasional false alarm. |
| PGE: learned region | No published list; filtering saves PGE's servers and users' bandwidth. |
| TAURON: the commune's list | Asking by address returns the same outages as the commune's list, which the locations in a commune share; the house number is sent once, to find TAURON's id of the house. |
| Enea: the pages for printing, each in a session of its own | They are the lightest pages Enea offers, a few kilobytes compressed. They show the list viewed last in the session, so after a district's failures its planned outages would show failures again; no session is kept between requests. |
| Enea: a failure starts when first seen | Enea gives only a failure's expected end; the moment it was first seen is kept, so its start does not move after a restart. |
| Stoen: the portal's public API | The portal's own pages read it; the older paths without `/public` answer 403. All of Warsaw is a few kilobytes, so nothing about an address is sent. |
| Energa: the list by its version | The list is half a megabyte, neither compressed nor cacheable; the outages page, a fifteenth of that, names its version, and the list is downloaded only when that changes. |
| One entry per address | Each address has its own operator, area, options and device. |
| No services | Entities, the calendar and the event entity cover the use cases. |
| Card bundled, URL hashed | Works right after installation and never shows a stale build. |
| No third-party library | Three small HTTP clients do not justify a package to maintain. |

## Where to change what

| Change | Files |
| --- | --- |
| A new house number phrasing | `house_numbers.py`, `tests/test_house_numbers.py` |
| How outages relate to an address | the operator's package: `operators/pge/matching.py` and `tests/test_pge_matching.py`, `operators/energa/messages.py` and `tests/test_energa_messages.py`; for TAURON and Enea `handwritten.py` and `tests/test_tauron_messages.py`. `mise run corpus:evaluate` before and after shows what changes on real outages |
| A new entity | a platform module, `scripts/translations.py`, `icons.json`, README |
| User-facing text | `scripts/translations.py` (then `mise run translations`), `frontend/src/localize.ts` |
| An event type | `coordinator.py` (`OutageEventType`, `detect_events`), translations, the blueprint |
| The card | `frontend/src/`, then `mise run build` |
| An option | `const.py`, `config_flow.py`, `coordinator.py` (`Preferences`), translations, README |
| A new operator | a package in `operators/` with an `Operator` and its `Watch`, registered in `operators/registry.py`; `tests/fixtures/<operator>/`, `tests/test_<operator>_*.py` |
