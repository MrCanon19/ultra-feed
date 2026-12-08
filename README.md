# Ultra Rooms: feed dostępności i cen dla platform

Plik JSON z wolnymi terminami i cenami pokoi Ultra, liczony co godzinę prosto z SON (źródło prawdy). Platformy pobierają go same, więc nie trzeba niczego przepisywać ręcznie.

- **Adres feedu Uniplaces:** https://mrcanon19.github.io/ultra-feed/uniplaces.json
- **Uniplaces:** mail z adresem wysłany na key@uniplaces.com 07.12.2026 10:20 (konto najem); czekamy, aż podepną.
- **Adres feedu Spotahome:** https://mrcanon19.github.io/ultra-feed/spotahome.json (wersja „compressed”: cena, kaucja, opłata administracyjna, zajętość; 153 pokoje, walidator Spotahome 08.12: bez błędów).
- **Spotahome:** link wysłany Hollie 08.12.2026 (z pytaniem o id i walutę PLN); ich zespół wdraża go w kilka dni. Znak, że działa: Solidarności 92/6 pok. 1 (Spotahome 1321277) spada z 2500 do 2400 zł; sprawdzenie w Kalendarzu 11.12.2026 9:00. Feed compressed niczego nie tworzy ani nie zdejmuje, tylko nadpisuje ceny i kalendarz istniejących ogłoszeń. Opis formatu: `../spotahome-compressed-feed-wymagania.pdf` (poza tym repo).

## Spotahome: co trzeba wiedzieć

- Wysyłamy tylko pokoje z `spotahome-pokoje.json`: id pokoju w SON → numer pokoju na Spotahome (ten z linku iCal w arkuszu Ani, zakładka „Ical synch.”). **Nowe ogłoszenie na Spotahome = nowy wpis w tym pliku**, inaczej feed go nie aktualizuje.
- Po włączeniu feed co godzinę nadpisuje na Spotahome cenę, kaucję i opłatę administracyjną. Zmiana zrobiona ręcznie w panelu Spotahome zniknie, więc ceny zmieniamy w SON.
- Kaucja = kaucja z SON (dziś wszędzie 1 czynsz). Brak kaucji w pliku skasowałby ją na Spotahome, dlatego cała sekcja `pricing` idzie zawsze.
- Opłata administracyjna: Spotahome przyjmuje tylko stałą kwotę, więc liczymy procent czynszu z SON: domyślnie 100%, wyjątki w `oplata_procent` (Mikołajczyka 19/8 i Rechniewskiego 3/3: 50%, Olbrachta 17/44: 0%). Decyzja Michała 08.12.2026, także dla trzech całych mieszkań, które miały opłatę od wartości umowy (Zgoda 12/200, Zgoda 13/12, Złota 11/56).
- Długości pobytu (`stay`) nie wysyłamy, więc minimum 30 dni ustawione na Spotahome zostaje.
- Zajętość: `occupancies` z rezerwacji SON; pokój wolny od dziś → `available_from`; remont albo blokada → `available_from: null`.

## Skąd są dane

- Pokoje, cena (`expected_rent`) i kaucja (`deposit_required`) z SON.
- Zajęte dni: rezerwacje SON (`accommodations`) typu 0, 1, 2 i 11 (10 = anulowana), jak w `kontrola-kalendarzy`. `date_to` = dzień wyjazdu, liczony jako zajęty.
- `available_from` = pierwszy wolny dzień od dziś; `blocked_periods` = zajęte okresy na 2 lata do przodu.
- Mieszkania wynajmowane i w całości (SON typ pokoju 3, „Cała nieruchomość”), i na pokoje (dziś Włodarzewska 67/8): zajęty pokój blokuje całość, zajęta całość blokuje każdy pokój; flaga remontu lub blokady któregoś pokoju blokuje całość.
- `listing_reference_id` = id pokoju w SON, `property_reference_id` = id mieszkania w SON.

## Czego nie wysyłamy

- Pokoje zarchiwizowane i bez ceny (np. kuchnia na Szlaku).
- Mieszkania i pokoje z `pomin.json` (dziś Jagiellońska 4, nieaktualna). **Wyłączenie albo przywrócenie mieszkania = zmiana w `pomin.json`**, nic w kodzie.

## Jak działa

- **Co godzinę (o :17) uruchamia go n8n na Mikrusie** (workflow „Ultra: feed platform co godzinę (GitHub)”, wywołanie `workflow_dispatch` tokenem ograniczonym do tego repo), bo harmonogram GitHuba w tym repo nie ruszył ani razu 07.12.2026. Harmonogram w `feed.yml` zostaje jako drugi tor.
- GitHub Actions (`.github/workflows/feed.yml`): `generuj.py` → `docs/uniplaces.json` i `docs/spotahome.json` → commit tylko przy zmianie danych → GitHub Pages.
- Błąd w n8n = alert na Telegramie (grupa „Alerty n8n”).
- Bezpiecznik: gdy SON zwróci mniej niż 90% pokoi z poprzedniego feedu (albo mniej niż 90% pokoi z `spotahome-pokoje.json`) lub nie odpowie, workflow kończy się błędem i zostają poprzednie pliki (GitHub wysyła wtedy maila).
- Ochrona harmonogramu: każde uruchomienie włącza workflow przez API, bo GitHub wyłącza harmonogram w publicznym repo po 60 dniach bez aktywności.
- Token SON: sekret repo `SON_TOKEN` (ten sam co `son-api-token` w Keychain).

## Ręcznie

```bash
export SSL_CERT_FILE=$(python3 -c "import certifi;print(certifi.where())")                      # lokalny Python z python.org nie ma certyfikatów
SON_TOKEN=$(security find-generic-password -s "son-api-token" -w) python3 generuj.py           # zapis do docs/
SON_TOKEN=$(security find-generic-password -s "son-api-token" -w) python3 generuj.py --sucho   # tylko podgląd
gh workflow run feed.yml -R MrCanon19/ultra-feed                                               # wymuś przebieg na GitHubie
```

## TL;DR

- Feed Uniplaces: https://mrcanon19.github.io/ultra-feed/uniplaces.json, Spotahome: https://mrcanon19.github.io/ultra-feed/spotahome.json; oba co godzinę z SON.
- Dane: pokoje, ceny, kaucje i rezerwacje z SON; bez archiwalnych, bez ceny i z `pomin.json`.
- Wyłączenie mieszkania = wpis w `pomin.json`.
- Uruchamia n8n co godzinę (o :17); awaria SON albo nagły spadek liczby pokoi = błąd workflow, zostaje stary plik, mail od GitHuba.
- Uniplaces dostał adres 07.12; Spotahome: wersja compressed gotowa 08.12, nowe ogłoszenie = wpis w `spotahome-pokoje.json`, ceny zmieniamy w SON (panel Spotahome zostanie nadpisany).
- Całość mieszkania i jego pokoje blokują się wzajemnie.
- Po końcu pracy w SON (najpóźniej 15.12.2026) sprawdzić, czy `SON_TOKEN` nadal działa; token GitHuba dla n8n wygasa 07.12.2027 (przypomnienie w Kalendarzu 30.11.2027).
