#!/usr/bin/env python3
"""Feed dostępności i cen pokoi Ultra dla platform (najpierw Uniplaces), liczony prosto z SON.

Źródło prawdy: SON (pokoje, ceny `expected_rent`, kaucje, rezerwacje `accommodations`).
Wynik: docs/uniplaces.json (GitHub Pages). Plik zmienia się tylko, gdy zmienią się dane,
więc `updated_at` = chwila ostatniej realnej zmiany.

Uruchomienie: SON_TOKEN=... python3 generuj.py [--sucho]
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SON_BASE = "https://s3api.systemobsluginajmu.pl/v2"
# Typy rezerwacji w SON liczone jako zajęte (jak w kontrola-kalendarzy: 10 = anulowana, 11 = blokada platform)
SON_TYPY_ZAJETE = {"0", "1", "2", "11"}
HORYZONT_DNI = 730          # jak daleko w przód liczymy zajętość
MIN_UDZIAL_POKOI = 0.9      # nowy feed musi mieć >= 90% pokoi poprzedniego, inaczej nie publikujemy
WYJSCIE = Path(__file__).parent / "docs"


class Son:
    def __init__(self, token):
        self.token = token

    def get(self, endpoint, params=None):
        url = f"{SON_BASE}/{endpoint}" + (f"?{urllib.parse.urlencode(params)}" if params else "")
        ostatni = None
        for proba in range(5):
            req = urllib.request.Request(url, headers={
                "X-SON-TOKEN": self.token, "X-Requested-With": "XMLHttpRequest", "User-Agent": "ultra-feed"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                # 500 z SON bywa chwilowe (23.12.2026: jeden przebieg padł, następny przeszedł)
                if e.code in (429, 500, 502, 503, 504):
                    ostatni = f"HTTP {e.code}"
                    time.sleep(int(e.headers.get("Retry-After") or 5 * (proba + 1)))
                    continue
                raise RuntimeError(f"SON {endpoint}: HTTP {e.code}") from None
            except (urllib.error.URLError, TimeoutError) as e:
                if "CERTIFICATE_VERIFY_FAILED" in str(e):  # lokalny Python z python.org: to nie awaria SON
                    raise RuntimeError("Brak certyfikatów w Pythonie: export SSL_CERT_FILE=$(python3 -c "
                                       "\"import certifi;print(certifi.where())\")") from None
                ostatni = e
                time.sleep(3 * (proba + 1))
        raise RuntimeError(f"SON {endpoint}: brak odpowiedzi po 5 próbach ({ostatni})")

    def lista(self, endpoint, params=None):
        wynik, strona = [], 1
        while True:
            if strona > 200:
                raise RuntimeError(f"SON {endpoint}: ponad 200 stron")
            d = self.get(endpoint, {**(params or {}), "page": strona, "per_page": 100})
            rows = d.get("data", d) if isinstance(d, dict) else d
            if not rows:
                break
            wynik += rows
            last = (d.get("meta") or {}).get("last_page") if isinstance(d, dict) else None
            if not last or strona >= last:
                break
            strona += 1
        return wynik


def kwota(tekst):
    """'2 400,00 PLN' -> 2400; brak -> None."""
    if not tekst:
        return None
    liczba = re.sub(r"[^\d,.]", "", str(tekst)).replace(",", ".")
    try:
        return round(float(liczba))
    except ValueError:
        return None


def okresy(dni):
    """Posortowane dni -> [{'from','to'}] (to = ostatni zajęty dzień, włącznie)."""
    wynik = []
    for d in sorted(dni):
        if wynik and d == wynik[-1][1] + timedelta(days=1):
            wynik[-1][1] = d
        else:
            wynik.append([d, d])
    return [{"from": a.isoformat(), "to": b.isoformat()} for a, b in wynik]


def zbuduj(son, dzis):
    koniec = dzis + timedelta(days=HORYZONT_DNI)
    pomin = json.loads((Path(__file__).parent / "pomin.json").read_text())
    pokoje = []
    for e in son.lista("estates"):
        if str(e["id"]) in pomin["mieszkania"]:
            continue
        adres = ", ".join(x for x in [e.get("full_address") or e.get("address_with_city")] if x)
        zajete = {}
        for a in son.lista("accommodations", {"estate_id": e["id"]}):
            if str(a.get("type")) not in SON_TYPY_ZAJETE or not a.get("date_from") or not a.get("date_to"):
                continue
            od = max(date.fromisoformat(a["date_from"][:10]), dzis)
            do = min(date.fromisoformat(a["date_to"][:10]), koniec)  # date_to = dzień wyjazdu, zajęty
            d = od
            while d <= do:
                zajete.setdefault(a.get("room_id"), set()).add(d)
                d += timedelta(days=1)
        aktywne = [r for r in son.lista(f"estates/{e['id']}/rooms") if not r.get("is_archived")]
        # SON typ 3 = cała nieruchomość. Gdy mieszkanie ma też pokoje, zajęty pokój blokuje całość,
        # a zajęta całość blokuje każdy pokój (inaczej platforma sprzeda to samo dwa razy).
        cale = {r["id"] for r in aktywne if str(r.get("type")) == "3"}
        dni_pokoi = set().union(*(zajete.get(r["id"], set()) for r in aktywne if r["id"] not in cale))
        dni_calosci = set().union(*(zajete.get(i, set()) for i in cale))
        blok_pokoi = any(r.get("is_under_renovation") or r.get("is_blocked_reservation")
                         for r in aktywne if r["id"] not in cale)
        for r in aktywne:
            if str(r["id"]) in pomin["pokoje"] or not kwota(r.get("expected_rent")):
                continue
            cala = r["id"] in cale
            dni = zajete.get(r["id"], set()) | (dni_pokoi if cala else dni_calosci)
            zablokowany = bool(r.get("is_under_renovation") or r.get("is_blocked_reservation")
                               or (cala and blok_pokoi))
            wolny_od = None
            if not zablokowany:
                d = dzis
                while d <= koniec and d in dni:
                    d += timedelta(days=1)
                wolny_od = d.isoformat() if d <= koniec else None
            czynsz, kaucja = kwota(r.get("expected_rent")), kwota(r.get("deposit_required"))
            pokoje.append({
                "listing_reference_id": str(r["id"]),
                "property_reference_id": str(e["id"]),
                "address": adres,
                "city": e.get("city"),
                "postal_code": e.get("zip"),
                "room_name": r.get("name") or "",
                "size_sqm": r.get("floorage") or None,  # 0 w SON = nie wpisano
                "available_from": wolny_od,
                "blocked_periods": okresy(dni),
                "currency_code": "PLN",
                "rents": czynsz,
                "deposit": {"currency": "PLN", "value": kaucja} if kaucja else None,
            })
    pokoje.sort(key=lambda p: (p["address"], p["room_name"]))
    return pokoje


def main():
    sucho = "--sucho" in sys.argv
    token = os.environ.get("SON_TOKEN")
    if not token:
        sys.exit("Brak SON_TOKEN")
    dzis = datetime.now(timezone.utc).astimezone().date()
    pokoje = zbuduj(Son(token), dzis)

    plik = WYJSCIE / "uniplaces.json"
    stary = json.loads(plik.read_text()) if plik.exists() else None
    if stary and len(pokoje) < MIN_UDZIAL_POKOI * len(stary["listings"]):
        sys.exit(f"STOP: {len(pokoje)} pokoi zamiast {len(stary['listings'])}; nie publikuję niepełnego feedu")
    print(f"Pokoje: {len(pokoje)}, wolne od dziś: {sum(p['available_from'] == dzis.isoformat() for p in pokoje)}")

    mapa = json.loads((Path(__file__).parent / "spotahome-pokoje.json").read_text())
    spota, braki = spotahome(pokoje, mapa)
    for b in braki:
        print(f"UWAGA Spotahome: {b}")
    if len(spota) < MIN_UDZIAL_POKOI * len(mapa["pokoje"]):
        sys.exit(f"STOP: Spotahome {len(spota)} z {len(mapa['pokoje'])} pokoi; nie publikuję niepełnego feedu")
    print(f"Spotahome: {len(spota)} pokoi")

    if sucho:
        print(json.dumps(pokoje[:2], ensure_ascii=False, indent=1))
        print(json.dumps(spota[:2], ensure_ascii=False, indent=1))
        return
    WYJSCIE.mkdir(exist_ok=True)
    if stary and stary["listings"] == pokoje:
        print("Uniplaces: bez zmian w danych, plik zostaje.")
    else:
        feed = {
            "provider": "Ultra Rooms",
            "source": "SON (System Obsługi Najmu)",
            "integration_type": "availabilities_and_price",
            "updated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "listings": pokoje,
        }
        plik.write_text(json.dumps(feed, ensure_ascii=False, indent=1) + "\n")
        print(f"Zapisano {plik}")
    # Spotahome (compressed): obiekt z jednym kluczem "properties", bez znacznika czasu, więc plik zmienia się tylko z danymi
    plik_s = WYJSCIE / "spotahome.json"
    tresc = json.dumps({"properties": spota}, ensure_ascii=False, indent=1) + "\n"
    if plik_s.exists() and plik_s.read_text() == tresc:
        print("Spotahome: bez zmian w danych, plik zostaje.")
    else:
        plik_s.write_text(tresc)
        print(f"Zapisano {plik_s}")


def spotahome(pokoje, mapa):
    """Feed compressed Spotahome: tylko pokoje z spotahome-pokoje.json, id = numer pokoju na Spotahome.
    Cała sekcja pricing za każdym razem (brak kaucji w pliku kasuje ją na Spotahome)."""
    po_id = {p["listing_reference_id"]: p for p in pokoje}
    wynik, braki = [], []
    for son_id, m in mapa["pokoje"].items():
        p = po_id.get(son_id)
        if not p:
            braki.append(f"{m['opis']} (SON {son_id}) nie ma w danych z SON (archiwum, brak ceny albo pomin.json)")
            continue
        procent = mapa["oplata_procent"].get(son_id, mapa["oplata_procent_domyslnie"])
        if p["available_from"] is None:  # remont, blokada albo zajęty przez cały horyzont
            dostepnosc = {"available_from": None}
        elif p["blocked_periods"]:
            dostepnosc = {"occupancies": p["blocked_periods"]}
        else:
            dostepnosc = {"available_from": p["available_from"]}
        wynik.append({
            "id": m["spotahome_id"],
            "pricing": {
                "monthly": p["rents"],
                "deposit": (p["deposit"] or {}).get("value"),
                "admin_fee": round(p["rents"] * procent / 100),
            },
            "availabilities": dostepnosc,
        })
    wynik.sort(key=lambda x: int(x["id"]))
    return wynik, braki


if __name__ == "__main__":
    main()
