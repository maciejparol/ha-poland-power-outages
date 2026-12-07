# Blueprint z powiadomieniami

[![Otwórz swój Home Assistant i okno importu blueprintu.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmaciejparol%2Fha-poland-power-outages%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fpoland_power_outages%2Foutage_notifications.yaml)

Blueprint wysyła na telefony z aplikacją Home Assistant powiadomienia
o każdym rodzaju nowości i przed planowanymi wyłączeniami, dla każdego
obserwowanego adresu, także dodanego później, albo tylko dla wybranych.

## Konfiguracja

1. Zaimportuj go przyciskiem powyżej albo w **Ustawienia → Automatyzacje
   i sceny → Blueprinty → Importuj blueprint**, podając adres
   `https://github.com/maciejparol/ha-poland-power-outages/blob/main/blueprints/automation/poland_power_outages/outage_notifications.yaml`.
2. **Utwórz automatyzację** z *Power Outages Poland – outage notifications*
   i uzupełnij:

| Pole | |
| --- | --- |
| Addresses | Adresy, o których mają przychodzić powiadomienia; puste oznacza wszystkie, także dodane później. |
| Phones | Telefony i tablety z aplikacją Home Assistant; puste, by powiadamiać tylko w Home Assistancie albo własnymi akcjami. |
| Also in Home Assistant | Pokazuj te same powiadomienia także w powiadomieniach Home Assistanta, w pasku bocznym, aż do odrzucenia; domyślnie wyłączone. |
| Actions of your own | Cokolwiek jeszcze ma się dziać przy każdym powiadomieniu, [niżej](#własne-akcje). |
| Language | Wiadomości po polsku albo po angielsku. |
| Notify about | Rodzaje nowości: ogłoszenia, awarie, zmiany terminu, odwołania, zakończenia, przypomnienia. |

Z jakim wyprzedzeniem przypominać o planowanym wyłączeniu, ustawiasz
w [opcjach](configuration.md#opcje) każdego adresu, domyślnie 12 godzin.

## Co wysyła

> **Awaria zasilania – Dom**<br>
> Przewidywany powrót prądu: 14:00.
>
> **Planowane wyłączenie prądu – Dom**<br>
> 05.12 08:00–12:00, 06.12 08:00–13:00.
>
> **Zmiana terminu wyłączenia – Dom**<br>
> 05.12 08:00–13:00 (było 04.12 08:00).
>
> **Przypomnienie o wyłączeniu prądu – Dom**<br>
> 05.12 08:00–13:00. Zaczyna się za 12 h.

Awarie są wysyłane jako powiadomienia pilne, które przechodzą przez tryby
skupienia w iOS i przychodzą z wysokim priorytetem na Androidzie.
Powiadomienia o tym samym wyłączeniu zastępują się nawzajem, zamiast się
piętrzyć, na telefonie i w Home Assistancie. Wyłączenie na kilka dni
wymienia każdy swój przedział. Telefon, do którego nie da się dotrzeć,
niczego innego nie zatrzymuje.

## Własne akcje

Uruchamiają się przy każdym powiadomieniu, więc można je też odczytać na
głośniku, wysłać na czat albo przekazać własnemu skryptowi. Ich szablony
mogą korzystać z:

| Zmienna | |
| --- | --- |
| `title` | Tytuł, np. *Awaria zasilania*. |
| `message` | Treść, taka jak na telefonach. |
| `location` | Nazwa adresu. |
| `tag` | Ten sam dla wszystkich nowości o jednym wyłączeniu, np. `outage-641927`. |
| `failure`, `reminder` | Czy zgłoszono awarię i czy to przypomnienie. |
| `event` | Dane zdarzenia: `outage_id`, `kind`, `windows` i pozostałe [atrybuty](entities.md#zdarzenia). |

Na przykład, żeby awarie odczytywać w kuchni:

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

## Aktualizacja z wcześniejszej wersji

Wersja 0.2 blueprintu nasłuchuje zdarzenia na magistrali, a nie encji
jednego adresu. Automatyzację utworzoną z wcześniejszej wersji trzeba po
ponownym imporcie utworzyć od nowa: nie ma już jej pól *Outage updates*,
*Next planned outage* i *Reminder*.

Od wersji 1.6 pole *Phone* to *Phones*. Automatyzacja utworzona wcześniej
po ponownym imporcie blueprintu dalej powiadamia swój jeden telefon;
kolejne wybierzesz w *Phones*, edytując ją.

Do wszystkiego, czego blueprint nie robi, są
[gotowe automatyzacje](automations.md).
