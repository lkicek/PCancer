# -*- coding: utf-8 -*-
"""
standaryzacja_bezposrednia_plonsk_2019_2023.py
================================================
Obliczenie oczekiwanej liczby zachorowań na raka gruczołu krokowego
w powiecie płońskim w oknie 2019–2023 metodą standaryzacji bezpośredniej.

Metodologia (Dos Santos Silva / IARC, 1999):
    E_i = r_i^(Maz) × L_i^(Pło, 2019–2023) / 100 000
    E   = Σ E_i

    gdzie:
      r_i^(Maz)            – współczynnik zachorowalności na 100 000 mężczyzn
                              województwa mazowieckiego w i-tej grupie wiekowej
                              (populacja referencyjna, KRN)
      L_i^(Pło, 2019–2023) – osobolata (person-years) mężczyzn powiatu
                              płońskiego w i-tej grupie wiekowej, liczone jako
                              suma liczebności populacji na 31.12 każdego roku
                              w oknie 2019–2023 (5 punktów czasowych, BDL GUS)
      E                    – oczekiwana liczba zachorowań w okresie 5-letnim,
                              gdyby zachorowalność w powiecie płońskim była
                              taka sama jak na Mazowszu.

Źródła danych:
  - Współczynniki mazowieckie: Krajowy Rejestr Nowotworów (KRN).
  - Populacja mężczyzn powiatu płońskiego wg 5-letnich grup wieku:
    Bank Danych Lokalnych GUS (https://bdl.stat.gov.pl).

Źródła danych wejściowych (w kolejności priorytetu, osobno dla każdego):

  Populacja mężczyzn powiatu płońskiego:
    1) plik CSV  'populacja_plonsk.csv'   w katalogu skryptu
    2) plik XLSX 'populacja_plonsk.xlsx'  w katalogu skryptu
    3) okno dialogowe wyboru pliku (jeżeli tkinter dostępny)
    4) słownik POPULACJA_PLONSK zaszyty w kodzie (wariant awaryjny)

  Współczynniki referencyjne (Mazowsze, KRN):
    1) plik CSV  'wspolczynniki_mazowsze.csv'   w katalogu skryptu
    2) plik XLSX 'wspolczynniki_mazowsze.xlsx'  w katalogu skryptu
    3) słownik WSP_MAZOWSZE zaszyty w kodzie (wariant awaryjny)

Format pliku populacji (CSV i XLSX — identyczny):
  - pierwsza kolumna: 'grupa_wiekowa' z etykietami:
    45-49, 50-54, 55-59, 60-64, 65-69, 70-74, 75-79, 80-84, 85+
  - kolejne kolumny: 2019, 2020, 2021, 2022, 2023 (liczby mężczyzn)
  - CSV: separator ';', kodowanie UTF-8 (z BOM lub bez)
  - XLSX: aktywny arkusz lub arkusz o nazwie 'populacja'

Format pliku współczynników (CSV i XLSX — identyczny):
  - pierwsza kolumna: 'grupa_wiekowa' (te same etykiety co wyżej)
  - druga kolumna:    'wsp_na_100k' (zachorowalność na 100 000 mężczyzn)
  - akceptowany separator dziesiętny: '.' lub ','
  - XLSX: aktywny arkusz lub arkusz o nazwie 'wspolczynniki'

Uwagi metodologiczne:
  - Dolną granicę wieku ustalono na 45 lat (zgodnie z EAU Guidelines).
  - Wartość E interpretuje się jako oczekiwaną sumę zachorowań w okresie
    5-letnim. Dla porównania z roczną obserwowaną liczbą przypadków (n=80
    w 2023 r. wg KRN) właściwe jest E/5.
  - W razie rozbieżności liczebności między kolejnymi eksportami BDL
    (cykle korekcyjne GUS) należy korzystać z najnowszego dostępnego pliku
    i opatrzyć wynik przypisem metodologicznym.

Uruchomienie:
    python standaryzacja_bezposrednia_plonsk_2019_2023.py

Wyjście:
  - tabela w konsoli,
  - plik CSV zapisany w katalogu skryptu
    (kompatybilny z Excel PL: separator ";", przecinek dziesiętny).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Optional

# --- Import opcjonalnych zależności z "miękkim" fallbackiem ---
try:
    import openpyxl  # do wczytywania eksportów BDL GUS i plików przykładowych
    _HAS_OPENPYXL = True
except ImportError:
    _HAS_OPENPYXL = False

try:
    import tkinter as tk
    from tkinter import filedialog
    _HAS_TK = True
except ImportError:
    _HAS_TK = False


# =============================================================
# KONFIGURACJA
# =============================================================

# Katalog skryptu – wszystkie ścieżki I/O są względne wobec niego.
KATALOG_SKRYPTU = Path(__file__).resolve().parent

# Grupy wiekowe 5-letnie (dolna granica 45 lat – EAU 2024).
GRUPY_WIEKOWE = ['45-49', '50-54', '55-59', '60-64', '65-69',
                 '70-74', '75-79', '80-84', '85+']

# Okno 5-letnie objęte standaryzacją (spójne z rokiem sprawozdawczym KRN 2023).
LATA = [2019, 2020, 2021, 2022, 2023]

# Nazwy plików domyślnie wyszukiwane obok skryptu.
DEFAULT_POP_CSV  = 'populacja_plonsk.csv'
DEFAULT_POP_XLSX = 'populacja_plonsk.xlsx'
DEFAULT_WSP_CSV  = 'wspolczynniki_mazowsze.csv'
DEFAULT_WSP_XLSX = 'wspolczynniki_mazowsze.xlsx'


# -------------------------------------------------------------
# Współczynniki zachorowalności – mężczyźni województwa mazowieckiego
# (na 100 000 mężczyzn). Wariant awaryjny – używany tylko wtedy,
# gdy brak zewnętrznego pliku 'wspolczynniki_mazowsze.csv/.xlsx'.
#
# Wartości domyślne: KRN 2023 (Tabela 3 pracy dyplomowej).
# Dla produkcyjnego użycia zaleca się umieszczenie aktualnych
# współczynników w zewnętrznym pliku — ułatwia to ich wymianę
# (np. na średnie 5-letnie z KRN lub nowsze dane po publikacji
# raportu za kolejny rok) bez modyfikacji kodu skryptu.
# -------------------------------------------------------------
WSP_MAZOWSZE: dict[str, float] = {
    '45-49':   8.0,
    '50-54':  35.3,
    '55-59':  94.0,
    '60-64': 217.5,
    '65-69': 393.8,
    '70-74': 553.9,
    '75-79': 584.6,
    '80-84': 414.5,
    '85+':   237.8,
}


# -------------------------------------------------------------
# Populacja mężczyzn powiatu płońskiego wg 5-letnich grup wieku.
# Wariant awaryjny – używany tylko wtedy, gdy brak plików wejściowych.
# -------------------------------------------------------------
POPULACJA_PLONSK: dict[int, dict[str, Optional[int]]] = {
    2019: {g: None for g in GRUPY_WIEKOWE},
    2020: {g: None for g in GRUPY_WIEKOWE},
    2021: {g: None for g in GRUPY_WIEKOWE},
    2022: {g: None for g in GRUPY_WIEKOWE},
    2023: {g: None for g in GRUPY_WIEKOWE},
}


# =============================================================
# WCZYTYWANIE DANYCH
# =============================================================

def _waliduj_strukture(populacja: dict, zrodlo: str) -> None:
    """Sprawdza kompletność wczytanych danych."""
    braki = []
    for rok in LATA:
        if rok not in populacja:
            braki.append(f"brak całego roku {rok}")
            continue
        for grupa in GRUPY_WIEKOWE:
            if populacja[rok].get(grupa) is None:
                braki.append(f"rok {rok}, grupa {grupa}")
    if braki:
        raise ValueError(
            f"Niekompletne dane w {zrodlo}:\n  - "
            + "\n  - ".join(braki)
        )


def _waliduj_wspolczynniki(wsp: dict, zrodlo: str) -> None:
    """Sprawdza kompletność wczytanych współczynników."""
    braki = [g for g in GRUPY_WIEKOWE if wsp.get(g) is None]
    if braki:
        raise ValueError(
            f"Niekompletne współczynniki w {zrodlo} – brak grup: "
            + ", ".join(braki)
        )
    ujemne = [g for g in GRUPY_WIEKOWE if wsp[g] < 0]
    if ujemne:
        raise ValueError(
            f"Niepoprawne współczynniki w {zrodlo} (wartości ujemne): "
            + ", ".join(ujemne)
        )


def wczytaj_populacje_csv(sciezka: Path) -> dict:
    """
    Wczytuje dane z pliku CSV w formacie szerokim:
      grupa_wiekowa;2019;2020;2021;2022;2023
      45-49;<liczba>;<liczba>;...
      ...
    Separator ';', kodowanie UTF-8 (BOM akceptowany).
    """
    populacja: dict[int, dict[str, Optional[int]]] = {
        rok: {} for rok in LATA
    }

    with open(sciezka, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, delimiter=';')
        naglowek = next(reader, None)
        if naglowek is None:
            raise ValueError(f"Pusty plik: {sciezka}")

        try:
            lata_w_naglowku = [int(k.strip()) for k in naglowek[1:]]
        except ValueError:
            raise ValueError(
                f"Nagłówek CSV ma niepoprawny format. Oczekiwane kolumny: "
                f"grupa_wiekowa;{';'.join(str(r) for r in LATA)}"
            )

        brakujace = set(LATA) - set(lata_w_naglowku)
        if brakujace:
            raise ValueError(
                f"W pliku {sciezka.name} brak kolumn dla lat: "
                f"{sorted(brakujace)}"
            )

        for wiersz in reader:
            if not wiersz or not wiersz[0].strip():
                continue
            grupa = wiersz[0].strip()
            if grupa not in GRUPY_WIEKOWE:
                continue
            for rok, wartosc in zip(lata_w_naglowku, wiersz[1:]):
                if rok not in LATA:
                    continue
                w = wartosc.strip().replace(' ', '').replace('\xa0', '')
                if not w:
                    continue
                try:
                    populacja[rok][grupa] = int(float(w))
                except ValueError:
                    raise ValueError(
                        f"Niepoprawna wartość liczbowa w CSV: "
                        f"rok={rok}, grupa={grupa}, wartość='{wartosc}'"
                    )

    _waliduj_strukture(populacja, str(sciezka))
    return populacja


def wczytaj_populacje_excel(sciezka: Path) -> dict:
    """
    Wczytuje dane z pliku XLSX w formacie szerokim. Skrypt szuka
    arkusza o nazwie 'populacja'; jeśli nie znajdzie – używa aktywnego.
    Układ identyczny jak w CSV.
    """
    if not _HAS_OPENPYXL:
        raise ImportError(
            "Brak biblioteki openpyxl. Zainstaluj: pip install openpyxl"
        )

    wb = openpyxl.load_workbook(sciezka, data_only=True, read_only=True)
    ws = wb['populacja'] if 'populacja' in wb.sheetnames else wb.active

    wiersze = list(ws.iter_rows(values_only=True))
    if not wiersze:
        raise ValueError(f"Pusty arkusz w pliku: {sciezka}")

    naglowek = wiersze[0]
    try:
        lata_w_naglowku = [int(k) for k in naglowek[1:] if k is not None]
    except (ValueError, TypeError):
        raise ValueError(
            f"Nagłówek w arkuszu ma niepoprawny format. Oczekiwane kolumny: "
            f"grupa_wiekowa; {'; '.join(str(r) for r in LATA)}"
        )

    brakujace = set(LATA) - set(lata_w_naglowku)
    if brakujace:
        raise ValueError(
            f"W pliku {sciezka.name} brak kolumn dla lat: "
            f"{sorted(brakujace)}"
        )

    populacja: dict[int, dict[str, Optional[int]]] = {
        rok: {} for rok in LATA
    }

    for wiersz in wiersze[1:]:
        if not wiersz or wiersz[0] is None:
            continue
        grupa = str(wiersz[0]).strip()
        if grupa not in GRUPY_WIEKOWE:
            continue
        for rok, wartosc in zip(lata_w_naglowku, wiersz[1:]):
            if rok not in LATA or wartosc is None:
                continue
            try:
                populacja[rok][grupa] = int(wartosc)
            except (ValueError, TypeError):
                raise ValueError(
                    f"Niepoprawna wartość liczbowa w XLSX: "
                    f"rok={rok}, grupa={grupa}, wartość='{wartosc}'"
                )

    _waliduj_strukture(populacja, str(sciezka))
    return populacja


def wczytaj_wspolczynniki_csv(sciezka: Path) -> dict:
    """
    Wczytuje współczynniki z pliku CSV w formacie dwukolumnowym:
      grupa_wiekowa;wsp_na_100k
      45-49;8,0
      50-54;35,3
      ...
    Akceptuje zarówno przecinek jak i kropkę jako separator dziesiętny.
    Separator kolumn ';', kodowanie UTF-8 (BOM akceptowany).
    """
    wsp: dict[str, Optional[float]] = {g: None for g in GRUPY_WIEKOWE}

    with open(sciezka, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, delimiter=';')
        naglowek = next(reader, None)
        if naglowek is None or len(naglowek) < 2:
            raise ValueError(
                f"Nagłówek CSV ma niepoprawny format. Oczekiwane kolumny: "
                f"grupa_wiekowa;wsp_na_100k"
            )

        for wiersz in reader:
            if not wiersz or not wiersz[0].strip():
                continue
            grupa = wiersz[0].strip()
            if grupa not in GRUPY_WIEKOWE:
                continue  # nieznana grupa – pomiń bez błędu
            if len(wiersz) < 2 or not wiersz[1].strip():
                continue
            # Akceptuj zarówno przecinek, jak i kropkę jako separator
            surowa = wiersz[1].strip().replace(' ', '').replace('\xa0', '')
            surowa = surowa.replace(',', '.')
            try:
                wsp[grupa] = float(surowa)
            except ValueError:
                raise ValueError(
                    f"Niepoprawna wartość liczbowa w CSV współczynników: "
                    f"grupa={grupa}, wartość='{wiersz[1]}'"
                )

    _waliduj_wspolczynniki(wsp, str(sciezka))
    return wsp


def wczytaj_wspolczynniki_excel(sciezka: Path) -> dict:
    """
    Wczytuje współczynniki z pliku XLSX w formacie dwukolumnowym.
    Skrypt szuka arkusza o nazwie 'wspolczynniki'; jeśli nie znajdzie
    – używa aktywnego. Układ identyczny jak w CSV.
    """
    if not _HAS_OPENPYXL:
        raise ImportError(
            "Brak biblioteki openpyxl. Zainstaluj: pip install openpyxl"
        )

    wb = openpyxl.load_workbook(sciezka, data_only=True, read_only=True)
    ws = wb['wspolczynniki'] if 'wspolczynniki' in wb.sheetnames else wb.active

    wiersze = list(ws.iter_rows(values_only=True))
    if not wiersze or len(wiersze) < 2:
        raise ValueError(
            f"Pusty lub niekompletny arkusz w pliku: {sciezka}"
        )

    wsp: dict[str, Optional[float]] = {g: None for g in GRUPY_WIEKOWE}

    for wiersz in wiersze[1:]:
        if not wiersz or wiersz[0] is None:
            continue
        grupa = str(wiersz[0]).strip()
        if grupa not in GRUPY_WIEKOWE:
            continue
        if len(wiersz) < 2 or wiersz[1] is None:
            continue
        try:
            wartosc = wiersz[1]
            if isinstance(wartosc, str):
                wartosc = wartosc.strip().replace(',', '.')
            wsp[grupa] = float(wartosc)
        except (ValueError, TypeError):
            raise ValueError(
                f"Niepoprawna wartość liczbowa w XLSX współczynników: "
                f"grupa={grupa}, wartość='{wiersz[1]}'"
            )

    _waliduj_wspolczynniki(wsp, str(sciezka))
    return wsp


def wybierz_plik_dialog(
    tytul: str = "Wybierz plik (CSV lub XLSX)"
) -> Optional[Path]:
    """Okienko wyboru pliku (tkinter)."""
    if not _HAS_TK:
        return None
    root = tk.Tk()
    root.withdraw()
    sciezka = filedialog.askopenfilename(
        title=tytul,
        filetypes=[
            ("Pliki CSV", "*.csv"),
            ("Pliki Excel", "*.xlsx *.xls"),
            ("Wszystkie pliki", "*.*"),
        ],
        initialdir=str(KATALOG_SKRYPTU),
    )
    root.destroy()
    return Path(sciezka) if sciezka else None


def znajdz_plik_populacji() -> tuple[Optional[Path], Optional[str]]:
    """Zwraca (ścieżka, typ); typ ∈ {'csv', 'xlsx'}. Dla pliku populacji."""
    sciezka_csv = KATALOG_SKRYPTU / DEFAULT_POP_CSV
    if sciezka_csv.exists():
        return sciezka_csv, 'csv'

    sciezka_xlsx = KATALOG_SKRYPTU / DEFAULT_POP_XLSX
    if sciezka_xlsx.exists():
        return sciezka_xlsx, 'xlsx'

    return None, None


def znajdz_plik_wspolczynnikow() -> tuple[Optional[Path], Optional[str]]:
    """Zwraca (ścieżka, typ); typ ∈ {'csv', 'xlsx'}. Dla pliku współczynników."""
    sciezka_csv = KATALOG_SKRYPTU / DEFAULT_WSP_CSV
    if sciezka_csv.exists():
        return sciezka_csv, 'csv'

    sciezka_xlsx = KATALOG_SKRYPTU / DEFAULT_WSP_XLSX
    if sciezka_xlsx.exists():
        return sciezka_xlsx, 'xlsx'

    return None, None


def wczytaj_populacje() -> dict:
    """
    Ujednolicona ścieżka ładowania populacji:
      1) CSV obok skryptu,
      2) XLSX obok skryptu,
      3) okno dialogowe (jeśli tkinter dostępny),
      4) słownik POPULACJA_PLONSK.
    """
    sciezka, typ = znajdz_plik_populacji()

    if sciezka is None and _HAS_TK:
        print("Nie znaleziono domyślnego pliku populacji obok skryptu.")
        print(f"Oczekiwano: {DEFAULT_POP_CSV} lub {DEFAULT_POP_XLSX}")
        print("Otwieram okno wyboru pliku...")
        sciezka = wybierz_plik_dialog(
            tytul="Wybierz plik z danymi populacji (CSV lub XLSX)"
        )
        if sciezka is not None:
            typ = 'csv' if sciezka.suffix.lower() == '.csv' else 'xlsx'

    if sciezka is not None:
        print(f"Wczytuję populację z: {sciezka}")
        if typ == 'csv':
            return wczytaj_populacje_csv(sciezka)
        return wczytaj_populacje_excel(sciezka)

    print("Brak pliku populacji – używam danych zaszytych w kodzie "
          "(POPULACJA_PLONSK).")
    _waliduj_strukture(POPULACJA_PLONSK, "POPULACJA_PLONSK (kod źródłowy)")
    return POPULACJA_PLONSK


def wczytaj_wspolczynniki() -> dict:
    """
    Ujednolicona ścieżka ładowania współczynników referencyjnych:
      1) CSV obok skryptu,
      2) XLSX obok skryptu,
      3) słownik WSP_MAZOWSZE (wariant awaryjny).

    Uwaga: dla tego pliku NIE otwieramy okna dialogowego – fallback
    na słownik jest bezpieczny (ma domyślne wartości KRN 2023).
    """
    sciezka, typ = znajdz_plik_wspolczynnikow()

    if sciezka is not None:
        print(f"Wczytuję współczynniki z: {sciezka}")
        if typ == 'csv':
            return wczytaj_wspolczynniki_csv(sciezka)
        return wczytaj_wspolczynniki_excel(sciezka)

    print("Brak pliku współczynników – używam wartości zaszytych w kodzie "
          "(WSP_MAZOWSZE, KRN 2023).")
    _waliduj_wspolczynniki(WSP_MAZOWSZE, "WSP_MAZOWSZE (kod źródłowy)")
    return WSP_MAZOWSZE


# =============================================================
# FUNKCJE OBLICZENIOWE
# =============================================================

def oblicz_osobolata(populacja: dict, grupa: str, lata: list[int]) -> int:
    """Osobolata: suma liczebności populacji na 31.12 każdego roku z okna."""
    wartosci = [populacja[rok][grupa] for rok in lata]
    if any(v is None for v in wartosci):
        raise ValueError(
            f"Brak danych populacyjnych dla grupy {grupa} "
            f"w co najmniej jednym z lat {lata}."
        )
    return int(sum(wartosci))


def oblicz_oczekiwane(wsp_na_100k: float, osobolata: int) -> float:
    """Oczekiwana liczba zachorowań: E_i = r_i × L_i / 100 000."""
    return wsp_na_100k * osobolata / 100_000.0


def generuj_wiersze_tabeli(
    populacja: dict,
    wspolczynniki: dict[str, float],
) -> list[dict]:
    """Buduje listę słowników reprezentujących wiersze tabeli."""
    wiersze = []
    for grupa in GRUPY_WIEKOWE:
        wsp = wspolczynniki[grupa]
        ol = oblicz_osobolata(populacja, grupa, LATA)
        oczekiwane = oblicz_oczekiwane(wsp, ol)
        wiersze.append({
            'grupa':      grupa,
            'wsp_maz':    wsp,
            'osobolata':  ol,
            'oczekiwane': oczekiwane,
        })
    return wiersze


# =============================================================
# WYJŚCIE
# =============================================================

def drukuj_tabele_konsola(wiersze: list[dict]) -> None:
    """Wyświetla tabelę w konsoli."""
    print()
    print("=" * 82)
    print("Tabela 2. Obliczenie oczekiwanej liczby zachorowań "
          "na raka prostaty")
    print("         w powiecie płońskim w oknie 2019–2023")
    print("         metodą standaryzacji bezpośredniej.")
    print("=" * 82)
    print(f"{'Grupa':<8} {'Wsp. Mazowsze':>16} "
          f"{'Osobolata Płońsk':>20} {'Oczekiwane':>14}")
    print(f"{'wiek.':<8} {'(na 100 tys.)':>16} "
          f"{'2019–2023':>20} {'zachorowania':>14}")
    print("-" * 82)

    suma_osobolata = 0
    suma_oczekiwane = 0.0
    for w in wiersze:
        ol_str = f"{w['osobolata']:,}".replace(',', ' ')
        e_str = f"{w['oczekiwane']:.2f}".replace('.', ',')
        wsp_str = f"{w['wsp_maz']:.1f}".replace('.', ',')
        print(f"{w['grupa']:<8} {wsp_str:>16} {ol_str:>20} {e_str:>14}")
        suma_osobolata += w['osobolata']
        suma_oczekiwane += w['oczekiwane']

    print("-" * 82)
    ol_str = f"{suma_osobolata:,}".replace(',', ' ')
    e_str = f"{suma_oczekiwane:.2f}".replace('.', ',')
    print(f"{'OGÓŁEM':<8} {'—':>16} {ol_str:>20} {e_str:>14}")
    print("=" * 82)
    srednia_roczna = f"{suma_oczekiwane / len(LATA):.2f}".replace('.', ',')
    print()
    print(f"Suma oczekiwanych zachorowań w okresie 5-letnim: E = {e_str}")
    print(f"Średnia roczna oczekiwanych zachorowań:          E/5 = {srednia_roczna}")
    print()


def zapisz_csv(wiersze: list[dict], sciezka: Path) -> None:
    """Zapisuje tabelę do pliku CSV (UTF-8 z BOM, separator ';')."""
    with open(sciezka, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow([
            'Grupa wiekowa',
            'Wsp. Mazowsze (na 100 tys.)',
            'Osobolata Płońsk 2019–2023',
            'Oczekiwane zachorowania',
        ])
        for w in wiersze:
            writer.writerow([
                w['grupa'],
                f"{w['wsp_maz']:.1f}".replace('.', ','),
                w['osobolata'],
                f"{w['oczekiwane']:.2f}".replace('.', ','),
            ])
        suma_ol = sum(w['osobolata'] for w in wiersze)
        suma_e = sum(w['oczekiwane'] for w in wiersze)
        writer.writerow([
            'OGÓŁEM',
            '—',
            suma_ol,
            f"{suma_e:.2f}".replace('.', ','),
        ])


# =============================================================
# PUNKT WEJŚCIA
# =============================================================

def main() -> None:
    try:
        populacja = wczytaj_populacje()
        wspolczynniki = wczytaj_wspolczynniki()
    except ValueError as e:
        print(f"BŁĄD: {e}")
        print()
        print("Wskazówka (plik populacji): w BDL GUS wybierz tablicę")
        print("  Ludność → Stan i struktura ludności → Ludność wg grup wieku "
              "i płci (powiat)")
        print("  Wymiar: płeć = mężczyźni, jednostka = powiat płoński,")
        print("  lata = 2019, 2020, 2021, 2022, 2023.")
        print()
        print("Wskazówka (plik współczynników): dane KRN z raportu")
        print("  „Nowotwory złośliwe w Polsce”, tablice wg grup wiekowych")
        print("  dla mężczyzn województwa mazowieckiego (na 100 000).")
        sys.exit(1)

    wiersze = generuj_wiersze_tabeli(populacja, wspolczynniki)
    drukuj_tabele_konsola(wiersze)

    sciezka_csv = KATALOG_SKRYPTU / 'tabela2_oczekiwane_zachorowania_plonsk.csv'
    zapisz_csv(wiersze, sciezka_csv)
    print(f"Zapisano tabelę do: {sciezka_csv}")


if __name__ == '__main__':
    main()
