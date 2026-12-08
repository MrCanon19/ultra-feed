# Ultra Rooms: feed dostępności i cen dla platform

Plik JSON z wolnymi terminami i cenami pokoi Ultra, liczony co godzinę prosto z SON (źródło prawdy). Platformy pobierają go same, więc nie trzeba niczego przepisywać ręcznie.

- **Adres feedu Uniplaces:** https://mrcanon19.github.io/ultra-feed/uniplaces.json
- **Uniplaces:** mail z adresem wysłany na key@uniplaces.com 07.12.2026 10:20 (konto najem); czekamy, aż podepną.
- **Spotahome:** jeszcze nie. Hollie 08.12: jest wersja skrócona („compressed”), tylko kalendarz i ceny, bez tytułów i zdjęć; ogłoszeń spoza feedu nie rusza. Czekamy na jej format (nie ma go w PDF-ie od Hollie ani publicznie); potem dopisujemy `spotahome.json`, wysyłamy jej link, a ich zespół wdraża to w kilka dni.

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
- GitHub Actions (`.github/workflows/feed.yml`): `generuj.py` → `docs/uniplaces.json` → commit tylko przy zmianie danych → GitHub Pages.
- Błąd w n8n = alert na Telegramie (grupa „Alerty n8n”).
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
- Uruchamia n8n co godzinę (o :17); awaria SON albo nagły spadek liczby pokoi = błąd workflow, zostaje stary plik, mail od GitHuba.
- Uniplaces dostał adres 07.12; Hollie (Spotahome) dostała pytania 07.12, czekamy (SON nie ma zdjęć ani współrzędnych).
- Całość mieszkania i jego pokoje blokują się wzajemnie.
- Po końcu pracy w SON (najpóźniej 15.12.2026) sprawdzić, czy `SON_TOKEN` nadal działa; token GitHuba dla n8n wygasa 07.12.2027 (przypomnienie w Kalendarzu 30.11.2027).
