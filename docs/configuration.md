# Konfiguracja

## Dodawanie adresu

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

![Dodawanie adresu](images/config-flow.png){ width="620" }

Jeśli nazwa jest niejednoznaczna (wsi o nazwie *Nowa Wieś* jest wiele),
wybierasz właściwą z listy z gminą, powiatem i województwem. Numer
mieszkania, np. w `104 m. 5` albo `104/5`, jest pomijany. Gdy w rejestrze
adresów nie ma dokładnie takiego adresu, do potwierdzenia pokazywane są
podobne: ulica zapisana krócej niż w rejestrze albo dom, który rejestr
numeruje razem z sąsiednim, np. `46/47` zamiast `47`. Adres nigdy nie jest
zamieniany na podobny bez pytania.

Każdy kolejny adres dodajesz, dodając integrację jeszcze raz. Żeby później
zmienić adres, wybierz w menu **⋮** jego wpisu ponowną konfigurację.

### Działka bez adresu

Działka jest wyszukiwana w usłudze ewidencji gruntów
[GUGiK](https://www.geoportal.gov.pl/) i obserwowana w swojej miejscowości:
tej, od której pochodzi nazwa obrębu w tej samej gminie, albo
w miejscowości najbliższego adresu. Wyłączenie, które wymienia działkę,
dotyczy adresu, podobnie jak wyłączenie całej miejscowości; wyłączenie
całej ulicy jest *niepewne*, bo ulica działki nie jest znana.

Jeśli wiele działek ma tę samą nazwę obrębu i numer (wsi *Nowa Wieś* są
dziesiątki), wpisz identyfikator działki, np. `146510_8.0301.56/3`, który
[Geoportal](https://mapy.geoportal.gov.pl/) pokazuje dla każdej działki.

### Łódź

PGE Dystrybucja podaje wyłączenia w Łodzi według pięciu dzielnic
(*Łódź-Bałuty*, *-Górna*, *-Polesie*, *-Śródmieście*, *-Widzew*), których
wyszukiwarka adresów nie zna. Adres w Łodzi wpisuje się normalnie i pasuje
do wyłączeń z każdej z tych dzielnic; sama dzielnica jest obserwowana
w całości.

## Wybór operatora

Potem wybierasz [operatora](operators.md), który dostarcza prąd pod ten
adres. Jego nazwa jest na rachunku za prąd, jako operator systemu
dystrybucyjnego (OSD); to nie zawsze ta sama firma, która sprzedaje prąd.

Operator, który potwierdzi, że obsługuje adres, jest od razu zaznaczony:

- **PGE Dystrybucja** i **TAURON Dystrybucja** potrafią to stwierdzić dla
  większości adresów;
- **Energa Operator** i **Enea Operator** tylko wtedy, gdy bieżące
  wyłączenie wymienia miejscowość;
- **Stoen Operator** dla każdego adresu w Warszawie, gdzie część ulic
  obsługuje też PGE Dystrybucja.

Operatora, który podaje, że nie obsługuje adresu, nie da się wybrać. Jeśli
lista wyłączeń operatora akurat nie odpowiada, możesz mimo to zapisać adres;
wyłączenia pojawią się, gdy lista znów zacznie odpowiadać.

![Wybór operatora: zaznaczony jest ten, który potwierdził, że obsługuje adres](images/config-flow-operator.png){ width="620" }

## Opcje

**Konfiguruj** przy wpisie adresu:

| Opcja | Domyślnie | |
| --- | --- | --- |
| Zgłaszaj wyłączenia dla | Ten adres | Jak daleko od adresu wyłączenie jeszcze się liczy: *ten adres*, *ta ulica*, *ta miejscowość* albo *ta gmina*. Wyłączenia całej ulicy lub miejscowości liczą się zawsze. |
| Zgłaszaj niepewne wyłączenia | włączone | Zgłaszaj wyłączenia, których listy domów nie da się pewnie odczytać. |
| Rodzaje wyłączeń | planowane wyłączenia, awarie | Wyłączenie rodzaju usuwa też jego encje. |
| Horyzont | 14 dni | Jak daleko w przód liczą się *Nadchodzące planowane wyłączenia*. |
| Pokazuj odwołane wyłączenia w kalendarzu | wyłączone | Zostawiaj odwołane planowane wyłączenia w kalendarzu, oznaczone jako odwołane. |
| Przypomnienie przed planowanym wyłączeniem | 12 h | Kiedy wysłać zdarzenie `planned_outage_reminder`; 0 wyłącza przypomnienie. |

Co dokładnie znaczy *ta ulica* albo *niepewne*, wyjaśnia sekcja
[Jak blisko jest wyłączenie?](entities.md#jak-blisko-jest-wyłączenie)
