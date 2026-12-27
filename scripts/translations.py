"""Generate strings.json and translations/*.json from one source.

Custom integrations do not get Home Assistant's build step that resolves
[%key:...%] references, so attributes shared by several entities are spelled
out here once and copied into every entity.
"""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).parents[1] / "custom_components" / "poland_power_outages"

TEXT = {
    "en": {
        "proximity": {
            "address": "This address",
            "street": "Whole street",
            "locality": "Whole locality",
            "uncertain": "Uncertain",
            "same_street": "Same street",
            "same_locality": "Same locality",
            "same_commune": "Same commune",
        },
        "kind": {"planned": "Planned", "failure": "Failure", "unknown": "Unknown"},
        "attributes": {
            "outage_id": "Outage ID",
            "kind": "Kind",
            "proximity": "Proximity",
            "start": "Start",
            "end": "End",
            "description": "Description",
        },
        "ongoing": {"on": "Ongoing", "off": "None"},
        "address_description": (
            "Enter a Polish address, e.g. `Łódź, Piotrkowska 104`, or a village "
            "and house number where there are no streets. It is looked up once "
            "in the public geocoder of GUGiK to find its TERYT codes; afterwards "
            "only the outage list of its operator is queried."
        ),
        "address_data": "Address",
        "address_data_description": (
            "Locality, street and house number. Leave out the house number to "
            "watch a whole street, or the street and number to watch a whole "
            "locality. For a plot without an address, enter its precinct "
            "(obręb) and number, e.g. `Nowa Wieś, dz. 24/35`, or its full "
            "identifier from the land register."
        ),
    },
    "pl": {
        "proximity": {
            "address": "Ten adres",
            "street": "Cała ulica",
            "locality": "Cała miejscowość",
            "uncertain": "Niepewne",
            "same_street": "Ta sama ulica",
            "same_locality": "Ta sama miejscowość",
            "same_commune": "Ta sama gmina",
        },
        "kind": {"planned": "Planowane", "failure": "Awaria", "unknown": "Nieznane"},
        "attributes": {
            "outage_id": "ID wyłączenia",
            "kind": "Rodzaj",
            "proximity": "Odległość",
            "start": "Początek",
            "end": "Koniec",
            "description": "Opis",
        },
        "ongoing": {"on": "Trwa", "off": "Brak"},
        "address_description": (
            "Podaj adres w Polsce, np. `Łódź, Piotrkowska 104`, albo wieś i "
            "numer domu, jeśli nie ma tam ulic. Adres jest jednorazowo "
            "wyszukiwany w publicznym geokoderze GUGiK, żeby ustalić jego kody "
            "TERYT; później integracja odpytuje już tylko listę wyłączeń jego "
            "operatora."
        ),
        "address_data": "Adres",
        "address_data_description": (
            "Miejscowość, ulica i numer domu. Pomiń numer, żeby obserwować całą "
            "ulicę, albo ulicę i numer, żeby obserwować całą miejscowość. Dla "
            "działki bez adresu podaj obręb i numer działki, np. "
            "`Nowa Wieś, dz. 24/35`, albo jej pełny identyfikator z ewidencji "
            "gruntów."
        ),
    },
}

