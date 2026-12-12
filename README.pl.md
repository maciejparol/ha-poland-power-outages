<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="custom_components/poland_power_outages/brand/dark_logo@2x.png">
  <img alt="Power Outages Poland" src="custom_components/poland_power_outages/brand/logo@2x.png" height="88">
</picture>

# Power Outages Poland dla Home Assistant

**Planowane wyłączenia prądu i awarie ogłaszane przez polskich operatorów
systemów dystrybucyjnych, dla Twojego adresu.** Obsługiwanych jest wszystkich
[pięciu dużych operatorów](#operatorzy): PGE Dystrybucja, TAURON
Dystrybucja, Energa Operator, Enea Operator i Stoen Operator.

[![CI](https://github.com/maciejparol/ha-poland-power-outages/actions/workflows/ci.yml/badge.svg)](https://github.com/maciejparol/ha-poland-power-outages/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/maciejparol/ha-poland-power-outages/badge)](https://scorecard.dev/viewer/?uri=github.com/maciejparol/ha-poland-power-outages)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17336/badge)](https://www.bestpractices.dev/projects/17336)
[![HACS](https://img.shields.io/badge/HACS-custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-18BCF2.svg)](https://www.home-assistant.io/)
[![Licencja: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard-dark.png">
  <img alt="Gotowy dashboard: trwająca awaria z przewidywanym powrotem prądu, najbliższe planowane wyłączenia i wspólny kalendarz" src="docs/images/dashboard-light.png">
</picture>

</div>

**[Dokumentacja](https://maciejparol.github.io/ha-poland-power-outages/)** ·
[gotowe automatyzacje](https://maciejparol.github.io/ha-poland-power-outages/automations/) ·
[najczęstsze pytania](https://maciejparol.github.io/ha-poland-power-outages/faq/)

> 🇬🇧 **In English:** [README.md](README.md)

## Spis treści

- [Możliwości](#możliwości)
- [Do czego się przydaje](#do-czego-się-przydaje)
- [Operatorzy](#operatorzy)
- [Jak to działa](#jak-to-działa)
- [Instalacja](#instalacja)
- [Konfiguracja](#konfiguracja)
- [Encje](#encje)
- [Zdarzenia i automatyzacje](#zdarzenia-i-automatyzacje)
- [Blueprint z powiadomieniami](#blueprint-z-powiadomieniami)
- [Dashboard](#dashboard)
- [Jak blisko jest wyłączenie?](#jak-blisko-jest-wyłączenie)
- [Ograniczenia](#ograniczenia)
- [Najczęstsze pytania i problemy](#najczęstsze-pytania-i-problemy)
- [Usuwanie](#usuwanie)
- [Prywatność](#prywatność)
- [Współpraca](#współpraca)

## Możliwości

- **Twój adres, a nie obszar na mapie.** Wyłączenia są dopasowywane do
  adresu: w PGE Dystrybucja po oficjalnych kodach TERYT i wymienionych
  numerach domów, łącznie z zakresami, stronami parzystymi i nieparzystymi
  oraz całymi miejscowościami; w TAURON Dystrybucja po samym domu, gdy
  TAURON go wymienia, a poza tym po treści komunikatu; w Energa Operator
  i Enea Operator po treści, którą piszą; w Stoen Operator po wymienionych
  ulicach i domach. Gdy wyłączenie wymienia działki zamiast domów, liczy się
  też działka pod domem.
- **Planowane wyłączenia i awarie** z dokładnymi przedziałami czasu. Stany
  zmieniają się co do minuty, gdy wyłączenie się zaczyna lub kończy, a nie
  przy następnym odświeżeniu.
- **Kiedy wróci prąd.** Sensor z przewidywaną godziną powrotu prądu,
  aktualizowany za każdym razem, gdy operator ją przesunie.
- **Dashboard jednym kliknięciem** i karta na dowolny dashboard, na żywo,
  w jasnym i ciemnym motywie.
- **Kalendarz** z każdym przedziałem wyłączenia, gotowy do wyzwalaczy
  kalendarzowych („15 minut przed wyłączeniem…”).
- **Nowości jako zdarzenia**: ogłoszone, przesunięte, odwołane i zakończone
  wyłączenia, nigdy zgłoszone dwa razy, także po restarcie.
- **Powiadomienia na telefon** przez blueprint, na każdy telefon
  w domu, z awariami jako powiadomieniami pilnymi i przypomnieniem przed
  planowanym wyłączeniem; na życzenie także w powiadomieniach Home
  Assistanta albo we własnych akcjach.
- **Wiele adresów**: dom, działka, rodzice.
- **Do ustawienia**: jak daleko od adresu wyłączenie jeszcze się liczy,
  jakie rodzaje i jak daleko w przód.
- **Oszczędnie dla serwerów operatorów.** Pobierany jest tylko Twój rejon
  dystrybucji (PGE) albo gmina (TAURON), raz na 5 minut, wspólnie dla
  wszystkich adresów w nim. Energa publikuje jedną listę dla całego swojego
  obszaru, pobieraną tylko po zmianie; strony rejonów Enei mają po kilka
  kilobajtów, podobnie jak lista Stoen dla całej Warszawy.
- **Po polsku i po angielsku.**

## Do czego się przydaje

- **Zaplanuj dzień wokół wyłączenia** z powodu prac: powiadomienie
  o ogłoszeniu, przypomnienie wieczorem dzień wcześniej i kalendarz na
  tydzień.
- **Bezpiecznie wyłącz sprzęt**, zanim zniknie prąd: serwer, NAS, pompę
  ciepła, wyzwalaczem kalendarzowym kilka minut przed początkiem.
- **Wiedz, kiedy ma wrócić prąd** w czasie awarii, i dostań wiadomość, gdy
  awarię usunięto wcześniej.
- **Pilnuj innego miejsca**: działki letniskowej, domu rodziców, małej
  firmy, gospodarstwa.
- **Obserwuj całą ulicę albo miejscowość**, np. jako zarządca budynku albo
  sołtys.
- **Tablet na ścianie** z gotowym dashboardem.

## Operatorzy

Prąd w Polsce dostarcza pięciu dużych operatorów systemów dystrybucyjnych,
każdy na swoim obszarze, i każdy publikuje wyłączenia po swojemu.
Integracja czyta je po kolei:

| Operator | Obszar | Stan |
| --- | --- | --- |
| PGE Dystrybucja | wschodnia i centralna Polska, część Warszawy | obsługiwany |
| TAURON Dystrybucja | południowa Polska | obsługiwany |
| Energa Operator | północna i centralna Polska | obsługiwany |
| Enea Operator | zachodnia Polska | obsługiwany |
| Stoen Operator | Warszawa | obsługiwany |

Twój operator jest wymieniony na rachunku za prąd. Małe lokalne spółki
dystrybucyjne, np. na terenach przemysłowych czy kolejowe, nie publikują
list wyłączeń i nie są obsługiwane.

## Jak to działa

### PGE Dystrybucja

PGE Dystrybucja publikuje wyłączenia, planowane i nieplanowane, jako
publiczną listę za [swoimi stronami o wyłączeniach](https://pgedystrybucja.pl/wylaczenia/planowane-wylaczenia).
Każdy wpis podaje miejscowości i ulice z ich kodami
[TERYT](https://eteryt.stat.gov.pl/), a domy jako zwykły tekst: `33, 33b, 34`,
`od nr 1 do 27`, `2-34 parzyste 1-15 nieparzyste`, `K/520`…

1. **Konfiguracja.** Wpisany adres jest zamieniany na kody TERYT przez
   publiczny geokoder [GUGiK](https://www.geoportal.gov.pl/), a działka pod
   domem jest wyszukiwana po jego współrzędnych w usłudze ewidencji gruntów
   GUGiK. Żadna z tych usług nie jest pytana ponownie.
2. **Rejon.** Integracja ustala, który rejon dystrybucji PGE obsługuje adres,
   na podstawie wyłączeń opublikowanych w okolicy, zapamiętuje go i codziennie
   sprawdza.
3. **Aktualizacje.** Co 5 minut pobiera listę tego rejonu (kilkadziesiąt
   kilobajtów) i dopasowuje każdy wpis do adresu: miejscowość i ulicę po
   kodzie, a numer domu lub działkę pod domem po liście PGE.
4. **Zgłaszanie.** Pasujące wyłączenia stają się stanami encji, wpisami
   w kalendarzu i zdarzeniami; ich początek i koniec zmieniają stany
   dokładnie na czas.

Gdy tekstu PGE nie da się pewnie odczytać, wyłączenie jest zgłaszane jako
[*niepewne*](#jak-blisko-jest-wyłączenie), a nie pomijane: fałszywy alarm
jest lepszy niż przegapione wyłączenie.

### TAURON Dystrybucja

Usługa wyłączeń TAURON Dystrybucja zna każdą miejscowość i ulicę po kodach
TERYT, a gdy wie, których domów dotyczy wyłączenie, wymienia je. Same miejsca
są jednak pisane ręcznie, w każdym regionie inaczej:
`Gliwice: Okrzei 6, 6 A`, `Opole ul. Krapkowicka 15-19 i 14-18a`, wsie
z samymi numerami, przysiółki, działki.

1. **Konfiguracja.** Adres jest wyszukiwany w rejestrze TAURON-u po kodach
   TERYT, a raz także po numerze domu, żeby poznać identyfikator domu
   w TAURON-ie. Jeśli TAURON stwierdzi, że nie obsługuje adresu, pojawi się
   o tym komunikat w sekcji Naprawy.
2. **Aktualizacje.** Co 5 minut pobierane są wyłączenia gminy adresu,
   wspólnie dla wszystkich adresów w niej.
3. **Dopasowanie.** Wyłączenie, które wymienia dom, dotyczy adresu. W tekście
   każdego innego wyszukiwana jest miejscowość, potem ulica w części tekstu
   o tej miejscowości, a potem numer domu po nazwie ulicy. Działka pod domem
   liczy się jak dom; inne działki, osiedla, przysiółki i opisy słowne dają
   wynik *niepewny*.

### Energa Operator

Energa publikuje wszystkie wyłączenia ze swojego obszaru na jednej liście,
z kodem TERYT powiatu i nazwą gminy, a miejsca jako tekst generowany z jej
ewidencji: miejscowość, potem *ulica* albo *ulice* i ich domy, albo domy
zaraz po nazwie miejscowości bez ulic:
`Droszew ulica Kościelna 11, 14, Gałązki Wielkie 4, od 7 do 10`. Działki
mają podany obręb: `0008.78/1`.

1. **Konfiguracja.** Do Energi nic nie jest wysyłane: nie ma ona rejestru,
   w którym można by sprawdzić adres.
2. **Aktualizacje.** Co 5 minut odczytywana jest strona wyłączeń Energi, żeby
   sprawdzić, czy lista się zmieniła; samą listę, około pół megabajta,
   integracja pobiera tylko wtedy, wspólnie dla wszystkich adresów.
3. **Dopasowanie.** Wyłączenie w powiecie i gminie adresu jest czytane
   miejsce po miejscu: miejscowość i ulica po nazwie, numer domu albo
   działka, w swoim obrębie, według tego, co wymieniono. Dopóki Energa nie
   opublikuje żadnego wyłączenia w powiecie adresu, komunikat w sekcji
   Naprawy mówi, że nie wiadomo jeszcze, czy Energa obsługuje ten adres.

### Enea Operator

Enea publikuje planowane wyłączenia i awarie każdego ze swoich 31 rejonów
dystrybucji na osobnych stronach, z godzinami zapisanymi dla maszyn
i miejscami pisanymi ręcznie, jak w TAURON-ie:
`Przeźmierowo: ul. Magazynowa od 1 do 25 nieparzyste, ul. Lotnicza 3`.
Awaria ma podany tylko przewidywany koniec.

1. **Rejon.** Rejon adresu jest ustalany raz: wyszukiwarką Enei, jako rejon,
   którego planowane wyłączenia wymieniają miejscowość, a jeśli takich nie
   ma, jej gminę; w ostateczności rejon, którego awarie ją wymieniają. Do
   tego czasu komunikat w sekcji Naprawy mówi, że nie wiadomo jeszcze, czy
   Enea obsługuje adres, a wyszukiwanie jest ponawiane, najpierw co 30 minut,
   potem coraz rzadziej, aż do co 6 godzin.
2. **Aktualizacje.** Co 5 minut pobierane są planowane wyłączenia i awarie
   rejonu, po kilka kilobajtów, wspólnie dla wszystkich adresów w nim.
3. **Dopasowanie.** W tekście każdego wyłączenia wyszukiwane są miejscowość,
   ulica i numer domu, tak jak w TAURON-ie. Awaria zaczyna się, na ile wie
   integracja, w chwili, gdy pierwszy raz ją zobaczyła, i trwa, dopóki Enea
   nie oznaczy jej jako usuniętej.

### Stoen Operator

Stoen obsługuje tylko stolicę. Jego portal awarii korzysta z publicznego
API, tak jak integracja: planowane wyłączenia z ulicami i domami na każdej
z nich (`4 - 10A, 15`) oraz awarie na liniach niskiego i wysokiego napięcia,
wymienione dom po domu i zaznaczone obszarem na mapie.

1. **Konfiguracja.** Do Stoen nic nie jest wysyłane; adres w Warszawie,
   rozpoznany po kodzie TERYT, jest podpowiadany jako adres Stoen.
2. **Aktualizacje.** Co 5 minut pobierane są wszystkie wyłączenia Stoen,
   kilka kilobajtów, wspólnie dla wszystkich adresów.
3. **Dopasowanie.** Ulica i numer domu są porównywane z tym, co wymieniono.
   Awaria, której obszar obejmuje punkt adresowy, ale lista domów go nie
   wymienia, jest *niepewna*.

## Instalacja

### HACS

[![Otwórz swój Home Assistant i to repozytorium w HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maciejparol&repository=ha-poland-power-outages&category=integration)

1. Otwórz HACS, potem **⋮ → Custom repositories** i dodaj
   `https://github.com/maciejparol/ha-poland-power-outages` jako
   **Integration**.
2. Znajdź **Power Outages Poland** i pobierz.
3. Zrestartuj Home Assistant.

### Ręcznie

Pobierz `poland_power_outages.zip` z
[najnowszego wydania](https://github.com/maciejparol/ha-poland-power-outages/releases/latest),
rozpakuj go do `custom_components/poland_power_outages` w swojej konfiguracji
i zrestartuj Home Assistant. W archiwach *Source code* brakuje karty na
dashboard.

## Konfiguracja

[![Otwórz swój Home Assistant i zacznij konfigurować Power Outages Poland.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=poland_power_outages)

**Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Power Outages
Poland**, a potem wpisz adres:

| Wpisujesz | Obserwujesz |
| --- | --- |
| miasto, ulicę i numer domu, np. `Łódź, Piotrkowska 104` | jeden dom |
| wieś i numer domu | jeden dom we wsi bez ulic |
| miasto i ulicę, np. `Łódź, Piotrkowska` | całą ulicę |
| samą miejscowość | całą miejscowość |
| dzielnicę Łodzi, np. `Łódź-Polesie` | całą dzielnicę |
| obręb i numer działki, np. `Nowa Wieś, dz. 24/35`, albo identyfikator działki z ewidencji gruntów | jedną działkę bez adresu, np. ogródek działkowy albo budowę |

Jeśli nazwa jest niejednoznaczna (wsi o nazwie *Nowa Wieś* jest wiele),
wybierasz właściwą z listy z gminą, powiatem i województwem. Numer
mieszkania, np. w `104 m. 5` albo `104/5`, jest pomijany. Gdy w rejestrze
adresów nie ma dokładnie takiego adresu, do potwierdzenia pokazywane są
podobne: ulica zapisana krócej niż w rejestrze albo dom, który rejestr
numeruje razem z sąsiednim, np. `46/47` zamiast `47`. Adres nigdy nie jest
zamieniany na podobny bez pytania.

Działka bez adresu jest wyszukiwana w usłudze ewidencji gruntów GUGiK
i obserwowana w swojej miejscowości: tej, od której pochodzi nazwa obrębu
w tej samej gminie, albo w miejscowości najbliższego adresu. Wyłączenie,
które wymienia działkę, dotyczy adresu, podobnie jak wyłączenie całej
miejscowości; wyłączenie całej ulicy jest *niepewne*, bo ulica działki nie
jest znana. Jeśli wiele działek ma tę samą nazwę obrębu i numer (wsi
*Nowa Wieś* są dziesiątki), wpisz identyfikator działki, który
[Geoportal](https://www.geoportal.gov.pl/) pokazuje dla każdej działki.

Potem wybierasz [operatora](#operatorzy), który dostarcza prąd pod ten
adres. Jego nazwa jest na rachunku za prąd, jako operator systemu
dystrybucyjnego (OSD); to nie zawsze ta sama firma, która sprzedaje prąd.
Operator, który potwierdzi, że obsługuje adres, jest od razu zaznaczony:
PGE Dystrybucja i TAURON Dystrybucja potrafią to stwierdzić dla większości
adresów, Energa Operator i Enea Operator tylko wtedy, gdy bieżące
wyłączenie wymienia miejscowość, a Stoen Operator dla każdego adresu
w Warszawie, gdzie część ulic obsługuje też PGE Dystrybucja.

<img alt="Wybór operatora: zaznaczony jest ten, który potwierdził, że obsługuje adres" src="docs/images/config-flow-operator.png" width="620">

PGE Dystrybucja podaje wyłączenia w Łodzi według pięciu dzielnic
(*Łódź-Bałuty*, *-Górna*, *-Polesie*, *-Śródmieście*, *-Widzew*), których
wyszukiwarka adresów nie zna. Adres w Łodzi wpisuje się normalnie i pasuje
do wyłączeń z każdej z tych dzielnic; sama dzielnica jest obserwowana
w całości. Każdy kolejny adres dodajesz, dodając integrację jeszcze raz.

<img alt="Dodawanie adresu" src="docs/images/config-flow.png" width="620">

Żeby później zmienić adres, wybierz w menu **⋮** wpisu ponowną
konfigurację.

### Opcje

**Konfiguruj** przy wpisie:

| Opcja | Domyślnie | |
| --- | --- | --- |
| Zgłaszaj wyłączenia dla | Ten adres | Jak daleko od adresu wyłączenie jeszcze się liczy: *ten adres*, *ta ulica*, *ta miejscowość* albo *ta gmina*. Wyłączenia całej ulicy lub miejscowości liczą się zawsze. |
| Zgłaszaj niepewne wyłączenia | włączone | Zgłaszaj wyłączenia, których listy domów nie da się pewnie odczytać. |
| Rodzaje wyłączeń | planowane wyłączenia, awarie | Wyłączenie rodzaju usuwa też jego encje. |
| Horyzont | 14 dni | Jak daleko w przód liczą się *Nadchodzące planowane wyłączenia*. |
| Pokazuj odwołane wyłączenia w kalendarzu | wyłączone | Zostawiaj odwołane planowane wyłączenia w kalendarzu, oznaczone jako odwołane. |
| Przypomnienie przed planowanym wyłączeniem | 12 h | Kiedy wysłać zdarzenie `planned_outage_reminder`; 0 wyłącza przypomnienie. |

## Encje

Każdy adres to urządzenie z tymi encjami. Ich nazwy są w języku Twojego
Home Assistanta.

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
| Zmiany w wyłączeniach | zdarzenie | Nowości o wyłączeniach, zobacz [niżej](#zdarzenia-i-automatyzacje). |
| Ostatnia aktualizacja | znacznik czasu | Kiedy lista była ostatnio pobrana. Diagnostyczna, domyślnie wyłączona. |

Czujniki binarne i *Następne planowane wyłączenie* opisują swoje wyłączenie
w atrybutach: `outage_id`, `kind` (`planned`, `failure`), `proximity`
([jak blisko](#jak-blisko-jest-wyłączenie)), `start`, `end` i `description`.

## Zdarzenia i automatyzacje

*Zmiany w wyłączeniach* wysyła jedno zdarzenie na każdą zmianę:

| Rodzaj zdarzenia | W interfejsie | Kiedy |
| --- | --- | --- |
| `planned_outage_announced` | Ogłoszono planowane wyłączenie | Opublikowano planowane wyłączenie. |
| `failure_reported` | Zgłoszono awarię | Zgłoszono awarię. |
| `outage_rescheduled` | Zmieniono termin wyłączenia | Zmienił się czas wyłączenia; `previous_start`, `previous_end` i `previous_windows` zawierają poprzedni. |
| `outage_revoked` | Odwołano wyłączenie | Odwołano planowane wyłączenie. |
| `outage_cleared` | Wyłączenie zakończone przed czasem | Wyłączenie zniknęło przed przewidywanym końcem, zwykle awarię usunięto wcześniej. |
| `planned_outage_reminder` | Przypomnienie o planowanym wyłączeniu | Planowane wyłączenie zaczyna się w ciągu czasu przypomnienia ustawionego w opcjach; `start` i `end` to przedział, który się zaczyna. |

Każde zdarzenie ma te same atrybuty co sensory. Nic nie jest zgłaszane dla
wyłączeń znanych już w chwili dodania adresu i nic nie jest zgłaszane dwa
razy po restarcie. Wyłączenie ogłoszone w ciągu czasu przypomnienia nie
dostaje osobnego przypomnienia.

`windows` wymienia wszystkie przedziały wyłączenia, każdy ze swoim `start`
i `end`: prace przez kilka dni mają przedział na każdy dzień, a same
`start` i `end` pokazałyby je jako jedno wyłączenie trwające całe noce.

Każde zdarzenie trafia też na magistralę zdarzeń jako
`poland_power_outages_event`, z dodatkowymi atrybutami `event_type`,
`device_id`, `entry_id` i `location` (nazwa adresu). Jedna automatyzacja,
która go nasłuchuje, obsługuje każdy obserwowany adres, także dodany
później:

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

<details>
<summary><b>Przykład:</b> powiadomienie o awarii z przewidywanym powrotem prądu</summary>

```yaml
triggers:
  - trigger: state
    entity_id: event.dom_zmiany_w_wylaczeniach
    not_from: [unknown, unavailable]
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type == 'failure_reported' }}"
actions:
  - action: notify.mobile_app_telefon
    data:
      title: Awaria prądu w domu
      message: >-
        {% set end = trigger.to_state.attributes.end %}
        Prąd ma wrócić {{ 'o ' ~ (end | as_datetime | as_local).strftime('%H:%M') if end else 'w nieznanym czasie' }}.
```

</details>

<details>
<summary><b>Przykład:</b> wyłączenie serwera 15 minut przed planowanym wyłączeniem</summary>

```yaml
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.dom_wylaczenia
    offset: "-00:15:00"
actions:
  - action: button.press
    target:
      entity_id: button.nas_shutdown
```

</details>

Identyfikatory encji, np. `event.dom_zmiany_w_wylaczeniach`, zależą od nazwy
adresu i języka Home Assistanta w chwili jego dodania; sprawdzisz je
w ustawieniach urządzenia.

Więcej, od ładowania samochodu przed planowanym wyłączeniem po lampkę, która
pokazuje awarię w domu rodziców, jest w
[gotowych automatyzacjach](https://maciejparol.github.io/ha-poland-power-outages/automations/).

## Blueprint z powiadomieniami

[![Otwórz swój Home Assistant i okno importu blueprintu.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmaciejparol%2Fha-poland-power-outages%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fpoland_power_outages%2Foutage_notifications.yaml)

Wysyła na telefony z aplikacją Home Assistant powiadomienia o każdym
rodzaju nowości i przed planowanymi wyłączeniami, dla każdego
obserwowanego adresu, także dodanego później, albo tylko dla wybranych.
Z jakim wyprzedzeniem przypominać o planowanym wyłączeniu, ustawiasz
w opcjach każdego adresu (domyślnie 12 godzin). Wiadomości są po polsku albo
po angielsku:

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
piętrzyć. Z włączonym *Also in Home Assistant* te same powiadomienia
pojawiają się też w powiadomieniach Home Assistanta, w pasku bocznym, aż do
odrzucenia. *Actions of your own* to własne akcje, uruchamiane przy każdym
powiadomieniu, z jego tytułem i treścią: głośnik, czat, własny skrypt.
Telefony nie są obowiązkowe, a ten, do którego nie da się dotrzeć, niczego
innego nie zatrzymuje.

Wersja 0.2 blueprintu nasłuchuje zdarzenia na magistrali, a nie encji
jednego adresu. Automatyzację utworzoną z wcześniejszej wersji trzeba po
ponownym imporcie utworzyć od nowa: nie ma już jej pól *Zmiany
w wyłączeniach*, *Następne planowane wyłączenie* i *Przypomnienie*.

Od wersji 1.6 pole *Phone* to *Phones*. Automatyzacja utworzona wcześniej
po ponownym imporcie blueprintu dalej powiadamia swój jeden telefon;
kolejne wybierzesz w *Phones*, edytując ją.

## Dashboard

### Gotowy dashboard

**Ustawienia → Dashboardy → Dodaj dashboard → Power Outages Poland**
(w sekcji *Custom*). Pokazuje każdy obserwowany adres i wspólny kalendarz,
a sam się aktualizuje, gdy dodasz adres albo zmienisz jego nazwę.

### Karta

Karta jest częścią integracji: nie trzeba dodawać żadnego zasobu. Wybierz
**Power Outages Poland** z listy kart albo wpisz:

```yaml
type: custom:poland-power-outages-card
device_id: 0123456789abcdef0123456789abcdef  # adres, wybierany w edytorze
```

| Opcja | Domyślnie | |
| --- | --- | --- |
| `device_id` | | Adres. |
| `title` | nazwa adresu | Tytuł nad stanem. |
| `max_items` | `5` | Ile wyłączeń pokazać pod stanem. |
| `show_addresses` | `false` | Pokazuj miejscowości, ulice i domy, których dotyczy każde wyłączenie, albo jego tekst, gdy operator ich nie wymienia. |

<p>
  <img alt="Karta podczas awarii" src="docs/images/card-failure-pl.png" width="400">
  <img alt="Karta z planowanymi wyłączeniami" src="docs/images/card-planned-pl.png" width="400">
</p>

Kliknięcie stanu otwiera historię sensora *Wyłączenie prądu*. Stopka podaje
operatora i jego obszar, do którego należy adres (rejon PGE Dystrybucja
albo Enea Operator, gminę u pozostałych), i prowadzi do strony wyłączeń
operatora: TAURON-a z wpisaną miejscowością, Enei z rejonem i mapy Stoen
w miejscu adresu; strona PGE nie przyjmuje adresu. Karta dostosowuje się do
Twojego motywu, języka, strefy czasowej i formatu godziny (12/24).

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

## Ograniczenia

- **Pięciu dużych operatorów.** Małe lokalne spółki dystrybucyjne, np. na
  terenach przemysłowych i kolejowe, nie publikują list wyłączeń; zobacz
  [Operatorzy](#operatorzy).
- **Nieoficjalne źródła.** Listy wyłączeń nie są udokumentowanymi API. Mogą
  się zmienić albo zacząć odrzucać zapytania; wtedy pojawi się o tym
  komunikat w sekcji Naprawy.
- **TAURON, Energa i Enea piszą miejsca tekstem.** Gdy TAURON nie wymienia
  domu, a w Enerdze i Enei zawsze, wyłączenie jest odnajdywane w tekście;
  nietypowe sformułowania są zgłaszane jako *niepewne*, a przegapione
  wyłączenie warto zgłosić w issue z dokładnym tekstem operatora.
- **Awarie pojawiają się z opóźnieniem.** Operator publikuje awarię, gdy
  ktoś ją zgłosi, a jej przewidywany koniec jest szacunkiem, który może się
  przesunąć. Enea nie podaje początku awarii: zaczyna się ona w chwili, gdy
  integracja pierwszy raz ją zobaczy.
- **Numery domów to zwykły tekst.** Nietypowe sformułowania są zgłaszane
  jako *niepewne*, a nie pomijane, co czasem oznacza fałszywy alarm.
  Przegapione wyłączenie warto zgłosić w issue z dokładnym tekstem
  operatora.
- **Rejon PGE jest ustalany na podstawie wyłączeń.** Potrzeba co najmniej
  jednego wyłączenia opublikowanego w tym samym powiecie. Do tego czasu
  krajowa lista PGE jest sprawdzana najpierw co 30 minut, potem coraz
  rzadziej, aż do co 6 godzin, więc pierwsze wyłączenie w okolicy może
  zostać zgłoszone z opóźnieniem.
- **Nie ma prądu, nie ma Home Assistanta.** Wiadomość o awarii pod Twoim
  własnym adresem dotrze do Ciebie tylko wtedy, gdy Home Assistant i jego
  połączenie z internetem działają na UPS-ie.
- **Tylko polskie adresy**, bo geokoder obejmuje Polskę.

## Najczęstsze pytania i problemy

<details>
<summary><b>Operator wymienia wyłączenie pod moim adresem, a Home Assistant go nie pokazuje.</b></summary>

Pobierz diagnostykę (**Ustawienia → Urządzenia oraz usługi → Power Outages
Poland → ⋮ → Pobierz diagnostykę**; adres jest w niej ukryty) i
[zgłoś issue](https://github.com/maciejparol/ha-poland-power-outages/issues/new/choose)
z diagnostyką i dokładnym tekstem operatora o domach, których dotyczy
wyłączenie. Listy numerów to zwykły tekst, a każde nowe sformułowanie
znalezione w praktyce staje się przypadkiem testowym.

</details>

<details>
<summary><b>Komunikat mówi „Brak wyłączeń operatora PGE Dystrybucja w pobliżu adresu …”.</b></summary>

Rejon dystrybucji PGE jest ustalany na podstawie wyłączeń opublikowanych
w tym samym powiecie. Dopóki żadnego nie ma, integracja sprawdza krajową
listę PGE, najpierw co 30 minut, potem coraz rzadziej, aż do co 6 godzin,
a komunikat zostaje; znika sam, gdy rejon jest już znany. Jeśli adres leży
poza obszarem PGE Dystrybucja, nic nigdy nie zostanie dla niego zgłoszone:
zmień konfigurację adresu (menu **⋮** wpisu) i wybierz operatora
z rachunku za prąd.

</details>

<details>
<summary><b>Komunikat mówi „TAURON Dystrybucja nie obsługuje …”.</b></summary>

Usługa TAURON-u twierdzi, że adres leży poza jego obszarem, więc nic nie
zostanie dla niego zgłoszone. Zmień konfigurację adresu (menu **⋮** wpisu)
i wybierz operatora wymienionego na rachunku za prąd jako operator systemu
dystrybucyjnego (OSD).

</details>

<details>
<summary><b>Komunikat mówi, że operator „blokuje listę wyłączeń”.</b></summary>

Serwer operatora odrzucił zapytanie, najpewniej przez ochronę przed
botami. Encje pozostają niedostępne, dopóki serwer znów nie udostępni listy,
a wtedy komunikat znika. Jeśli to trwa, sprawdź, czy jest aktualizacja
integracji.

</details>

<details>
<summary><b>Co się dzieje w czasie awarii pod moim własnym adresem?</b></summary>

Home Assistant też traci zasilanie, chyba że działa na UPS-ie z działającym
internetem. Wiadomości o awariach najbardziej przydają się dla innych
adresów, gdy nie ma Cię w domu, albo z UPS-em. Operatorzy publikują awarię,
gdy ktoś ją zgłosi, więc pojawia się z pewnym opóźnieniem.

</details>

<details>
<summary><b>Dlaczego wydarzenia w kalendarzu są w innym języku niż dashboard?</b></summary>

Tytuły wydarzeń w kalendarzu tworzy sam Home Assistant, w języku systemu
(**Ustawienia → System → Ogólne**), a dashboard używa języka każdego
użytkownika.

</details>

<details>
<summary><b>Gdzie zadać pytanie?</b></summary>

W [Discussions](https://github.com/maciejparol/ha-poland-power-outages/discussions).
Issues są na błędy i przegapione wyłączenia.

</details>

## Usuwanie

1. **Ustawienia → Urządzenia oraz usługi → Power Outages Poland**, potem dla
   każdego adresu **⋮ → Usuń**. Znikają jego encje, urządzenie i to, co
   zapamiętał o widzianych wyłączeniach.
2. Usuń dashboardy zbudowane z karty albo gotowy dashboard oraz
   automatyzacje utworzone z blueprintu; nie znikną same.
3. **HACS → Power Outages Poland → ⋮ → Remove**, a potem zrestartuj
   Home Assistant.

## Prywatność

- Adres jest wysyłany raz, podczas konfiguracji, do publicznego geokodera
  GUGiK.
- Współrzędne domu są wysyłane raz, podczas konfiguracji, do usługi
  ewidencji gruntów GUGiK (ULDK), żeby znaleźć działkę pod domem. Działka
  obserwowana bez adresu jest tam wyszukiwana po obrębie i numerze, a jej
  środek w geokoderze GUGiK, żeby ustalić miejscowość.
- Żeby podpowiedzieć operatora, nazwa miejscowości i jej kod TERYT są
  wysyłane podczas konfiguracji do PGE Dystrybucja i TAURON Dystrybucja.
- Do Energa Operator nic o adresie nie trafia: cała lista jest pobierana
  i czytana w Home Assistancie.
- Wyszukiwarka Enea Operator dostaje nazwę miejscowości podczas
  konfiguracji, żeby podpowiedzieć operatora, a nazwy miejscowości i gminy,
  dopóki rejon adresu nie jest znany; potem integracja pyta już tylko
  o rejon.
- Do Stoen Operator nic o adresie nie trafia: cała lista jest pobierana
  i czytana w Home Assistancie. Link w karcie otwiera mapę Stoen w miejscu
  adresu, w Twojej przeglądarce, tylko gdy go klikniesz.
- Zapytania do PGE Dystrybucja zawierają tylko numer rejonu dystrybucji,
  nigdy adres.
- Zapytania do TAURON Dystrybucja zawierają kody TERYT miejscowości
  i ulicy, a raz także numer domu, żeby poznać identyfikator domu
  w TAURON-ie; potem integracja pyta już tylko o gminę.
- Diagnostyka ukrywa adres, jego współrzędne, działkę i nazwę wpisu.

## Współpraca

Pytania i pomysły najlepiej zadawać w
[Discussions](https://github.com/maciejparol/ha-poland-power-outages/discussions);
issues są na błędy i przegapione wyłączenia. Zgłoszenia błędów
z diagnostyką, nowe sformułowania numerów domów i pull requesty są mile
widziane. [CONTRIBUTING.md](CONTRIBUTING.md) (po angielsku) opisuje
środowisko: jedno `mise run setup`, lokalny Home Assistant przez
`mise run dev` i sprawdzenia, które uruchamia CI. Wszyscy uczestnicy
przestrzegają [kodeksu postępowania](CODE_OF_CONDUCT.md).

## Zastrzeżenie

Projekt nieoficjalny, niezwiązany z PGE Dystrybucja S.A., TAURON
Dystrybucja S.A., Energa-Operator S.A., Enea Operator Sp. z o.o.,
Stoen Operator Sp. z o.o. ani żadnym innym operatorem systemu
dystrybucyjnego i przez nie niepopierany. Listy wyłączeń, które czyta, nie
są udokumentowane i mogą się zmienić bez uprzedzenia. Nie polegaj na nim
tam, gdzie od wiedzy o wyłączeniu zależy bezpieczeństwo.

## Licencja

[MIT](LICENSE)
