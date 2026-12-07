# Ultra Rooms: feed dostępności i cen dla platform

Plik JSON z wolnymi terminami i cenami pokoi Ultra, liczony co godzinę prosto z SON (źródło prawdy). Platformy pobierają go same, więc nie trzeba niczego przepisywać ręcznie.

- **Adres feedu Uniplaces:** https://mrcanon19.github.io/ultra-feed/uniplaces.json
- **Spotahome:** jeszcze nie; czeka na odpowiedź Hollie (ich feed przejmuje całe ogłoszenia: tytuł, min. 5 zdjęć, opis, i zdejmuje te, których nie ma w pliku).

## Skąd są dane

- Pokoje, cena (`expected_rent`) i kaucja (`deposit_required`) z SON.
- Zajęte dni: rezerwacje SON (`accommodations`) typu 0, 1, 2 i 11 (10 = anulowana), jak w `kontrola-kalendarzy`. `date_to` = dzień wyjazdu, liczony jako zajęty.
- `available_from` = pierwszy wolny dzień od dziś; `blocked_periods` = zajęte okresy na 2 lata do przodu.
- `listing_reference_id` = id pokoju w SON, `property_reference_id` = id mieszkania w SON.

## Czego nie wysyłamy

- Pokoje zarchiwizowane i bez ceny (np. kuchnia na Szlaku).
- Mieszkania i pokoje z `pomin.json` (dziś Jagiellońska 4, nieaktualna). **Wyłączenie albo przywrócenie mieszkania = zmiana w `pomin.json`**, nic w kodzie.

## Jak działa

- GitHub Actions (`.github/workflows/feed.yml`) co godzinę: `generuj.py` → `docs/uniplaces.json` → commit tylko przy zmianie danych → GitHub Pages.
- Bezpiecznik: gdy SON zwróci mniej niż 90% pokoi z poprzedniego feedu albo nie odpowie, workflow kończy się błędem i zostaje poprzedni plik (GitHub wysyła wtedy maila).
- Ochrona harmonogramu: każde uruchomienie włącza workflow przez API, bo GitHub wyłącza harmonogram w publicznym repo po 60 dniach bez aktywności.
- Token SON: sekret repo `SON_TOKEN` (ten sam co `son-api-token` w Keychain).

## Ręcznie

```bash
SON_TOKEN=$(security find-generic-password -s "son-api-token" -w) python3 generuj.py           # zapis do docs/
SON_TOKEN=$(security find-generic-password -s "son-api-token" -w) python3 generuj.py --sucho   # tylko podgląd
gh workflow run feed.yml -R MrCanon19/ultra-feed                                               # wymuś przebieg na GitHubie
```

## TL;DR

- Feed Uniplaces: https://mrcanon19.github.io/ultra-feed/uniplaces.json, co godzinę z SON.
- Dane: pokoje, ceny, kaucje i rezerwacje z SON; bez archiwalnych, bez ceny i z `pomin.json`.
- Wyłączenie mieszkania = wpis w `pomin.json`.
- Awaria SON albo nagły spadek liczby pokoi = błąd workflow, zostaje stary plik, mail od GitHuba.
- Spotahome: czeka na odpowiedź Hollie.
- Po końcu pracy w SON (najpóźniej 15.12.2026) sprawdzić, czy `SON_TOKEN` nadal działa.
