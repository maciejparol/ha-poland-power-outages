<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maciejparol/ha-poland-power-outages/main/custom_components/poland_power_outages/brand/dark_logo@2x.png">
  <img alt="Power Outages Poland" src="https://raw.githubusercontent.com/maciejparol/ha-poland-power-outages/main/custom_components/poland_power_outages/brand/logo@2x.png" height="88">
</picture>

# Power Outages Poland for Home Assistant

**Planned power outages and power failures announced by Polish distribution
system operators, for your address.** All [five large
operators](#operators) are supported: PGE Dystrybucja, TAURON Dystrybucja,
Energa Operator, Enea Operator and Stoen Operator.

[![CI](https://github.com/maciejparol/ha-poland-power-outages/actions/workflows/ci.yml/badge.svg)](https://github.com/maciejparol/ha-poland-power-outages/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/maciejparol/ha-poland-power-outages/badge)](https://scorecard.dev/viewer/?uri=github.com/maciejparol/ha-poland-power-outages)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17336/badge)](https://www.bestpractices.dev/projects/17336)
[![HACS](https://img.shields.io/badge/HACS-custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-18BCF2.svg)](https://www.home-assistant.io/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Quality scale: Platinum, self-assessed](https://img.shields.io/badge/quality%20scale-platinum%20(self--assessed)-6E4A9E.svg)](custom_components/poland_power_outages/quality_scale.yaml)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maciejparol/ha-poland-power-outages/main/docs/images/dashboard-dark.png">
  <img alt="The ready-made dashboard: a power failure in progress with its expected end, the next planned outages and a shared calendar" src="https://raw.githubusercontent.com/maciejparol/ha-poland-power-outages/main/docs/images/dashboard-light.png">
</picture>

</div>

**[Documentation](https://maciejparol.github.io/ha-poland-power-outages/en/)** ·
[ready-made automations](https://maciejparol.github.io/ha-poland-power-outages/en/automations/) ·
[FAQ](https://maciejparol.github.io/ha-poland-power-outages/en/faq/)

> 🇵🇱 **Po polsku:** pełna instrukcja jest w [README.pl.md](README.pl.md)
> i w [dokumentacji](https://maciejparol.github.io/ha-poland-power-outages/).
> Integracja pokazuje planowane wyłączenia prądu i awarie ogłaszane przez
> operatorów systemów dystrybucyjnych dla wybranego adresu, z kartą na
> dashboard, kalendarzem i powiadomieniami na telefon, a jej interfejs jest
> po polsku.

## Contents

- [Features](#features)
- [Use cases](#use-cases)
- [Operators](#operators)
- [How it works](#how-it-works)
- [Installation](#installation)
- [Configuration](#configuration)
- [Entities](#entities)
- [Events and automations](#events-and-automations)
- [Notifications blueprint](#notifications-blueprint)
- [Dashboard](#dashboard)
- [How close is an outage?](#how-close-is-an-outage)
- [Known limitations](#known-limitations)
- [FAQ and troubleshooting](#faq-and-troubleshooting)
- [Removal](#removal)
- [Privacy](#privacy)
- [Contributing](#contributing)

## Features

- **Your address, not a map area.** Outages are matched against the address:
  at PGE Dystrybucja by its official TERYT codes and the listed house
  numbers, including ranges, even and odd sides of a street and whole
  localities; at TAURON Dystrybucja by the house itself where TAURON lists
  it, and otherwise in the text it writes; at Energa Operator and Enea
  Operator in the text they write; at Stoen Operator by the streets and
  houses it lists. Where an outage names plots of land
  instead of houses, the plot under the house counts too.
- **Planned outages and failures** with their exact time windows. States
  change at the minute an outage starts or ends, not at the next refresh.
- **When power comes back.** A sensor with the expected restoration time,
  updated whenever the operator moves it.
- **A dashboard in one click** and a card for any dashboard, live, in light
  and dark themes.
- **A calendar** with every outage window, ready for calendar triggers
  ("15 minutes before an outage…").
- **News as events**: announced, rescheduled, cancelled and cleared
  outages, never reported twice, even across restarts.
- **Phone notifications** through a blueprint, to every phone in the
  household, with failures sent as time-sensitive alerts and a reminder
  before planned outages; optionally kept among Home Assistant's own
  notifications too, or handed to actions of your own.
- **Several addresses**: home, a holiday cottage, your parents.
- **Configurable**: how far from the address an outage still counts, which
  kinds, how far ahead.
- **Light on the operators' servers.** Only your distribution region (PGE)
  or commune (TAURON) is downloaded, once per 5 minutes, shared by all
  addresses in it. Energa publishes one list for its whole area, which is
  downloaded only when it changes; Enea's district pages are a few
  kilobytes each, and so is Stoen's list for all of Warsaw.
- **English and Polish.**

## Use cases

- **Plan around a maintenance outage**: a notification when it is
  announced, a reminder the evening before, and the calendar for the week.
- **Shut equipment down cleanly** before power goes: a server, a NAS, a
  heat pump, with a calendar trigger a few minutes before the start.
- **Know when power should come back** during a failure, and get told when
  the failure is cleared early.
- **Keep an eye on another place**: a holiday cottage, your parents' house,
  a small business, a farm.
- **Watch a whole street or locality**, for example as a building
  administrator or a village administrator.
- **A wall tablet** with the ready-made dashboard.

## Operators

Electricity in Poland is delivered by five large distribution system
operators, each in its own area, and each publishes its outages in its own
way. The integration reads them one by one:

| Operator | Area | Status |
| --- | --- | --- |
| PGE Dystrybucja | eastern and central Poland, part of Warsaw | supported |
| TAURON Dystrybucja | southern Poland | supported |
| Energa Operator | northern and central Poland | supported |
| Enea Operator | western Poland | supported |
| Stoen Operator | Warsaw | supported |

Your electricity bill names your operator. The small local operators of
industrial estates and railways publish no outage lists and are not
covered.

## How it works

### PGE Dystrybucja

PGE Dystrybucja publishes its outages, planned and unplanned, as a public
list behind [its outage pages](https://pgedystrybucja.pl/wylaczenia/planowane-wylaczenia).
Each entry names the affected localities and streets with their
[TERYT](https://eteryt.stat.gov.pl/) codes, and the affected houses as free
text: `33, 33b, 34`, `od nr 1 do 27`, `2-34 parzyste 1-15 nieparzyste`,
`K/520`…

1. **Setup.** The address you type is resolved to TERYT codes with the
   public geocoder of [GUGiK](https://www.geoportal.gov.pl/), the Polish
   geodesy office, and the plot of land under the house is found from its
   coordinates in GUGiK's land register service. Neither is asked again.
2. **Region.** The integration finds which of PGE's distribution regions
   serves the address from outages published around it, remembers it and
   checks it again daily.
3. **Updates.** Every 5 minutes it downloads that region's list (tens of
   kilobytes) and matches every entry against the address: the locality and
   street by code, the house number, or the plot under the house, against
   PGE's list.
4. **Reporting.** Matching outages become entity states, calendar events and
   events; their start and end move the states exactly on time.

Where PGE's wording cannot be interpreted reliably, the outage is reported as
[*uncertain*](#how-close-is-an-outage) rather than ignored: a false alarm is
better than a missed outage.

### TAURON Dystrybucja

TAURON Dystrybucja's outage service knows every locality and street by its
TERYT codes, and where it knows the houses an outage affects, it lists them.
The places themselves are written by hand, each region in its own way:
`Gliwice: Okrzei 6, 6 A`, `Opole ul. Krapkowicka 15-19 i 14-18a`, villages
with numbers only, hamlets, plots.

1. **Setup.** The address is looked up in TAURON's register by its TERYT
   codes, and once by its house number, to find TAURON's own id of the
   house. If TAURON says it does not serve the address, a repair says so.
2. **Updates.** Every 5 minutes the outages of the address's commune are
   downloaded, shared by all addresses in it.
3. **Matching.** An outage that lists the house is at the address. Any
   other outage's text is searched for the locality, then for the street
   within that locality's part of the text, then for the house number after
   the street. The plot under the house counts as the house; other plots,
   estates, hamlets and prose make it *uncertain*.

### Energa Operator

Energa publishes every outage of its area in one list, with the county's
TERYT code and the commune's name, and the affected places as text written
from its records: a locality, then *ulica* or *ulice* and its streets with
their houses, or the houses right after a locality without streets:
`Droszew ulica Kościelna 11, 14, Gałązki Wielkie 4, od 7 do 10`. Plots carry
their precinct, `0008.78/1`.

1. **Setup.** Nothing is sent to Energa: it has no register to look the
   address up in.
2. **Updates.** Every 5 minutes Energa's outages page is read to see whether
   the list has changed; the list itself, about half a megabyte, is
   downloaded only then, and shared by all addresses.
3. **Matching.** An outage in the address's county and commune is read
   place by place: the locality and street by name, the house number or the
   plot, in its precinct, against what is listed. Until Energa has published
   an outage in the address's county, a repair says it is not known yet
   whether Energa serves it.

### Enea Operator

Enea publishes the planned outages and the failures of each of its 31
distribution districts on pages of its own, with the times written for
machines and the places written by hand, as TAURON's are:
`Przeźmierowo: ul. Magazynowa od 1 do 25 nieparzyste, ul. Lotnicza 3`.
A failure gives only its expected end.

1. **District.** The address's district is found once: by Enea's search, the
   district whose planned outages name the locality, or else its commune;
   failing that, the district whose failures name it. Until then a repair
   says it is not known yet whether Enea serves the address, and the search
   is repeated, every 30 minutes at first and then less often, up to every
   6 hours.
2. **Updates.** Every 5 minutes the district's planned outages and failures
   are downloaded, a few kilobytes, shared by all addresses in it.
3. **Matching.** Each outage's text is searched for the locality, street and
   house number, as TAURON's. A failure starts, as far as the integration
   knows, when it was first seen, and lasts until Enea marks it removed.

### Stoen Operator

Stoen serves the capital only. Its outage portal reads a public API, as the
integration does: the planned outages with their streets and the houses on
each (`4 - 10A, 15`), and the failures on low- and high-voltage lines,
listed house by house and outlined on the map.

1. **Setup.** Nothing is sent to Stoen; an address in Warsaw, by its TERYT
   code, is suggested as Stoen's.
2. **Updates.** Every 5 minutes all of Stoen's outages are downloaded, a few
   kilobytes, shared by all addresses.
3. **Matching.** The street and the house number are compared with what is
   listed. A failure whose outline covers the address point but whose
   houses do not name it is *uncertain*.

## Installation

### HACS

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maciejparol&repository=ha-poland-power-outages&category=integration)

1. Open HACS, then **⋮ → Custom repositories**, add
   `https://github.com/maciejparol/ha-poland-power-outages` as an **Integration**.
2. Find **Power Outages Poland** and download it.
3. Restart Home Assistant.

### Manually

Download `poland_power_outages.zip` from the
[latest release](https://github.com/maciejparol/ha-poland-power-outages/releases/latest),
unpack it into `custom_components/poland_power_outages` in your configuration
and restart Home Assistant. The *Source code* archives lack the dashboard card.

## Configuration

[![Open your Home Assistant instance and start setting up Power Outages Poland.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=poland_power_outages)

**Settings → Devices & services → Add integration → Power Outages Poland**, then
enter the address:

| You enter | It watches |
| --- | --- |
| a town, street and house number, e.g. `Łódź, Piotrkowska 104` | one house |
| a village and house number | one house in a village without streets |
| a town and street, e.g. `Łódź, Piotrkowska` | the whole street |
| a locality alone | the whole locality |
| a district of Łódź, e.g. `Łódź-Polesie` | the whole district |
| a precinct (*obręb*) and plot number, e.g. `Nowa Wieś, dz. 24/35`, or the plot's identifier from the land register | one plot without an address, such as an allotment or a building site |

If the name is ambiguous (there are many villages called *Nowa Wieś*), you
pick the right one from a list showing the commune, county and voivodeship.
A flat number, as in `104 m. 5` or `104/5`, is left out. Where the address
register has no exact match, similar addresses are listed to confirm: a
street written shorter than registered, or a house it numbers together with
its neighbour, such as `46/47` for `47`. An address is never taken for a
similar one without asking.

A plot without an address is found in GUGiK's land register service and
watched in its locality: the precinct of the same name in the same commune,
or else the locality of the nearest address. An outage that names the plot
is at the address and one of the whole locality is too; one of a whole
street is *uncertain*, as the plot's street is not known. If many plots
share the precinct's name and number (there are dozens of *Nowa Wieś*),
enter the identifier, which [Geoportal](https://www.geoportal.gov.pl/)
shows for any plot.

Then you choose the [operator](#operators) that delivers electricity to the
address. Its name is on the electricity bill, as the distribution system
operator (OSD), which is not always the company that sells the electricity.
An operator that confirms it serves the address is already selected: PGE
Dystrybucja and TAURON Dystrybucja can tell for most addresses, Energa
Operator and Enea Operator only where a current outage names the locality,
and Stoen Operator for any address in Warsaw, where PGE Dystrybucja serves
some streets too.

<img alt="Choosing the operator: the one that confirms it serves the address is selected" src="https://raw.githubusercontent.com/maciejparol/ha-poland-power-outages/main/docs/images/config-flow-operator.png" width="620">

PGE Dystrybucja lists outages in Łódź by its five districts (*Łódź-Bałuty*,
*-Górna*, *-Polesie*, *-Śródmieście*, *-Widzew*), which the address lookup
does not know. An address in Łódź is entered as usual and matches whichever
district its outages are listed under; a district on its own is watched
whole.
Add the integration again for every other address.

<img alt="Setting up an address" src="https://raw.githubusercontent.com/maciejparol/ha-poland-power-outages/main/docs/images/config-flow.png" width="620">

To change the address later: **⋮ → Reconfigure** on the entry.

### Options

**Configure** on the entry:

| Option | Default | |
| --- | --- | --- |
| Report outages at | This address | How far from the address an outage still counts: *this address*, *this street*, *this locality* or *this commune*. Outages of the whole street or locality always count. |
| Report uncertain outages | on | Report outages whose list of houses cannot be interpreted reliably. |
| Kinds of outages | planned, failures | Turning a kind off also removes its entities. |
| Look-ahead | 14 days | How far ahead *Upcoming planned outages* counts. |
| Show cancelled outages in the calendar | off | Keep cancelled planned outages in the calendar, marked as such. |
| Reminder before a planned outage | 12 h | When to send the `planned_outage_reminder` event; 0 sends none. |

## Entities

Each address is a device with these entities. Their names follow your
Home Assistant language.

| Entity | Type | State |
| --- | --- | --- |
| Power outage | binary sensor | On while any reported outage is in progress. |
| Power failure | binary sensor | On while a failure is in progress. |
| Planned outage | binary sensor | On while a planned outage is in progress. |
| Expected power restoration | timestamp | When power should come back; unknown when it is on or PGE gives no estimate. |
| Next planned outage | timestamp | Start of the next planned outage. |
| Upcoming planned outages | number | Planned outages starting within the look-ahead. |
| Active failures | number | Failures in progress. |
| Outages | calendar | Every outage window as an event. |
| Outage updates | event | News about outages, see [below](#events-and-automations). |
| Last update | timestamp | When the list was last downloaded. Diagnostic, disabled by default. |

The binary sensors and *Next planned outage* describe their outage in
attributes: `outage_id`, `kind` (`planned`, `failure`), `proximity`
([how close](#how-close-is-an-outage)), `start`, `end` and `description`.

## Events and automations

*Outage updates* fires one event per change:

| Event type | When |
| --- | --- |
| `planned_outage_announced` | A planned outage is published. |
| `failure_reported` | A failure is reported. |
| `outage_rescheduled` | An outage's time changes; `previous_start`, `previous_end` and `previous_windows` hold the old one. |
| `outage_revoked` | A planned outage is cancelled. |
| `outage_cleared` | An outage disappears before its expected end, typically a failure fixed early. |
| `planned_outage_reminder` | A planned outage starts within the reminder time set in the options; `start` and `end` are those of the window about to start. |

Each event carries the same attributes as the sensors. Nothing is reported
for outages that were already known when the address was added, and nothing
twice after a restart. An outage announced within the reminder time gets no
separate reminder.

`windows` lists every window of the outage, each with its `start` and
`end`: work over several days has a window a day, which `start` and `end`
alone would show as one outage through the nights.

Every event is also fired on the event bus as `poland_power_outages_event`,
with `event_type`, `device_id`, `entry_id` and `location` (the address's
name) added to its attributes. One automation that listens to it serves every
watched address, including addresses added later:

```yaml
triggers:
  - trigger: event
    event_type: poland_power_outages_event
    event_data:
      event_type: failure_reported
actions:
  - action: notify.mobile_app_phone
    data:
      title: "Power failure – {{ trigger.event.data.location }}"
      message: "{{ trigger.event.data.description }}"
```

<details>
<summary><b>Example:</b> notify about a failure with the expected end</summary>

```yaml
triggers:
  - trigger: state
    entity_id: event.home_outage_updates
    not_from: [unknown, unavailable]
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type == 'failure_reported' }}"
actions:
  - action: notify.mobile_app_phone
    data:
      title: Power failure at home
      message: >-
        {% set end = trigger.to_state.attributes.end %}
        Power expected back {{ (end | as_datetime | as_local).strftime('%H:%M') if end else 'at an unknown time' }}.
```

</details>

<details>
<summary><b>Example:</b> shut a server down 15 minutes before a planned outage</summary>

```yaml
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.home_outages
    offset: "-00:15:00"
actions:
  - action: button.press
    target:
      entity_id: button.nas_shutdown
```

</details>

More, from charging a car before a planned outage to a lamp that shows a
failure at your parents' house, are among the
[ready-made automations](https://maciejparol.github.io/ha-poland-power-outages/en/automations/).

## Notifications blueprint

[![Open your Home Assistant instance and show the blueprint import dialog.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmaciejparol%2Fha-poland-power-outages%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fpoland_power_outages%2Foutage_notifications.yaml)

Notifies phones with the Home Assistant app about every kind of news and
before planned outages, for every watched address, including addresses
added later, or only for the ones chosen. How long before a planned outage
to remind is an option of each address (12 hours by default). Messages are
in Polish or English:

> **Power failure – Home**<br>
> Power expected back: 14:00.
>
> **Planned power outage – Home**<br>
> 05.12 08:00–12:00, 06.12 08:00–13:00.
>
> **Outage rescheduled – Home**<br>
> 05.12 08:00–13:00 (was 04.12 08:00).
>
> **Power outage reminder – Home**<br>
> 05.12 08:00–13:00. Starts in 12 h.

Failures are sent as time-sensitive notifications, which get through Focus
modes on iOS and arrive with high priority on Android. Notifications about
the same outage replace each other instead of piling up. With *Also in Home
Assistant* on, the same notifications also appear among Home Assistant's
own, in the sidebar, until dismissed. *Actions of your own* run with every
notification, its title and message at hand: a speaker, a chat, a script
of yours. Phones are optional, and one that cannot be reached keeps
nothing else from going out.

Version 0.2 of the blueprint listens to the bus event rather than to one
address's entities. An automation made from an earlier version needs to be
created again after re-importing it: its *Outage updates*, *Next planned
outage* and *Reminder* inputs are gone.

From version 1.6 *Phone* is *Phones*. An automation made earlier keeps
notifying its one phone after the blueprint is imported again; choose more
in *Phones* when you edit it.

## Dashboard

### Ready-made dashboard

**Settings → Dashboards → Add dashboard → Power Outages Poland** (under
*Custom*). It shows every watched address and a shared calendar, and updates
itself when addresses are added or renamed.

### Card

The card comes with the integration: there is no resource to add. Pick
**Power Outages Poland** in the card picker, or:

```yaml
type: custom:poland-power-outages-card
device_id: 0123456789abcdef0123456789abcdef  # the address, picked in the editor
```

| Option | Default | |
| --- | --- | --- |
| `device_id` | | The address. |
| `title` | the address | Title above the status. |
| `max_items` | `5` | Outages listed below the status. |
| `show_addresses` | `false` | List the localities, streets and houses each outage covers, or its text where the operator lists none. |

<p>
  <img alt="Card during a power failure, dark theme" src="https://raw.githubusercontent.com/maciejparol/ha-poland-power-outages/main/docs/images/card-failure-dark.png" width="400">
  <img alt="Card with planned outages, light theme" src="https://raw.githubusercontent.com/maciejparol/ha-poland-power-outages/main/docs/images/card-planned-light.png" width="400">
</p>

Clicking the status opens the history of the *Power outage* sensor. The
footer names the operator and its area of the address (a region of PGE
Dystrybucja or Enea Operator, a commune of the others), and links to the
operator's outages page: TAURON's opens with the locality filled in, Enea's
with the district and Stoen's map at the address; PGE's page takes no
address. The card follows your theme, language, time zone and 12/24-hour
setting.

## How close is an outage?

Every outage is classified by how it relates to the address. The card shows
the classification as a label; automations get it as `proximity`.

| `proximity` | Meaning | Reported |
| --- | --- | --- |
| `address` | The house is listed, or falls into a listed range. When a whole street or locality is watched: any of its houses. | always |
| `street` | The whole street is affected. | always |
| `locality` | The whole locality is affected. | always |
| `uncertain` | Affected houses are described in words, e.g. *"odbiorcy zasilani ze stacji…"*, or numbered without a street. | by default |
| `same_street` | Other houses on the same street. | with *this street* or wider |
| `same_locality` | Other streets of the same locality. | with *this locality* or wider |
| `same_commune` | Other localities of the same commune. | with *this commune* |

## Known limitations

- **The five large operators.** The small local operators of industrial
  estates and railways publish no outage lists, see
  [Operators](#operators).
- **Unofficial sources.** The outage lists are not documented APIs. They can
  change or start rejecting requests; a repair issue then says so.
- **TAURON, Energa and Enea write places as text.** Where TAURON does not
  list the house, and always at Energa and Enea, an outage is found in its
  text; unusual
  wording is reported as *uncertain*, and a missed outage is worth an issue
  with the operator's exact text.
- **Failures arrive late.** An operator lists a failure once it has been
  reported, and its expected end is an estimate that may move. Enea gives
  no start: a failure starts when the integration first sees it.
- **House numbers are free text.** Unusual wording is reported as
  *uncertain* rather than skipped, which can mean an occasional false alarm.
  A missed outage is worth an issue with the operator's exact wording.
- **PGE's region is learned.** It needs at least one outage published in
  the same county. Until then PGE's national list is checked every 30
  minutes at first, then less often, up to every 6 hours, so the first
  outage there may be reported late.
- **No power, no Home Assistant.** Failure news at your own address only
  reaches you if Home Assistant and its internet connection run on a UPS.
- **Polish addresses only**, as the geocoder covers Poland.

## FAQ and troubleshooting

<details>
<summary><b>The operator lists an outage for my address, but Home Assistant does not.</b></summary>

Download the diagnostics (**Settings → Devices & services → Power
Outages Poland → ⋮ → Download diagnostics**; the address is redacted) and
[open an issue](https://github.com/maciejparol/ha-poland-power-outages/issues/new/choose)
with it and the operator's exact wording of the affected houses. House number lists
are free text, and every new phrasing found in the wild becomes a test case.

</details>

<details>
<summary><b>A repair says "No PGE Dystrybucja outages near …".</b></summary>

PGE's distribution region is learned from outages published in the same
county. Until there is one, the integration checks PGE's national list,
every 30 minutes at first and then less often, up to every 6 hours, and the
message stays; it disappears by itself once the region is known. If the
address is outside PGE Dystrybucja's area, nothing will ever be reported
for it: reconfigure the address (**⋮ → Reconfigure**) and choose the
operator named on the electricity bill.

</details>

<details>
<summary><b>A repair says "TAURON Dystrybucja does not serve …".</b></summary>

TAURON's service says the address is outside its area, so nothing will be
reported for it. Reconfigure the address (**⋮ → Reconfigure**) and choose
the operator named on the electricity bill as the distribution system
operator (OSD).

</details>

<details>
<summary><b>A repair says an operator "blocks the outage list".</b></summary>

The operator's server refused the request, most likely through its bot
protection.
Entities stay unavailable until it serves the list again, and the message
then disappears. If it persists, check for an update of the integration.

</details>

<details>
<summary><b>What happens during a failure at my own address?</b></summary>

Home Assistant loses power too, unless it runs on a UPS with a working
internet connection. Failure news is most useful for other addresses, when
you are away, or with a UPS. Operators publish a failure once it has been
reported to them, so it appears with some delay.

</details>

<details>
<summary><b>Why are calendar events in another language than the dashboard?</b></summary>

Calendar event titles are written by Home Assistant itself, in its system
language (**Settings → System → General**), while the dashboard follows
each user's language.

</details>

## Removal

1. **Settings → Devices & services → Power Outages Poland**, then for each
   address **⋮ → Delete**. Its entities, its device and what it remembered
   about seen outages are removed.
2. Remove dashboards built from the card or the ready-made dashboard, and
   automations created from the blueprint; they do not go away on their own.
3. **HACS → Power Outages Poland → ⋮ → Remove**, then restart Home
   Assistant.

## Privacy

- The address is sent once, during setup, to the public geocoder of GUGiK.
- The coordinates of the house are sent once, during setup, to GUGiK's land
  register service (ULDK), to find the plot under it. A plot watched without
  an address is looked up there by its precinct and number, and its centre
  in GUGiK's geocoder, to find its locality.
- To suggest the operator, the locality's name and TERYT code are sent to
  PGE Dystrybucja and TAURON Dystrybucja during setup.
- Nothing about the address is sent to Energa Operator: its whole list is
  downloaded and read in Home Assistant.
- Enea Operator's search receives the locality's name, during setup to
  suggest the operator, and the locality's and commune's names until the
  address's district is known; afterwards only the district is asked for.
- Nothing about the address is sent to Stoen Operator: its whole list is
  downloaded and read in Home Assistant. The card's link opens its map at
  the address point, in your browser, only when you click it.
- Requests to PGE Dystrybucja contain only the number of the distribution
  region, never the address.
- Requests to TAURON Dystrybucja contain the TERYT codes of the locality and
  street, and, once, the house number, to find TAURON's id of the house;
  afterwards only the commune is asked for.
- Diagnostics redact the address, its coordinates, its plot and the entry title.

## Contributing

Questions and ideas belong in [Discussions](https://github.com/maciejparol/ha-poland-power-outages/discussions); issues are for bugs
and missed outages. Bug reports with the diagnostics, new phrasings of house
numbers and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md)
explains the setup: one `mise run setup`, a local Home Assistant with
`mise run dev`, and the checks CI runs. Everyone taking part follows the
[code of conduct](CODE_OF_CONDUCT.md).

## Disclaimer

An unofficial project, not affiliated with or endorsed by PGE Dystrybucja
S.A., TAURON Dystrybucja S.A., Energa-Operator S.A., Enea Operator
Sp. z o.o., Stoen Operator Sp. z o.o. or any other distribution system
operator.
The outage lists it reads are undocumented and may change without notice. Do not rely on it where safety depends on knowing about an outage.

## License

[MIT](LICENSE)
