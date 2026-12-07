# Encje i zdarzenia

## Encje

Każdy adres to urządzenie z tymi encjami. Ich nazwy są w języku Twojego Home
Assistanta.

| Encja | Rodzaj | Stan |
| --- | --- | --- |
| Wyłączenie prądu | czujnik binarny | Włączony, gdy trwa którekolwiek zgłoszone wyłączenie. |
| Awaria | czujnik binarny | Włączony, gdy trwa awaria. |
| Planowane wyłączenie | czujnik binarny | Włączony, gdy trwa planowane wyłączenie. |
| Przewidywany powrót prądu | znacznik czasu | Kiedy prąd powinien wrócić; nieznany, gdy prąd jest albo operator nie podał prognozy. |
| Następne planowane wyłączenie | znacznik czasu | Początek najbliższego planowanego wyłączenia. |
| Nadchodzące planowane wyłączenia | liczba | Planowane wyłączenia zaczynające się w ramach horyzontu. |
| Trwające awarie | liczba | Trwające awarie. |
| Wyłączenia | kalendarz | Każdy przedział wyłączenia jako wydarzenie. |
| Zmiany w wyłączeniach | zdarzenie | Nowości o wyłączeniach, zobacz [niżej](#zdarzenia). |
| Ostatnia aktualizacja | znacznik czasu | Kiedy lista była ostatnio pobrana. Diagnostyczna, domyślnie wyłączona. |

Czujniki binarne i *Następne planowane wyłączenie* opisują swoje wyłączenie
w atrybutach:

| Atrybut | |
| --- | --- |
| `outage_id` | Identyfikator wyłączenia u operatora. |
| `kind` | `planned` (planowane) albo `failure` (awaria). |
| `proximity` | [Jak blisko](#jak-blisko-jest-wyłączenie) adresu jest wyłączenie. |
| `start`, `end` | Bieżący albo najbliższy przedział wyłączenia; `end` jest pusty, gdy operator go nie podał. |
| `description` | Tekst operatora o wyłączeniu. |

### Identyfikatory encji

Identyfikatory encji powstają z nazwy adresu i nazwy encji, w języku, który
Home Assistant miał w chwili dodania adresu. Dla adresu nazwanego *Dom*
po polsku albo *Home* po angielsku:

| Encja | Po polsku | Po angielsku |
| --- | --- | --- |
| Wyłączenie prądu | `binary_sensor.dom_wylaczenie_pradu` | `binary_sensor.home_power_outage` |
| Awaria | `binary_sensor.dom_awaria` | `binary_sensor.home_power_failure` |
| Planowane wyłączenie | `binary_sensor.dom_planowane_wylaczenie` | `binary_sensor.home_planned_outage` |
| Przewidywany powrót prądu | `sensor.dom_przewidywany_powrot_pradu` | `sensor.home_expected_power_restoration` |
| Następne planowane wyłączenie | `sensor.dom_nastepne_planowane_wylaczenie` | `sensor.home_next_planned_outage` |
| Wyłączenia | `calendar.dom_wylaczenia` | `calendar.home_outages` |
| Zmiany w wyłączeniach | `event.dom_zmiany_w_wylaczeniach` | `event.home_outage_updates` |

Swoje znajdziesz na stronie urządzenia: **Ustawienia → Urządzenia oraz
usługi → Power Outages Poland → adres**.

## Zdarzenia

*Zmiany w wyłączeniach* wysyła jedno zdarzenie na każdą zmianę:

| Rodzaj zdarzenia | W interfejsie | Kiedy |
| --- | --- | --- |
| `planned_outage_announced` | Ogłoszono planowane wyłączenie | Opublikowano planowane wyłączenie. |
| `failure_reported` | Zgłoszono awarię | Zgłoszono awarię. |
| `outage_rescheduled` | Zmieniono termin wyłączenia | Zmienił się czas wyłączenia; `previous_start`, `previous_end` i `previous_windows` zawierają poprzedni. |
| `outage_revoked` | Odwołano wyłączenie | Odwołano planowane wyłączenie. |
| `outage_cleared` | Wyłączenie zakończone przed czasem | Wyłączenie zniknęło przed przewidywanym końcem, zwykle awarię usunięto wcześniej. |
| `planned_outage_reminder` | Przypomnienie o planowanym wyłączeniu | Planowane wyłączenie zaczyna się w ciągu czasu przypomnienia ustawionego w opcjach; `start` i `end` to przedział, który się zaczyna. |

Każde zdarzenie ma te same atrybuty co sensory; `start` i `end` obejmują
całe wyłączenie, z wyjątkiem przypomnień. Nic nie jest zgłaszane dla
wyłączeń znanych już w chwili dodania adresu i nic nie jest zgłaszane dwa
razy po restarcie. Wyłączenie ogłoszone w ciągu czasu przypomnienia nie
dostaje osobnego przypomnienia.

`windows` wymienia wszystkie przedziały wyłączenia, każdy ze swoim `start`
i `end`: prace przez kilka dni mają przedział na każdy dzień, a same
`start` i `end` pokazałyby je jako jedno wyłączenie trwające całe noce.

### Jedna automatyzacja dla wszystkich adresów

Każde zdarzenie trafia też na magistralę zdarzeń jako
`poland_power_outages_event`, z dodatkowymi atrybutami:

| Atrybut | |
| --- | --- |
| `event_type` | Jeden z rodzajów zdarzeń powyżej. |
| `device_id` | Urządzenie adresu. |
| `entry_id` | Wpis konfiguracji adresu. |
| `location` | Nazwa adresu, taka jak nazwa jego urządzenia. |

Automatyzacja, która go nasłuchuje, obsługuje każdy obserwowany adres,
także dodany później:

```yaml
triggers:
  - trigger: event
    event_type: poland_power_outages_event
    event_data:
      event_type: failure_reported
actions:
  - action: notify.mobile_app_telefon
    data:
      title: "Awaria prądu – {{ trigger.event.data.location }}"
      message: "{{ trigger.event.data.description }}"
```

Więcej w [gotowych automatyzacjach](automations.md).

## Jak blisko jest wyłączenie?

Każde wyłączenie jest klasyfikowane według tego, jak ma się do adresu.
Karta pokazuje tę klasyfikację jako etykietę, a automatyzacje dostają ją
jako `proximity`.

| `proximity` | Na karcie | Znaczenie | Zgłaszane |
| --- | --- | --- | --- |
| `address` | Ten adres | Dom jest wymieniony albo mieści się w wymienionym zakresie. Gdy obserwujesz całą ulicę lub miejscowość: którykolwiek jej dom. | zawsze |
| `street` | Cała ulica | Wyłączenie obejmuje całą ulicę. | zawsze |
| `locality` | Cała miejscowość | Wyłączenie obejmuje całą miejscowość. | zawsze |
| `uncertain` | Możliwe, że ten adres | Domy opisano słowami, np. *„odbiorcy zasilani ze stacji…”*, albo podano numery bez ulicy. | domyślnie |
| `same_street` | Ta sama ulica | Inne domy na tej samej ulicy. | od *ta ulica* wzwyż |
| `same_locality` | Ta sama miejscowość | Inne ulice w tej samej miejscowości. | od *ta miejscowość* wzwyż |
| `same_commune` | Ta sama gmina | Inne miejscowości w tej samej gminie. | przy *ta gmina* |

Gdy tekstu operatora nie da się pewnie odczytać, wyłączenie jest zgłaszane
jako *niepewne*, a nie pomijane: fałszywy alarm jest lepszy niż przegapione
wyłączenie. Wyłącza je opcja *Zgłaszaj niepewne wyłączenia* w
[opcjach](configuration.md#opcje).
