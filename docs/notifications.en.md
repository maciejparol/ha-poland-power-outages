# Notifications blueprint

[![Open your Home Assistant instance and show the blueprint import dialog.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmaciejparol%2Fha-poland-power-outages%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fpoland_power_outages%2Foutage_notifications.yaml)

The blueprint notifies phones with the Home Assistant app about every kind
of news and before planned outages, for every watched address, including
addresses added later, or only for the ones chosen.

## Setting it up

1. Import it with the button above, or in **Settings → Automations & scenes →
   Blueprints → Import blueprint** with the address
   `https://github.com/maciejparol/ha-poland-power-outages/blob/main/blueprints/automation/poland_power_outages/outage_notifications.yaml`.
2. **Create automation** from *Power Outages Poland – outage notifications*
   and fill in:

| Input | |
| --- | --- |
| Addresses | The addresses to notify about; empty for all of them, including addresses added later. |
| Phones | Phones and tablets with the Home Assistant app; empty to notify only in Home Assistant or through actions of your own. |
| Also in Home Assistant | Also show the same notifications among Home Assistant's own notifications, in the sidebar, until dismissed; off by default. |
| Actions of your own | Anything else to run with every notification, [see below](#actions-of-your-own). |
| Language | Polish or English messages. |
| Notify about | The kinds of news: announced, failures, rescheduled, cancelled, cleared, reminders. |

How long before a planned outage to remind is an
[option](configuration.md#options) of each address, 12 hours by default.

## What it sends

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
the same outage replace each other instead of piling up, on the phone and in
Home Assistant. An outage over several days lists each of its windows. A
phone that cannot be reached keeps nothing else from going out.

## Actions of your own

They run with every notification, so it can also be read out on a speaker,
sent to a chat or handed to a script of yours. Their templates can use:

| Variable | |
| --- | --- |
| `title` | The title, such as *Power failure*. |
| `message` | The text, as the phones get it. |
| `location` | The address's name. |
| `tag` | The same for all news about one outage, such as `outage-641927`. |
| `failure`, `reminder` | Whether a failure was reported, or this is a reminder. |
| `event` | The event's data, with `outage_id`, `kind`, `windows` and the rest of [its attributes](entities.md#events). |

For example, to read failures out in the kitchen:

```yaml
- if: "{{ failure }}"
  then:
    - action: tts.speak
      target:
        entity_id: tts.home_assistant_cloud
      data:
        media_player_entity_id: media_player.kitchen
        message: "{{ title }}, {{ location }}. {{ message }}"
```

## Upgrading from an earlier version

Version 0.2 of the blueprint listens to the bus event rather than to one
address's entities. An automation made from an earlier version needs to be
created again after re-importing it: its *Outage updates*, *Next planned
outage* and *Reminder* inputs are gone.

From version 1.6 *Phone* is *Phones*. An automation made earlier keeps
notifying its one phone after the blueprint is imported again; choose more
in *Phones* when you edit it.

For anything the blueprint does not do, see the
[ready-made automations](automations.md).
