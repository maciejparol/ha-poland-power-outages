# Entities and events

## Entities

Each address is a device with these entities. Their names follow your Home
Assistant language.

| Entity | Type | State |
| --- | --- | --- |
| Power outage | binary sensor | On while any reported outage is in progress. |
| Power failure | binary sensor | On while a failure is in progress. |
| Planned outage | binary sensor | On while a planned outage is in progress. |
| Expected power restoration | timestamp | When power should come back; unknown when it is on or the operator gives no estimate. |
| Next planned outage | timestamp | Start of the next planned outage. |
| Upcoming planned outages | number | Planned outages starting within the look-ahead. |
| Active failures | number | Failures in progress. |
| Outages | calendar | Every outage window as an event. |
| Outage updates | event | News about outages, see [below](#events). |
| Last update | timestamp | When the list was last downloaded. Diagnostic, disabled by default. |

The binary sensors and *Next planned outage* describe their outage in
attributes:

| Attribute | |
| --- | --- |
| `outage_id` | The operator's id of the outage. |
| `kind` | `planned` or `failure`. |
| `proximity` | [How close](#how-close-is-an-outage) the outage is to the address. |
| `start`, `end` | The outage's current or next window; `end` is empty when the operator gives none. |
| `description` | The operator's text about the outage. |

### Entity ids

Entity ids are made from the address's name and the entity's name, in the
language Home Assistant had when the address was added. For an address
named *Home* in English, or *Dom* in Polish:

| Entity | English | Polish |
| --- | --- | --- |
| Power outage | `binary_sensor.home_power_outage` | `binary_sensor.dom_wylaczenie_pradu` |
| Power failure | `binary_sensor.home_power_failure` | `binary_sensor.dom_awaria` |
| Planned outage | `binary_sensor.home_planned_outage` | `binary_sensor.dom_planowane_wylaczenie` |
| Expected power restoration | `sensor.home_expected_power_restoration` | `sensor.dom_przewidywany_powrot_pradu` |
| Next planned outage | `sensor.home_next_planned_outage` | `sensor.dom_nastepne_planowane_wylaczenie` |
| Outages | `calendar.home_outages` | `calendar.dom_wylaczenia` |
| Outage updates | `event.home_outage_updates` | `event.dom_zmiany_w_wylaczeniach` |

Yours are on the device's page: **Settings → Devices & services → Power
Outages Poland → the address**.

## Events

*Outage updates* fires one event per change:

| Event type | When |
| --- | --- |
| `planned_outage_announced` | A planned outage is published. |
| `failure_reported` | A failure is reported. |
| `outage_rescheduled` | An outage's time changes; `previous_start`, `previous_end` and `previous_windows` hold the old one. |
| `outage_revoked` | A planned outage is cancelled. |
| `outage_cleared` | An outage disappears before its expected end, typically a failure fixed early. |
| `planned_outage_reminder` | A planned outage starts within the reminder time set in the options; `start` and `end` are those of the window about to start. |

Each event carries the same attributes as the sensors; `start` and `end`
span the whole outage, except in reminders. Nothing is reported for outages that were
already known when the address was added, and nothing twice after a
restart. An outage announced within the reminder time gets no separate
reminder.

`windows` lists every window of the outage, each with its `start` and
`end`: work over several days has a window a day, which `start` and `end`
alone would show as one outage through the nights.

### One automation for every address

Every event is also fired on the event bus as `poland_power_outages_event`,
with these added to its attributes:

| Attribute | |
| --- | --- |
| `event_type` | One of the event types above. |
| `device_id` | The address's device. |
| `entry_id` | The address's configuration entry. |
| `location` | The address's name, as you named its device. |

An automation that listens to it serves every watched address, including
addresses added later:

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

More in [Ready-made automations](automations.md).

## How close is an outage?

Every outage is classified by how it relates to the address. The card shows
the classification as a label; automations get it as `proximity`.

| `proximity` | On the card | Meaning | Reported |
| --- | --- | --- | --- |
| `address` | This address | The house is listed, or falls into a listed range. When a whole street or locality is watched: any of its houses. | always |
| `street` | Whole street | The whole street is affected. | always |
| `locality` | Whole locality | The whole locality is affected. | always |
| `uncertain` | Possibly this address | Affected houses are described in words, e.g. *"odbiorcy zasilani ze stacji…"*, or numbered without a street. | by default |
| `same_street` | Same street | Other houses on the same street. | with *this street* or wider |
| `same_locality` | Same locality | Other streets of the same locality. | with *this locality* or wider |
| `same_commune` | Same commune | Other localities of the same commune. | with *this commune* |

Where an operator's wording cannot be interpreted reliably, the outage is
reported as *uncertain* rather than ignored: a false alarm is better than a
missed outage. *Report uncertain outages* in the
[options](configuration.md#options) turns them off.
