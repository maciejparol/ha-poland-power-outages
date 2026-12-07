---
title: Wprowadzenie
---

# Power Outages Poland

**Planowane wyłączenia prądu i awarie ogłaszane przez polskich operatorów
systemów dystrybucyjnych, dla Twojego adresu, w Home Assistancie.**
Obsługiwanych jest wszystkich pięciu dużych operatorów: PGE Dystrybucja,
TAURON Dystrybucja, Energa Operator, Enea Operator i Stoen Operator.

![Gotowy dashboard: trwająca awaria z przewidywanym powrotem prądu, najbliższe planowane wyłączenia i wspólny kalendarz](images/dashboard-light.png#only-light)
![Gotowy dashboard: trwająca awaria z przewidywanym powrotem prądu, najbliższe planowane wyłączenia i wspólny kalendarz](images/dashboard-dark.png#only-dark)

## Od czego zacząć

1. [Zainstaluj integrację](installation.md) z HACS.
2. [Dodaj adres](configuration.md) i wybierz operatora z rachunku za prąd.
3. Dodaj [gotowy dashboard](dashboard.md), zaimportuj
   [blueprint z powiadomieniami](notifications.md) albo wybierz którąś
   z [gotowych automatyzacji](automations.md).

## Co potrafi

- **Twój adres, a nie obszar na mapie.** Wyłączenia są dopasowywane do
  obserwowanego domu, ulicy albo miejscowości na podstawie tego, co publikuje
  każdy operator: oficjalnych kodów TERYT, wymienionych numerów domów
  z zakresami i stronami parzystymi lub nieparzystymi, treści komunikatu albo
  działki pod domem.
- **Planowane wyłączenia i awarie** z dokładnymi przedziałami czasu. Stany
  zmieniają się co do minuty, gdy wyłączenie się zaczyna lub kończy, a nie
  przy następnym odświeżeniu.
- **Kiedy wróci prąd.** Sensor z przewidywaną godziną powrotu prądu,
  aktualizowany za każdym razem, gdy operator ją przesunie.
- **Dashboard jednym kliknięciem** i karta na dowolny dashboard, w jasnym
  i ciemnym motywie.
- **Kalendarz** z każdym przedziałem wyłączenia, gotowy do wyzwalaczy
  kalendarzowych.
- **Nowości jako zdarzenia**: ogłoszone, przesunięte, odwołane i zakończone
  wyłączenia, nigdy zgłoszone dwa razy, także po restarcie.
- **Powiadomienia na telefon** przez blueprint, na każdy telefon
  w domu, z awariami jako powiadomieniami pilnymi; na życzenie także
  w powiadomieniach Home Assistanta albo we własnych akcjach.
- **Wiele adresów**: dom, działka letniskowa, rodzice, działka bez adresu.
- **Oszczędnie dla serwerów operatorów**: pobierana jest tylko lista Twojego
  obszaru, raz na 5 minut, wspólnie dla wszystkich adresów w nim.
- **Po polsku i po angielsku.**

## Do czego się przydaje

- **Zaplanuj dzień wokół wyłączenia** z powodu prac: powiadomienie
  o ogłoszeniu, przypomnienie wieczorem dzień wcześniej i kalendarz na
  tydzień.
- **Bezpiecznie wyłącz sprzęt**, zanim zniknie prąd: serwer, NAS, pompę
  ciepła.
- **Wiedz, kiedy ma wrócić prąd** w czasie awarii, i dostań wiadomość, gdy
  usunięto ją wcześniej.
- **Pilnuj innego miejsca**: działki letniskowej, domu rodziców, małej firmy,
  gospodarstwa.
- **Obserwuj całą ulicę albo miejscowość**, np. jako zarządca budynku albo
  sołtys.

## Pomoc

Pytania i pomysły najlepiej zadawać w
[Discussions](https://github.com/maciejparol/ha-poland-power-outages/discussions),
a błędy i przegapione wyłączenia zgłaszać w
[issues](https://github.com/maciejparol/ha-poland-power-outages/issues/new/choose).
Zacznij od [najczęstszych pytań](faq.md).

!!! warning "Projekt nieoficjalny"

    Projekt nie jest związany z PGE Dystrybucja S.A., TAURON Dystrybucja
    S.A., Energa-Operator S.A., Enea Operator Sp. z o.o., Stoen Operator
    Sp. z o.o. ani żadnym innym operatorem systemu dystrybucyjnego, ani przez
    nie popierany. Listy wyłączeń, które czyta, nie są udokumentowane i mogą
    się zmienić bez uprzedzenia. Nie polegaj na nim tam, gdzie od wiedzy
    o wyłączeniu zależy bezpieczeństwo.