STRINGS = {
    "en": {
        "config": {
            "user_title": "Address to watch",
            "reconfigure_title": "Change the address",
            "place_title": "Choose the address",
            "place_description": (
                "Choose the address you meant. Where there is no exact match, "
                "similar ones are listed. If yours is not among them, go back "
                "and correct the address, or add the commune or county."
            ),
            "place_data": "Address",
            "operator_title": "Operator",
            "operator_description": (
                "Which distribution system operator delivers electricity to "
                "{address}? Its name is on the electricity bill, as the "
                "distribution system operator (OSD); it is not always the "
                "company that sells the electricity. An operator that confirms "
                "it serves the address is selected; check it against the bill. "
                "The operators listed are those supported so far."
            ),
            "operator_data": "Operator",
            "address_not_found": (
                "No such address was found. Check the spelling, or add the "
                "commune. If the house has no number in the address register, "
                "leave out the number to watch the whole street."
            ),
            "geocoder_unavailable": (
                "The address lookup service (GUGiK) is not responding. Try again later."
            ),
            "plot_not_found": (
                "No such plot was found. Check the precinct (obręb) and the plot "
                "number, or enter the plot's full identifier from the land register."
            ),
            "too_many_plots": (
                "Too many plots have this precinct name and number. Enter the "
                "plot's full identifier from the land register, which Geoportal "
                "shows."
            ),
            "unavailable_title": "The operator is not responding",
            "unavailable_description": (
                "The outage list of {operator} is not responding now. You can add "
                "{address} anyway: outages will appear once the list responds. "
                "Whether {operator} serves this address could not be checked, so "
                "compare it with the electricity bill."
            ),
            "unavailable_operator": "Try again or choose another operator",
            "unavailable_finish": "Save anyway",
            "not_served": (
                "This operator says it does not serve this address. Choose the "
                "distribution system operator (OSD) named on the electricity bill."
            ),
            "feed_blocked": (
                "The outage list of this operator refused the request. Try again later."
            ),
            "already_configured": "This address is already being watched.",
            "reconfigure_successful": "The address has been changed.",
            "unknown": "Unexpected error",
        },
        "options": {
            "title": "What to report",
            "scope": "Report outages at",
            "scope_description": (
                "How far from the address an outage still counts. Outages of "
                "the address itself, its whole street or whole locality always "
                "count."
            ),
            "include_uncertain": "Report uncertain outages",
            "include_uncertain_description": (
                "Operators sometimes describe the affected houses in words "
                "that cannot be interpreted reliably. Reporting them avoids missing "
                "an outage at the cost of an occasional false alarm."
            ),
            "outage_kinds": "Kinds of outages",
            "outage_kinds_description": ("Planned maintenance and unplanned failures."),
            "lookahead_days": "Look-ahead",
            "lookahead_days_description": (
                "How many days ahead the upcoming planned outages sensor counts."
            ),
            "show_revoked": "Show cancelled outages in the calendar",
            "show_revoked_description": (
                "Keep cancelled planned outages in the calendar, marked as such."
            ),
            "reminder_hours": "Reminder before a planned outage",
            "reminder_hours_description": (
                "Hours before a planned outage starts to send the planned outage "
                "reminder event, which the notifications blueprint turns into a "
                "notification. 0 sends none."
            ),
            "no_outage_kinds": "Choose at least one kind of outage.",
        },
        "scope": {
            "address": "This address",
            "street": "This street",
            "locality": "This locality",
            "commune": "This commune",
        },
        "outage_kinds": {"planned": "Planned outages", "failure": "Failures"},
        "entity": {
            "power_outage": "Power outage",
            "failure": "Power failure",
            "planned_outage": "Planned outage",
            "next_planned_outage": "Next planned outage",
            "power_restoration": "Expected power restoration",
            "upcoming_planned_outages": "Upcoming planned outages",
            "active_failures": "Active failures",
            "last_update": "Last update",
            "outages": "Outages",
            "outage_updates": "Outage updates",
        },
        "calendar_labels": {
            "planned": "Planned power outage",
            "failure": "Power failure",
            "unknown": "Power outage",
            "revoked": "Cancelled: planned power outage",
        },
        "event_types": {
            "planned_outage_announced": "Planned outage announced",
            "failure_reported": "Failure reported",
            "outage_rescheduled": "Outage rescheduled",
            "outage_revoked": "Outage cancelled",
            "outage_cleared": "Outage cleared",
            "planned_outage_reminder": "Planned outage reminder",
        },
        "exceptions": {
            "feed_blocked": "The {operator} outage list refused the request.",
            "feed_unavailable": (
                "Could not download the {operator} outage list: {error}"
            ),
        },
        "issues": {
            "feed_blocked_title": "{operator} blocks the outage list",
            "feed_blocked_description": (
                "The {operator} server refused to serve the outage list, most "
                "likely because of its bot protection. Outages are not updated "
                "until it serves the list again; this message then disappears "
                "by itself. If it persists, check for an update of the "
                "integration."
            ),
            "region_unknown_title": "No {operator} outages near {location}",
            "region_unknown_description": (
                "{operator} has not published any outage near {location} yet, "
                "so it is not known yet whether and where it serves the address. "
                "The integration keeps checking and picks it up as soon as an "
                "outage is published nearby; this message then disappears by "
                "itself.\n\n"
                "If {operator} does not serve the address, nothing will ever be "
                "reported for it: reconfigure it (⋮ → Reconfigure) and choose "
                "the operator named on the electricity bill."
            ),
            "not_served_title": "{operator} does not serve {location}",
            "not_served_description": (
                "{operator} says it does not deliver electricity to {location}, "
                "so no outages are reported for it. Reconfigure the address "
                "(⋮ → Reconfigure) and choose the operator named on the "
                "electricity bill as the distribution system operator (OSD)."
            ),
        },
    },
    "pl": {
        "config": {
            "user_title": "Adres do obserwowania",
            "reconfigure_title": "Zmień adres",
            "place_title": "Wybierz adres",
            "place_description": (
                "Wybierz adres, o który chodzi. Gdy nie ma dokładnie takiego, "
                "lista pokazuje podobne. Jeśli twojego na niej nie ma, wróć i "
                "popraw adres albo dopisz gminę lub powiat."
            ),
            "place_data": "Adres",
            "operator_title": "Operator",
            "operator_description": (
                "Który operator systemu dystrybucyjnego (OSD) dostarcza prąd pod "
                "adres {address}? Jego nazwa jest na rachunku za prąd; nie "
                "zawsze to ta sama firma, która sprzedaje prąd. Jeśli operator "
                "potwierdził, że obsługuje ten adres, jest już zaznaczony, ale "
                "warto porównać to z rachunkiem. Integracja obsługuje na razie "
                "tylko operatorów z tej listy."
            ),
            "operator_data": "Operator",
            "address_not_found": (
                "Nie znaleziono takiego adresu. Sprawdź pisownię albo dopisz "
                "gminę. Jeśli dom nie ma numeru w rejestrze adresów, pomiń numer, "
                "żeby obserwować całą ulicę."
            ),
            "geocoder_unavailable": (
                "Usługa wyszukiwania adresów (GUGiK) nie odpowiada. "
                "Spróbuj ponownie później."
            ),
            "plot_not_found": (
                "Nie znaleziono takiej działki. Sprawdź obręb i numer działki albo "
                "podaj jej pełny identyfikator z ewidencji gruntów."
            ),
            "too_many_plots": (
                "Działek o tej nazwie obrębu i numerze jest zbyt wiele. Podaj pełny "
                "identyfikator działki z ewidencji gruntów; pokazuje go Geoportal."
            ),
            "unavailable_title": "Operator nie odpowiada",
            "unavailable_description": (
                "Lista wyłączeń operatora {operator} teraz nie odpowiada. Możesz "
                "mimo to dodać {address}: wyłączenia pojawią się, gdy lista znów "
                "zacznie odpowiadać. Nie udało się sprawdzić, czy {operator} "
                "obsługuje ten adres, więc porównaj to z rachunkiem za prąd."
            ),
            "unavailable_operator": "Spróbuj ponownie lub wybierz innego operatora",
            "unavailable_finish": "Zapisz mimo to",
            "not_served": (
                "Ten operator podaje, że nie obsługuje tego adresu. Wybierz operatora "
                "systemu dystrybucyjnego (OSD) z rachunku za prąd."
            ),
            "feed_blocked": (
                "Lista wyłączeń tego operatora odrzuciła zapytanie. "
                "Spróbuj ponownie później."
            ),
            "already_configured": "Ten adres jest już obserwowany.",
            "reconfigure_successful": "Adres został zmieniony.",
            "unknown": "Nieoczekiwany błąd",
        },
        "options": {
            "title": "Co zgłaszać",
            "scope": "Zgłaszaj wyłączenia dla",
            "scope_description": (
                "Jak daleko od adresu wyłączenie jeszcze się liczy. Wyłączenia "
                "samego adresu, całej jego ulicy i całej miejscowości liczą się "
                "zawsze."
            ),
            "include_uncertain": "Zgłaszaj niepewne wyłączenia",
            "include_uncertain_description": (
                "Operatorzy czasem opisują dotknięte budynki słowami, których "
                "nie da się jednoznacznie zinterpretować. Zgłaszanie ich chroni przed "
                "przeoczeniem wyłączenia kosztem sporadycznego fałszywego alarmu."
            ),
            "outage_kinds": "Rodzaje wyłączeń",
            "outage_kinds_description": "Planowane prace i nieplanowane awarie.",
            "lookahead_days": "Horyzont",
            "lookahead_days_description": (
                "Na ile dni do przodu czujnik nadchodzących planowanych wyłączeń "
                "je liczy."
            ),
            "show_revoked": "Pokazuj odwołane wyłączenia w kalendarzu",
            "show_revoked_description": (
                "Zostawia odwołane planowane wyłączenia w kalendarzu, z oznaczeniem."
            ),
            "reminder_hours": "Przypomnienie przed planowanym wyłączeniem",
            "reminder_hours_description": (
                "Na ile godzin przed początkiem planowanego wyłączenia wysłać "
                "zdarzenie przypomnienia, które blueprint powiadomień zamienia w "
                "powiadomienie. 0 wyłącza przypomnienia."
            ),
            "no_outage_kinds": "Wybierz co najmniej jeden rodzaj wyłączeń.",
        },
        "scope": {
            "address": "Ten adres",
            "street": "Ta ulica",
            "locality": "Ta miejscowość",
            "commune": "Ta gmina",
        },
        "outage_kinds": {"planned": "Planowane wyłączenia", "failure": "Awarie"},
        "entity": {
            "power_outage": "Wyłączenie prądu",
            "failure": "Awaria",
            "planned_outage": "Planowane wyłączenie",
            "next_planned_outage": "Następne planowane wyłączenie",
            "power_restoration": "Przewidywany powrót prądu",
            "upcoming_planned_outages": "Nadchodzące planowane wyłączenia",
            "active_failures": "Trwające awarie",
            "last_update": "Ostatnia aktualizacja",
            "outages": "Wyłączenia",
            "outage_updates": "Zmiany w wyłączeniach",
        },
        "calendar_labels": {
            "planned": "Planowane wyłączenie prądu",
            "failure": "Awaria zasilania",
            "unknown": "Wyłączenie prądu",
            "revoked": "Odwołane: planowane wyłączenie prądu",
        },
        "event_types": {
            "planned_outage_announced": "Ogłoszono planowane wyłączenie",
            "failure_reported": "Zgłoszono awarię",
            "outage_rescheduled": "Zmieniono termin wyłączenia",
            "outage_revoked": "Odwołano wyłączenie",
            "outage_cleared": "Wyłączenie zakończone przed czasem",
            "planned_outage_reminder": "Przypomnienie o planowanym wyłączeniu",
        },
        "exceptions": {
            "feed_blocked": "Lista wyłączeń {operator} odrzuciła zapytanie.",
            "feed_unavailable": (
                "Nie udało się pobrać listy wyłączeń {operator}: {error}"
            ),
        },
        "issues": {
            "feed_blocked_title": "{operator} blokuje listę wyłączeń",
            "feed_blocked_description": (
                "Serwer {operator} odmówił udostępnienia listy wyłączeń, "
                "najpewniej przez zabezpieczenie przed botami. Do czasu, aż "
                "znowu ją udostępni, wyłączenia nie są aktualizowane; ten "
                "komunikat zniknie wtedy sam. Jeśli się utrzymuje, sprawdź, czy "
                "jest aktualizacja integracji."
            ),
            "region_unknown_title": (
                "Brak wyłączeń operatora {operator} w pobliżu adresu {location}"
            ),
            "region_unknown_description": (
                "Operator {operator} nie opublikował jeszcze żadnego wyłączenia "
                "w pobliżu adresu {location}, więc nie wiadomo jeszcze, czy i w "
                "którym rejonie obsługuje ten adres. Integracja dalej to "
                "sprawdza i ustali to, gdy tylko w pobliżu pojawi się jakieś "
                "wyłączenie; wtedy ten komunikat zniknie sam.\n\n"
                "Jeśli ten adres obsługuje inny operator, integracja nic dla "
                "niego nie zgłosi. W ustawieniach integracji zmień konfigurację "
                "adresu (menu ⋮) i wybierz operatora z rachunku za prąd."
            ),
            "not_served_title": "{operator} nie obsługuje adresu {location}",
            "not_served_description": (
                "Według operatora {operator} adres {location} nie leży na jego "
                "obszarze, więc integracja nie zgłosi dla niego żadnych "
                "wyłączeń. W ustawieniach integracji zmień konfigurację adresu "
                "(menu ⋮) i wybierz operatora systemu dystrybucyjnego (OSD) z "
                "rachunku za prąd."
            ),
        },
    },
}


