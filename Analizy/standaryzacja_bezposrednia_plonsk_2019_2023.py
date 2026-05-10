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

Uwagi metodologiczne:
  - Dolną granicę wieku ustalono na 45 lat (zgodnie z EAU Guidelines).
  - Wartość E interpretuje się jako oczekiwaną sumę zachorowań w okresie
    5-letnim. Dla porównania z roczną obserwowaną liczbą przypadków (n=80
    w 2023 r. wg KRN) właściwe jest E/5.
  - W razie rozbieżności liczebności M45+ między kolejnymi eksportami BDL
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
    import openpyxl  # do ewentualnego wczytywania eksportów BDL GUS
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


# -------------------------------------------------------------
# Współczynniki zachorowalności – mężczyźni województwa mazowieckiego
# (na 100 000 mężczyzn, rok 2023). Populacja referencyjna (standardowa).
# Źródło: KRN, Nowotwory złośliwe w Polsce w 2023 r.
#
# UWAGA: Jeżeli dysponujesz średnimi 5-letnimi (2019–2023) z KRN,
# zastąp tymi wartościami – jest to metodologicznie bardziej spójne
# z 5-letnim oknem osobolat. Dla pojedynczego roku kalibracji (2023)
# przyjęcie tych współczynników jest akceptowalnym uproszczeniem.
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
# Źródło: BDL GUS (stan na 31.12 każdego roku).
#
# !!! UZUPEŁNIĆ DANYMI Z BDL GUS !!!
# Poniższa struktura zawiera wartości None jako placeholder.
# Przed uruchomieniem obliczeń:
#   - wpisz rzeczywiste liczebności z eksportu BDL GUS, albo
#   - skorzystaj z funkcji wczytaj_populacje_excel() dostosowanej
#     do układu konkretnego pliku Excel.
# -------------------------------------------------------------
POPULACJA_PLONSK: dict[int, dict[str, Optional[int]]] = {
    2019: {g: None for g in GRUPY_WIEKOWE},
    2020: {g: None for g in GRUPY_WIEKOWE},
    2021: {g: None for g in GRUPY_WIEKOWE},
    2022: {g: None for g in GRUPY_WIEKOWE},
    2023: {g: None for g in GRUPY_WIEKOWE},
}


# =============================================================
# FUNKCJE OBLICZENIOWE
# =============================================================

def oblicz_osobolata(populacja: dict, grupa: str, lata: list[int]) -> int:
    """
    Osobolata (person-years) dla grupy wiekowej w zadanym oknie.
    Definicja: suma liczebności populacji w i-tej grupie wiekowej
    na 31.12 każdego roku z okna.
    """
    wartosci = [populacja[rok][grupa] for rok in lata]
    if any(v is None for v in wartosci):
        raise ValueError(
            f"Brak danych populacyjnych dla grupy {grupa} "
            f"w co najmniej jednym z lat {lata}."
        )
    return int(sum(wartosci))


def oblicz_oczekiwane(wsp_na_100k: float, osobolata: int) -> float:
    """
    Oczekiwana liczba zachorowań w grupie wiekowej:
        E_i = r_i × L_i / 100 000
    """
    return wsp_na_100k * osobolata / 100_000.0


def generuj_wiersze_tabeli(
    populacja: dict,
    wspolczynniki: dict[str, float],
) -> list[dict]:
    """
    Buduje listę słowników reprezentujących wiersze tabeli:
        {grupa, wsp_maz, osobolata, oczekiwane}
    Zachowana jest kolejność grup wiekowych z listy GRUPY_WIEKOWE.
    """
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
# WEJŚCIE / WYJŚCIE
# =============================================================

def wybierz_plik_excel_dialog() -> Optional[Path]:
    """
    Okienko wyboru pliku Excel (tkinter). Zwraca None, jeśli
    tkinter niedostępny lub użytkownik anulował wybór.
    """
    if not _HAS_TK:
        return None
    root = tk.Tk()
    root.withdraw()
    sciezka = filedialog.askopenfilename(
        title="Wybierz plik Excel z danymi BDL GUS (mężczyźni, grupy 5-letnie)",
        filetypes=[("Pliki Excel", "*.xlsx *.xls"),
                   ("Wszystkie pliki", "*.*")],
        initialdir=str(KATALOG_SKRYPTU),
    )
    root.destroy()
    return Path(sciezka) if sciezka else None


