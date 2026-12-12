# Instalacja

Integracja wymaga Home Assistanta 2026.11 lub nowszego.

## HACS

[![Otwórz swój Home Assistant i to repozytorium w HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maciejparol&repository=ha-poland-power-outages&category=integration)

1. Otwórz HACS, potem **⋮ → Custom repositories** i dodaj
   `https://github.com/maciejparol/ha-poland-power-outages` jako
   **Integration**.
2. Znajdź **Power Outages Poland** i pobierz.
3. Zrestartuj Home Assistanta.

HACS pokazuje nowe wersje, gdy tylko się ukażą, razem z opisem zmian.

## Ręcznie

Pobierz `poland_power_outages.zip` z
[najnowszego wydania](https://github.com/maciejparol/ha-poland-power-outages/releases/latest),
rozpakuj go do `custom_components/poland_power_outages` w swojej konfiguracji
i zrestartuj Home Assistanta. W archiwach *Source code* brakuje karty na
dashboard.

Przy aktualizacji zastąp zawartość tego katalogu zawartością nowego zipa.

## Dalej

[Dodaj adres](configuration.md).

## Usuwanie

1. **Ustawienia → Urządzenia oraz usługi → Power Outages Poland**, potem dla
   każdego adresu **⋮ → Usuń**. Znikają jego encje, urządzenie i to, co
   zapamiętał o widzianych wyłączeniach.
2. Usuń dashboardy zbudowane z karty albo gotowy dashboard oraz
   automatyzacje utworzone z blueprintu; nie znikną same.
3. **HACS → Power Outages Poland → ⋮ → Remove**, a potem zrestartuj Home
   Assistanta.
