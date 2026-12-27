# Configuration

## Adding an address

[![Open your Home Assistant instance and start setting up Power Outages Poland.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=poland_power_outages)

**Settings → Devices & services → Add integration → Power Outages Poland**,
then enter the address:

| You enter | It watches |
| --- | --- |
| a town, street and house number, e.g. `Łódź, Piotrkowska 104` | one house |
| a village and house number | one house in a village without streets |
| a town and street, e.g. `Łódź, Piotrkowska` | the whole street |
| a locality alone | the whole locality |
| a district of Łódź, e.g. `Łódź-Polesie` | the whole district |
| a precinct (*obręb*) and plot number, e.g. `Nowa Wieś, dz. 24/35`, or the plot's identifier from the land register | one plot without an address, such as an allotment or a building site |

![Setting up an address](images/config-flow.png){ width="620" }

If the name is ambiguous (there are many villages called *Nowa Wieś*), you
pick the right one from a list showing the commune, county and voivodeship.
A flat number, as in `104 m. 5` or `104/5`, is left out. Where the address
register has no exact match, similar addresses are listed to confirm: a
street written shorter than registered, or a house it numbers together with
its neighbour, such as `46/47` for `47`. An address is never taken for a
similar one without asking.

Add the integration again for every other address. To change an address
later: **⋮ → Reconfigure** on its entry.

### A plot without an address

A plot is found in the land register service of
[GUGiK](https://www.geoportal.gov.pl/), the Polish geodesy office, and
watched in its locality: the precinct of the same name in the same commune,
or else the locality of the nearest address. An outage that names the plot is
at the address, and one of the whole locality is too; one of a whole street
is *uncertain*, as the plot's street is not known.

If many plots share the precinct's name and number (there are dozens of
*Nowa Wieś*), enter the plot's identifier, such as `146510_8.0301.56/3`, which
[Geoportal](https://mapy.geoportal.gov.pl/) shows for any plot.

### Łódź

PGE Dystrybucja lists outages in Łódź by its five districts
(*Łódź-Bałuty*, *-Górna*, *-Polesie*, *-Śródmieście*, *-Widzew*), which the
address lookup does not know. An address in Łódź is entered as usual and
matches whichever district its outages are listed under; a district on its
own is watched whole.

## Choosing the operator

Then you choose the [operator](operators.md) that delivers electricity to
the address. Its name is on the electricity bill, as the distribution system
operator (OSD), which is not always the company that sells the electricity.

An operator that confirms it serves the address is already selected:

- **PGE Dystrybucja** and **TAURON Dystrybucja** can tell for most addresses;
- **Energa Operator** and **Enea Operator** only where a current outage
  names the locality;
- **Stoen Operator** for any address in Warsaw, where PGE Dystrybucja serves
  some streets too.

An operator that says it does not serve the address cannot be chosen. If the
operator's outage list is not responding, you can save the address anyway;
outages appear once the list responds again.

![Choosing the operator: the one that confirms it serves the address is selected](images/config-flow-operator.png){ width="620" }

## Options

**Configure** on the address's entry:

| Option | Default | |
| --- | --- | --- |
| Report outages at | This address | How far from the address an outage still counts: *this address*, *this street*, *this locality* or *this commune*. Outages of the whole street or locality always count. |
| Report uncertain outages | on | Report outages whose list of houses cannot be interpreted reliably. |
| Kinds of outages | planned, failures | Turning a kind off also removes its entities. |
| Look-ahead | 14 days | How far ahead *Upcoming planned outages* counts. |
| Show cancelled outages in the calendar | off | Keep cancelled planned outages in the calendar, marked as such. |
| Reminder before a planned outage | 12 h | When to send the `planned_outage_reminder` event; 0 sends none. |

What *this street* or *uncertain* means exactly is explained in
[How close is an outage?](entities.md#how-close-is-an-outage)
