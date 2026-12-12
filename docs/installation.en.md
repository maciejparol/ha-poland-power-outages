# Installation

The integration needs Home Assistant 2026.11 or newer.

## HACS

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maciejparol&repository=ha-poland-power-outages&category=integration)

1. Open HACS, then **⋮ → Custom repositories**, and add
   `https://github.com/maciejparol/ha-poland-power-outages` as an
   **Integration**.
2. Find **Power Outages Poland** and download it.
3. Restart Home Assistant.

HACS shows new versions as they are released, with their release notes.

## Manually

Download `poland_power_outages.zip` from the
[latest release](https://github.com/maciejparol/ha-poland-power-outages/releases/latest),
unpack it into `custom_components/poland_power_outages` in your configuration
and restart Home Assistant. The *Source code* archives lack the dashboard card.

To update, replace the contents of that folder with those of the new zip.

## Next

[Add an address](configuration.md).

## Removal

1. **Settings → Devices & services → Power Outages Poland**, then for each
   address **⋮ → Delete**. Its entities, its device and what it remembered
   about seen outages are removed.
2. Remove dashboards built from the card or the ready-made dashboard, and
   automations created from the blueprint; they do not go away on their own.
3. **HACS → Power Outages Poland → ⋮ → Remove**, then restart Home Assistant.