def build(language: str) -> dict:
    """Assemble the translation file of one language."""
    t, s = TEXT[language], STRINGS[language]
    proximity = {"name": t["attributes"]["proximity"], "state": t["proximity"]}
    kind = {"name": t["attributes"]["kind"], "state": t["kind"]}
    outage_attributes = {
        "outage_id": {"name": t["attributes"]["outage_id"]},
        "kind": kind,
        "proximity": proximity,
        "start": {"name": t["attributes"]["start"]},
        "end": {"name": t["attributes"]["end"]},
        "description": {"name": t["attributes"]["description"]},
    }
    address_step = {
        "description": t["address_description"],
        "data": {"address": t["address_data"]},
        "data_description": {"address": t["address_data_description"]},
    }
    c, o, e = s["config"], s["options"], s["entity"]

    def binary(key: str) -> dict:
        return {
            "name": e[key],
            "state": t["ongoing"],
            "state_attributes": outage_attributes,
        }

    return {
        "config": {
            "step": {
                "user": {"title": c["user_title"], **address_step},
                "reconfigure": {"title": c["reconfigure_title"], **address_step},
                "place": {
                    "title": c["place_title"],
                    "description": c["place_description"],
                    "data": {"place": c["place_data"]},
                },
                "operator": {
                    "title": c["operator_title"],
                    "description": c["operator_description"],
                    "data": {"operator": c["operator_data"]},
                },
                "unavailable": {
                    "title": c["unavailable_title"],
                    "description": c["unavailable_description"],
                    "menu_options": {
                        "operator": c["unavailable_operator"],
                        "finish": c["unavailable_finish"],
                    },
                },
            },
            "error": {
                "address_not_found": c["address_not_found"],
                "plot_not_found": c["plot_not_found"],
                "too_many_plots": c["too_many_plots"],
                "geocoder_unavailable": c["geocoder_unavailable"],
                "not_served": c["not_served"],
                "feed_blocked": c["feed_blocked"],
            },
            "abort": {
                "already_configured": c["already_configured"],
                "reconfigure_successful": c["reconfigure_successful"],
                "unknown": c["unknown"],
            },
        },
        "options": {
            "step": {
                "init": {
                    "title": o["title"],
                    "data": {
                        key: o[key]
                        for key in (
                            "scope",
                            "include_uncertain",
                            "outage_kinds",
                            "lookahead_days",
                            "show_revoked",
                            "reminder_hours",
                        )
                    },
                    "data_description": {
                        key: o[f"{key}_description"]
                        for key in (
                            "scope",
                            "include_uncertain",
                            "outage_kinds",
                            "lookahead_days",
                            "show_revoked",
                            "reminder_hours",
                        )
                    },
                }
            },
            "error": {"no_outage_kinds": o["no_outage_kinds"]},
        },
        "selector": {
            "scope": {"options": s["scope"]},
            "outage_kinds": {"options": s["outage_kinds"]},
        },
        "entity": {
            "binary_sensor": {
                "power_outage": binary("power_outage"),
                "failure": binary("failure"),
                "planned_outage": binary("planned_outage"),
            },
            "calendar": {
                "outages": {
                    "name": e["outages"],
                    "state_attributes": {
                        "kind": {"state": s["calendar_labels"]},
                    },
                }
            },
            "event": {
                "outage_updates": {
                    "name": e["outage_updates"],
                    "state_attributes": {
                        "event_type": {"state": s["event_types"]},
                        **outage_attributes,
                    },
                }
            },
            "sensor": {
                "next_planned_outage": {
                    "name": e["next_planned_outage"],
                    "state_attributes": outage_attributes,
                },
                "power_restoration": {"name": e["power_restoration"]},
                "upcoming_planned_outages": {"name": e["upcoming_planned_outages"]},
                "active_failures": {"name": e["active_failures"]},
                "last_update": {"name": e["last_update"]},
            },
        },
        "exceptions": {
            key: {"message": message} for key, message in s["exceptions"].items()
        },
        "issues": {
            key: {
                "title": s["issues"][f"{key}_title"],
                "description": s["issues"][f"{key}_description"],
            }
            for key in ("feed_blocked", "region_unknown", "not_served")
        },
    }


def render(language: str) -> str:
    """Return the JSON text of one language."""
    return json.dumps(build(language), ensure_ascii=False, indent=2) + "\n"


def targets() -> dict[Path, str]:
    """Map each generated file to its expected content."""
    files = {ROOT / "strings.json": render("en")}
    files.update(
        {ROOT / "translations" / f"{lang}.json": render(lang) for lang in TEXT}
    )
    return files


def main() -> int:
    """Write the files, or with --check report the ones that are stale."""
    stale = [
        path
        for path, text in targets().items()
        if not path.exists() or path.read_text(encoding="utf-8") != text
    ]
    if "--check" in sys.argv:
        for path in stale:
            print(f"{path} is out of date; run scripts/translations.py")
        return 1 if stale else 0
    for path, text in targets().items():
        path.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