def wczytaj_populacje_excel(sciezka_pliku: Path) -> dict:
    """
    Wczytuje dane populacji z pliku Excel BDL GUS.

    Funkcja wymaga dostosowania do konkretnego układu eksportu
    (numer arkusza, wiersz nagłówka, układ kolumn wiek × rok).
    Poniższa implementacja to szkielet – użytkownik powinien
    uzupełnić parser pod swój plik.
    """
    if not _HAS_OPENPYXL:
        raise ImportError(
            "Brak biblioteki openpyxl. Zainstaluj: pip install openpyxl"
        )

    wb = openpyxl.load_workbook(sciezka_pliku, data_only=True)
    ws = wb.active  # lub wb['NazwaArkusza']

    # TODO: dostosuj zakres komórek i logikę parsowania do układu
    # konkretnego eksportu BDL GUS (ostatnio pobieranego pliku).
    # Wynikowy słownik musi mieć strukturę taką samą jak POPULACJA_PLONSK.

    raise NotImplementedError(
        "Funkcja wczytaj_populacje_excel() wymaga dostosowania parsera "
        "pod układ konkretnego pliku BDL GUS. Alternatywnie uzupełnij "
        "wartości bezpośrednio w słowniku POPULACJA_PLONSK."
    )


def drukuj_tabele_konsola(wiersze: list[dict]) -> None:
    """Wyświetla tabelę w konsoli w układzie zbliżonym do tabeli w pracy."""
    naglowek_1 = ("Tabela 2. Obliczenie oczekiwanej liczby zachorowań "
                  "na raka prostaty")
    naglowek_2 = "         w powiecie płońskim w oknie 2019–2023"
    naglowek_3 = "         metodą standaryzacji bezpośredniej."

    print()
    print("=" * 82)
    print(naglowek_1)
    print(naglowek_2)
    print(naglowek_3)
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
    """
    Zapisuje tabelę do pliku CSV. Format: separator ';',
    przecinek dziesiętny, kodowanie UTF-8 z BOM – dla poprawnego
    otwarcia w polskiej lokalizacji Microsoft Excel.
    """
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
        # Wiersz zbiorczy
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
    # Wariant A (domyślny): użyj danych wpisanych w POPULACJA_PLONSK.
    # Wariant B: odkomentuj poniżej, aby interaktywnie wczytać z Excela.
    #
    # sciezka = wybierz_plik_excel_dialog()
    # if sciezka is not None:
    #     populacja = wczytaj_populacje_excel(sciezka)
    # else:
    #     populacja = POPULACJA_PLONSK

    populacja = POPULACJA_PLONSK

    # Walidacja kompletności danych wejściowych.
    braki = []
    for rok in LATA:
        for grupa in GRUPY_WIEKOWE:
            if populacja.get(rok, {}).get(grupa) is None:
                braki.append(f"  • rok {rok}, grupa {grupa}")
    if braki:
        print("BŁĄD: Niekompletne dane populacyjne (POPULACJA_PLONSK).")
        print("Uzupełnij następujące pozycje wartościami z BDL GUS:")
        print("\n".join(braki))
        print()
        print("Wskazówka: w BDL GUS wybierz tablicę:")
        print("  Ludność → Stan i struktura ludności → Ludność wg grup wieku "
              "i płci (powiat)")
        print("  Wymiar: płeć = mężczyźni, jednostka = powiat płoński,")
        print("  lata = 2019, 2020, 2021, 2022, 2023.")
        sys.exit(1)

    # Obliczenia + prezentacja.
    wiersze = generuj_wiersze_tabeli(populacja, WSP_MAZOWSZE)
    drukuj_tabele_konsola(wiersze)

    # Zapis do pliku CSV obok skryptu.
    sciezka_csv = KATALOG_SKRYPTU / 'tabela2_oczekiwane_zachorowania_plonsk.csv'
    zapisz_csv(wiersze, sciezka_csv)
    print(f"Zapisano tabelę do: {sciezka_csv}")


if __name__ == '__main__':
    main()
