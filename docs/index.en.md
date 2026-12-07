---
title: Overview
---

# Power Outages Poland

**Planned power outages and power failures announced by Polish distribution
system operators, for your address, in Home Assistant.** All five large
operators are supported: PGE Dystrybucja, TAURON Dystrybucja, Energa
Operator, Enea Operator and Stoen Operator.

![The ready-made dashboard: a power failure in progress with its expected end, the next planned outages and a shared calendar](images/dashboard-light.png#only-light)
![The ready-made dashboard: a power failure in progress with its expected end, the next planned outages and a shared calendar](images/dashboard-dark.png#only-dark)

## Getting started

1. [Install the integration](installation.md) from HACS.
2. [Add an address](configuration.md) and choose the operator named on your
   electricity bill.
3. Add the [ready-made dashboard](dashboard.md), import the
   [notifications blueprint](notifications.md), or pick one of the
   [ready-made automations](automations.md).

## What it does

- **Your address, not a map area.** Outages are matched against the house,
  the street or the locality you watch, using what each operator publishes:
  official TERYT codes, listed house numbers with ranges and even or odd
  sides, the text of the announcement, or the plot of land under the house.
- **Planned outages and failures** with their exact time windows. States
  change at the minute an outage starts or ends, not at the next refresh.
- **When power comes back.** A sensor with the expected restoration time,
  updated whenever the operator moves it.
- **A dashboard in one click** and a card for any dashboard, in light and
  dark themes.
- **A calendar** with every outage window, ready for calendar triggers.
- **News as events**: announced, rescheduled, cancelled and cleared outages,
  never reported twice, even across restarts.
- **Phone notifications** through a blueprint, to every phone in the
  household, with failures sent as time-sensitive alerts; optionally kept
  among Home Assistant's own notifications too, or handed to actions of
  your own.
- **Several addresses**: home, a holiday cottage, your parents, a plot
  without an address.
- **Light on the operators' servers**: only your area's list is
  downloaded, once every 5 minutes, shared by all addresses in it.
- **English and Polish.**

## Use cases

- **Plan around a maintenance outage**: a notification when it is announced,
  a reminder the evening before, and the calendar for the week.
- **Shut equipment down cleanly** before power goes: a server, a NAS, a heat
  pump.
- **Know when power should come back** during a failure, and get told when
  it is cleared early.
- **Keep an eye on another place**: a holiday cottage, your parents' house, a
  small business, a farm.
- **Watch a whole street or locality**, for example as a building or village
  administrator.

## Help

Questions and ideas belong in
[Discussions](https://github.com/maciejparol/ha-poland-power-outages/discussions);
bugs and missed outages in
[issues](https://github.com/maciejparol/ha-poland-power-outages/issues/new/choose).
Start with the [FAQ](faq.md).

!!! warning "Unofficial"

    The project is not affiliated with or endorsed by PGE Dystrybucja S.A.,
    TAURON Dystrybucja S.A., Energa-Operator S.A., Enea Operator Sp. z o.o.,
    Stoen Operator Sp. z o.o. or any other distribution system operator. The
    outage lists it reads are undocumented and may change without notice. Do
    not rely on it where safety depends on knowing about an outage.
