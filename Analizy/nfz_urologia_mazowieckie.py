#!/usr/bin/env python3
"""
NFZ API – Diagnostyka urologiczna, województwo mazowieckie
===========================================================
Pobiera z publicznego API NFZ dane o:
  - kolejkach do urologa (ambulatoryjne i szpitalne)
  - kolejkach na MRI miednicy/prostaty
  - świadczeniodawcach kontraktowanych w regionie
  - danych kontekstowych KRN (C61 – rak prostaty)

i oblicza wskaźniki intensywności diagnostyki względem benchmarków
dojrzałych systemów urologicznych (EAU-conform).

Wymagania:
  pip install requests pandas tabulate

Użycie:
  python nfz_urologia_mazowieckie.py
  python nfz_urologia_mazowieckie.py --year 2024 --output wyniki/
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

try:
    import pandas as pd
    PANDAS_OK = True
except ImportError:
    PANDAS_OK = False
    print("⚠  pandas niedostępny – tabele będą w formacie tekstowym")

# ──────────────────────────────────────────────────────────────────
# Konfiguracja
# ──────────────────────────────────────────────────────────────────

NFZ_BASE = "https://api.nfz.gov.pl/app"

PROVINCE_CODE = "14"          # mazowieckie w kodach NFZ
PROVINCE_NAME = "mazowieckie"

HEADERS = {
    "Accept": "application/vnd.api+json",
    "User-Agent": "NFZ-Urologia-Analiza/2.0 (badania naukowe)",
}

# Kody procedur ICD-9 – diagnostyka raka prostaty
PROCEDURE_CODES = {
    "88.761": "USG prostaty przezodbytniczy (TRUS)",
    "88.760": "USG prostaty przezbrzuszny",
    "88.972": "MRI miednicy mniejszej bez kontrastu",
    "88.973": "MRI miednicy mniejszej z kontrastem",
    "88.974": "MRI miednicy mniejszej – spektroskopia",
    # "60.110": "Biopsja prostaty pod kontrolą USG",
    # "60.111": "Biopsja prostaty fuzja MRI/TRUS",
    # "60.5":   "Radykalna prostatektomia",
    # "92.28":  "Brachyterapia prostaty",
}

# Frazy do przeszukiwania kolejek NFZ (katalog świadczeń)
QUEUE_QUERIES = {
    "urologia_amb": {
        "benefit": "urolog",
        "case": 2,
        "label": "Poradnia urologiczna (ambulatoryjna)",
    },
    "urologia_szp": {
        "benefit": "oddział urologii",
        "case": 1,
        "label": "Oddział urologii (szpitalny)",
    },
    "mri_miednica": {
        "benefit": "rezonans magnetyczny miednicy",
        "case": 2,
        "label": "MRI miednicy mniejszej",
    },
    "mri_prostata": {
        "benefit": "rezonans magnetyczny prostaty",
        "case": 2,
        "label": "MRI prostaty (mpMRI)",
    },
    "usg_prostata": {
        "benefit": "usg prostaty",
        "case": 2,
        "label": "USG prostaty",
    },
    "onkologia_urol": {
        "benefit": "urologia onkologiczna",
        "case": 2,
        "label": "Onkologia urologiczna (ambulatoryjna)",
    },
}

# Benchmarki dojrzałych systemów EAU-conform
# (na podstawie PRECISION, STHLM3-MRI, Lancet Commission 2024)
BENCHMARKS = {
    "mri_per_diagnosis":         {"min": 4.0,  "max": 5.0,  "alarm": 2.0},
    "trus_per_diagnosis":        {"min": 2.0,  "max": 3.0,  "alarm": 1.0},
    "total_imaging_per_diag":   {"min": 8.0,  "max": 15.0, "alarm": 4.0},
    "biopsy_per_diagnosis":      {"min": 1.5,  "max": 2.5,  "alarm": 1.0},
    "urology_wait_days":         {"ok": 60,    "alarm": 120},
    "mri_negative_rate_pct":     {"expected": 60, "note": "PI-RADS 1-2 w przesiewie"},
}

# ──────────────────────────────────────────────────────────────────
# Narzędzia pomocnicze
# ──────────────────────────────────────────────────────────────────

def safe_get(obj, *keys, default=None):
    """Null-safe pobieranie zagnieżdżonych pól słownika."""
    for key in keys:
        if not isinstance(obj, dict):
            return default
        obj = obj.get(key)
        if obj is None:
            return default
    return obj


def nfz_get(endpoint: str, params: dict, timeout: int = 30) -> dict | None:
    """Pojedyncze żądanie GET do API NFZ."""
    url = f"{NFZ_BASE}/{endpoint}"
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except requests.HTTPError as e:
        code = e.response.status_code
        if code == 404:
            return None          # brak wyników – nie traktujemy jako błąd
        print(f"  HTTP {code} dla {url} | params={params}", file=sys.stderr)
        return None
    except requests.RequestException as e:
        print(f"  Błąd sieci: {e}", file=sys.stderr)
        return None


def fetch_all_pages(
    endpoint: str,
    params: dict,
    page_size: int = 25,
    max_pages: int = 80,
    delay: float = 0.35,
) -> list[dict]:
    """Pobiera wszystkie strony z paginacją NFZ (page[number], page[size])."""
    all_items: list[dict] = []
    base_params = {**params, "page[size]": page_size, "page[number]": 1}

    for page_num in range(1, max_pages + 1):
        base_params["page[number]"] = page_num
        data = nfz_get(endpoint, base_params)

        if not data:
            break

        items = safe_get(data, "data", default=[])
        if not items:
            break

        all_items.extend(items)

        total_pages = safe_get(data, "meta", "pagination", "lastPage", default=1)
        count = safe_get(data, "meta", "pagination", "total", default="?")

        print(f"    str. {page_num}/{total_pages}  ({len(all_items)}/{count} rekordów)")

        if page_num >= int(total_pages):
            break

        time.sleep(delay)

    return all_items


# ──────────────────────────────────────────────────────────────────
# Moduły pobierania danych
# ──────────────────────────────────────────────────────────────────

def fetch_queues(queries: dict) -> dict:
    """
    Pobiera dane kolejek dla wszystkich zdefiniowanych kategorii.
    Zwraca słownik: klucz → {count, avg_wait, providers[]}.
    """
    results = {}

    for key, cfg in queries.items():
        label = cfg["label"]
        print(f"\n  ▸ {label}...")

        params = {
            "province": PROVINCE_CODE,
            "benefit":  cfg["benefit"],
            "case":     cfg["case"],
            "benefitForChildren": "false",
        }

        items = fetch_all_pages("queues", params, max_pages=60)

        # Agregacja czasów oczekiwania
        waiting_times = [
            w for i in items
            if (w := safe_get(i, "attributes", "averagePeriod")) is not None
            and isinstance(w, (int, float))
        ]

        providers = []
        for item in items:
            attrs = safe_get(item, "attributes", default={})
            stats  = safe_get(attrs, "statistics", default={})
            providers.append({
                "name":           safe_get(attrs, "provider"),
                "locality":       safe_get(attrs, "locality"),
                "phone":          safe_get(attrs, "phone"),
                "waiting_days":   safe_get(attrs, "averagePeriod"),
                "first_date":     safe_get(attrs, "dates", "date"),
                "awaiting":       safe_get(stats, "awaiting"),
                "removed":        safe_get(stats, "removed"),
                "average_period": safe_get(stats, "averagePeriod"),
            })

        results[key] = {
            "label":         label,
            "benefit_query": cfg["benefit"],
            "case_type":     cfg["case"],
            "count":         len(items),
            "avg_wait_days": round(sum(waiting_times) / len(waiting_times), 1)
                             if waiting_times else None,
            "min_wait_days": min(waiting_times) if waiting_times else None,
            "max_wait_days": max(waiting_times) if waiting_times else None,
            "providers":     providers,
        }

        if results[key]["count"] == 0:
            print(f"    ⚠  Brak wyników dla '{cfg['benefit']}'")
        else:
            avg = results[key]["avg_wait_days"]
            print(f"    ✓  {results[key]['count']} podmiotów | "
                  f"śr. oczekiwanie: {avg or 'N/D'} dni")

    return results


def krn_context() -> dict:
    """
    Dane kontekstowe KRN (C61 – rak gruczołu krokowego).
    KRN nie udostępnia publicznego API – dane z raportów statystycznych.
    Mazowieckie = ok. 15% populacji kraju → ~15% zachorowań krajowych.
    """
    return {
        "source": "Krajowy Rejestr Nowotworów – Centrum Onkologii Warszawa",
        "url": "https://onkologia.org.pl/pl/raporty",
        "note": "KRN nie posiada publicznego API. Dane poniżej z raportów rocznych KRN.",
        "icd10": "C61 – nowotwór złośliwy gruczołu krokowego",
        "polska_2022": {
            "nowe_przypadki":   20_812,
            "standaryzowany_wskaznik": 38.4,   # na 100 000 mężczyzn
            "smiertelnosc":     5_318,
        },
        "mazowieckie_szacunek": {
            "data_year":         2022,
            "udzial_ludnosci_pct": 14.8,
            "nowe_przypadki_szacunek": 3_080,  # 14.8% z 20 812
            "metoda":            "proporcja ludności woj. mazowieckiego do krajowej",
            "uwaga":             "Dane przybliżone – dokładne wymagają zapytania do CO-I",
        },
        "linki": {
            "KRN raport":    "https://onkologia.org.pl/pl/raporty",
            "CO-I Warszawa": "https://www.coi.waw.pl",
            "NFZ statystyki": "https://statystyki.nfz.gov.pl",
        },
    }


def compute_benchmarks(queues: dict, krn: dict) -> dict:
    """
    Oblicza wskaźniki intensywności diagnostyki i ocenia je
    względem benchmarków dojrzałych systemów EAU-conform.
    """
    new_cases = safe_get(
        krn, "mazowieckie_szacunek", "nowe_przypadki_szacunek", default=3_080
    )

    urologia_count = safe_get(queues, "urologia_amb",   "count", default=0)
    szpital_count  = safe_get(queues, "urologia_szp",   "count", default=0)
    mri_count      = safe_get(queues, "mri_miednica",   "count", default=0) + \
                     safe_get(queues, "mri_prostata",    "count", default=0)
    usg_count      = safe_get(queues, "usg_prostata",   "count", default=0)
    avg_wait       = safe_get(queues, "urologia_amb",   "avg_wait_days")

    def ocena_wskaznika(val, benchmark_key):
        bm = BENCHMARKS.get(benchmark_key, {})
        if val is None:
            return "brak danych"
        if "alarm" in bm and "min" in bm:
            if val < bm["alarm"]:
                return "🔴 PONIŻEJ PROGU ALARMOWEGO"
            elif val < bm["min"]:
                return "🟡 PONIŻEJ BENCHMARKU"
            elif val <= bm["max"]:
                return "🟢 W NORMIE"
            else:
                return "🔵 POWYŻEJ BENCHMARKU"
        elif "ok" in bm and "alarm" in bm:
            if val is None:
                return "brak danych"
            if val > bm["alarm"]:
                return "🔴 KOLEJKA KRYTYCZNA"
            elif val > bm["ok"]:
                return "🟡 KOLEJKA DŁUGA"
            else:
                return "🟢 AKCEPTOWALNA"
        return "brak kryterium"

    # Wskaźniki per rozpoznanie
    r_urologia = round(urologia_count / new_cases * 1000, 1) if new_cases else None
    r_mri      = round(mri_count      / new_cases, 2)        if new_cases else None
    r_usg      = round(usg_count      / new_cases, 2)        if new_cases else None
    r_total    = round((mri_count + usg_count) / new_cases, 2) if new_cases else None

    return {
        "dane_wejsciowe": {
            "nowe_przypadki_C61_rocznie": new_cases,
            "poradnie_urologiczne_amb":   urologia_count,
            "oddzialy_urologii_szp":      szpital_count,
            "podmioty_MRI":               mri_count,
            "podmioty_USG_prostaty":      usg_count,
            "avg_wait_urologia_dni":      avg_wait,
        },
        "wskazniki": {
            "poradnie_na_1000_nowych": r_urologia,
            "podmioty_MRI_per_diagnoza": r_mri,
            "podmioty_USG_per_diagnoza": r_usg,
            "laczne_imaging_per_diagnoza": r_total,
        },
        "oceny": {
            "MRI_per_diagnoza": ocena_wskaznika(r_mri, "mri_per_diagnosis"),
            "USG_per_diagnoza": ocena_wskaznika(r_usg, "trus_per_diagnosis"),
            "lacznie_per_diagnoza": ocena_wskaznika(r_total, "total_imaging_per_diag"),
            "czas_oczekiwania": ocena_wskaznika(avg_wait, "urology_wait_days"),
        },
        "benchmarki_referencyjne": BENCHMARKS,
        "uwagi": [
            "Wskaźniki per diagnoza oparte na LICZBIE PODMIOTÓW, nie liczbie badań.",
            "Liczba faktycznie wykonanych procedur wymaga danych z Raportu NFZ lub OW NFZ.",
            "Pobierz dane proceduralne z: https://statystyki.nfz.gov.pl (zakładka Świadczenia).",
            "Dla dokładnego benchmarkingu porównaj z powiatami sąsiednimi i woj. śląskim/małopolskim.",
        ],
    }


def nfz_statistics_note() -> dict:
    """
    Wskazówka jak uzyskać dane o liczbie wykonanych procedur (ICD-9).
    API NFZ nie udostępnia tych danych bezpośrednio – wymagane inne źródła.
    """
    return {
        "temat": "Liczba wykonanych procedur (ICD-9) – jak uzyskać",
        "opcje": {
            "1_statystyki_nfz": {
                "opis": "Portal Statystyczny NFZ – raporty wykonanych świadczeń",
                "url":  "https://statystyki.nfz.gov.pl",
                "dane": "Liczba procedur wg ICD-9, województwo, rok rozliczeniowy",
                "format": "Excel / CSV do pobrania",
            },
            "2_csioz_smz": {
                "opis": "Centrum e-Zdrowia – System Monitorowania Zagrożeń",
                "url":  "https://smz.ezdrowie.gov.pl",
                "dane": "Dane agregowane o procedurach medycznych",
            },
            "3_ow_nfz_mazowieckie": {
                "opis": "OW NFZ Mazowieckie – Wydział Analiz i Statystyki",
                "url":  "https://www.nfz-warszawa.pl",
                "kontakt": "Wniosek o dane na podstawie ustawy o dostępie do informacji publicznej",
                "procedury_ICD9": list(PROCEDURE_CODES.keys()),
            },
            "4_api_nfz_otwarte_dane": {
                "opis": "NFZ Open Data API – dostępne endpointy",
                "url":  "https://api.nfz.gov.pl",
                "dostepne": [
                    "GET /app/queues – kolejki (czas oczekiwania)",
                    "GET /app/agreements – umowy z NFZ",
                    "GET /app/providers – świadczeniodawcy",
                ],
                "niedostepne": [
                    "Liczba wykonanych procedur wg ICD-9",
                    "Liczba rozpoznań wg ICD-10 per powiat",
                ],
            },
        },
    }


# ──────────────────────────────────────────────────────────────────
# Raportowanie
# ──────────────────────────────────────────────────────────────────

def print_report(snapshot: dict) -> None:
    SEP = "=" * 65

    print(f"\n{SEP}")
    print("  RAPORT: Diagnostyka urologiczna – woj. mazowieckie")
    print(f"  Wygenerowano: {snapshot['metadata']['generated_at']}")
    print(SEP)

    # Kolejki
    print("\n📋 KOLEJKI NFZ\n")
    q = snapshot["queues"]
    rows = []
    for key, val in q.items():
        rows.append({
            "Kategoria":        val["label"],
            "Liczba podmiotów": val["count"],
            "Śr. czekanie [dni]": val["avg_wait_days"] or "N/D",
            "Min [dni]":        val["min_wait_days"]  or "N/D",
            "Max [dni]":        val["max_wait_days"]  or "N/D",
        })

    if PANDAS_OK:
        df = pd.DataFrame(rows)
        print(df.to_string(index=False))
    else:
        for r in rows:
            print(f"  {r['Kategoria']:<42} | {r['Liczba podmiotów']:>3} podmiotów | "
                  f"śr. {r['Śr. czekanie [dni]']} dni")

    # Benchmark
    print(f"\n{SEP}")
    print("  OCENA INTENSYWNOŚCI DIAGNOSTYKI")
    print(SEP)

    bm = snapshot["benchmark"]
    di = bm["dane_wejsciowe"]
    ws = bm["wskazniki"]
    oc = bm["oceny"]

    print(f"\n  Szacowana liczba nowych przypadków C61 rocznie:  {di['nowe_przypadki_C61_rocznie']:,}")
    print(f"  Poradnie urologiczne ambulatoryjne (NFZ):         {di['poradnie_urologiczne_amb']}")
    print(f"  Oddziały urologii szpitalnej (NFZ):               {di['oddzialy_urologii_szp']}")
    print(f"  Podmioty z MRI miednicy/prostaty (NFZ):           {di['podmioty_MRI']}")
    print(f"  Podmioty z USG prostaty (NFZ):                    {di['podmioty_USG_prostaty']}")

    print("\n  WSKAŹNIKI (podmioty, nie liczba badań):")
    print(f"  MRI per nowe rozpoznanie:     {ws['podmioty_MRI_per_diagnoza'] or 'N/D'}")
    print(f"  USG per nowe rozpoznanie:     {ws['podmioty_USG_per_diagnoza'] or 'N/D'}")
    print(f"  Łącznie imaging per diagnoza: {ws['laczne_imaging_per_diagnoza'] or 'N/D'}")

    print("\n  OCENY:")
    for klucz, ocena in oc.items():
        print(f"  {klucz:<30} {ocena}")

    # Benchmarki docelowe
    print(f"\n  DOCELOWE BENCHMARKI (dojrzały system EAU):")
    bref = bm["benchmarki_referencyjne"]
    for k, v in bref.items():
        if "min" in v:
            print(f"  {k:<32} {v['min']}–{v['max']}  (alarm: <{v['alarm']})")
        elif "ok" in v:
            print(f"  {k:<32} OK: <{v['ok']} dni  (alarm: >{v['alarm']} dni)")

    print(f"\n  ⚠  Uwagi:")
    for u in bm["uwagi"]:
        print(f"  • {u}")

    # Kody procedur
    print(f"\n{SEP}")
    print("  KODY ICD-9 – PROCEDURY DO ANALIZY DANYCH NFZ/KRN")
    print(SEP)
    for kod, opis in PROCEDURE_CODES.items():
        print(f"  {kod:<10}  {opis}")

    print(f"\n{SEP}\n")


def save_snapshot(snapshot: dict, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = output_dir / f"nfz_urologia_mazowieckie_{ts}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n💾 Snapshot JSON: {path}")
    return path


def export_csv(snapshot: dict, output_dir: Path) -> None:
    """Eksportuje tabelę podmiotów do CSV (jeśli pandas dostępny)."""
    if not PANDAS_OK:
        return

    rows = []
    for key, q in snapshot["queues"].items():
        for p in q["providers"]:
            rows.append({
                "kategoria":     q["label"],
                "nazwa":         p.get("name"),
                "miejscowosc":   p.get("locality"),
                "telefon":       p.get("phone"),
                "czekanie_dni":  p.get("waiting_days"),
                "pierwsza_data": p.get("first_date"),
                "oczekujacych":  p.get("awaiting"),
            })

    if rows:
        df = pd.DataFrame(rows)
        csv_path = output_dir / "podmioty_urologiczne_mazowieckie.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        print(f"📊 CSV podmiotów: {csv_path}")


# ──────────────────────────────────────────────────────────────────
# Główna funkcja
# ──────────────────────────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser(
        description="NFZ API – diagnostyka urologiczna woj. mazowieckie"
    )
    p.add_argument(
        "--output", default="nfz_dane",
        help="Katalog wynikowy (domyślnie: nfz_dane/)"
    )
    p.add_argument(
        "--no-csv", action="store_true",
        help="Pomiń eksport CSV"
    )
    return p.parse_args()


def main():
    args = parse_args()
    output_dir = Path(args.output)

    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  NFZ API – Diagnostyka urologiczna, woj. mazowieckie         ║")
    print(f"║  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                                       ║")
    print("╚══════════════════════════════════════════════════════════════╝")

    snapshot = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "province": PROVINCE_NAME,
            "province_code": PROVINCE_CODE,
            "api_base": NFZ_BASE,
            "procedure_codes_analysed": PROCEDURE_CODES,
        }
    }

    print("\n[1/4] Pobieranie danych kolejek NFZ...")
    snapshot["queues"] = fetch_queues(QUEUE_QUERIES)

    print("\n[2/4] Dane KRN (C61 – rak prostaty)...")
    snapshot["krn"] = krn_context()
    print(f"  Szacowana liczba nowych przypadków w woj. mazowieckim: "
          f"~{snapshot['krn']['mazowieckie_szacunek']['nowe_przypadki_szacunek']:,}/rok")

    print("\n[3/4] Obliczanie wskaźników benchmarkingowych...")
    snapshot["benchmark"] = compute_benchmarks(snapshot["queues"], snapshot["krn"])

    print("\n[4/4] Wskazówki dot. danych o liczbie procedur...")
    snapshot["jak_uzyskac_dane_proceduralne"] = nfz_statistics_note()

    # Zapis i raport
    save_snapshot(snapshot, output_dir)

    if not args.no_csv:
        export_csv(snapshot, output_dir)

    print_report(snapshot)

    return 0


if __name__ == "__main__":
    sys.exit(main())
