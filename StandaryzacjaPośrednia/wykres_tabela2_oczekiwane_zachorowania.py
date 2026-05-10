# -*- coding: utf-8 -*-
"""
wykres_tabela2_oczekiwane_zachorowania.py
==========================================
Generuje wykres ilustrujący dekompozycję oczekiwanej liczby zachorowań
na raka prostaty w powiecie płońskim w oknie 2019–2023 metodą
standaryzacji bezpośredniej.

Wykres przedstawia trzy komponenty wzoru E_i = r_i × L_i / 100 000:
  - r_i : współczynnik zachorowalności (mężczyźni Mazowsza, KRN)
  - L_i : osobolata mężczyzn powiatu płońskiego 2019–2023
  - E_i : oczekiwana liczba zachorowań w grupie wiekowej

Wejście:  tabela2_oczekiwane_zachorowania_plonsk.csv
          (plik wynikowy skryptu standaryzacja_bezposrednia_plonsk_2019_2023.py)
Wyjście:  tabela2_wykres.png

Uruchomienie:
    python wykres_tabela2_oczekiwane_zachorowania.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


KATALOG_SKRYPTU = Path(__file__).resolve().parent
PLIK_WEJSCIOWY = KATALOG_SKRYPTU / 'tabela2_oczekiwane_zachorowania_plonsk.csv'
PLIK_WYJSCIOWY = KATALOG_SKRYPTU / 'tabela2_wykres.png'


def parse_pl_number(s: str) -> float:
    """Parsuje liczbę z polskiej notacji (przecinek dziesiętny, tysiące rozdzielone spacjami)."""
    return float(s.strip().replace(' ', '').replace('\xa0', '').replace(',', '.'))


def wczytaj_dane(sciezka: Path) -> dict:
    """Wczytuje wynik analizy z CSV wygenerowanego przez skrypt standaryzacji."""
    dane: dict[str, list] = {
        'grupa': [], 'wsp': [], 'osobolata': [], 'oczekiwane': [],
    }
    with open(sciezka, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, delimiter=';')
        next(reader)  # nagłówek
        for wiersz in reader:
            if not wiersz or wiersz[0].strip().upper() == 'OGÓŁEM':
                continue
            dane['grupa'].append(wiersz[0].strip())
            dane['wsp'].append(parse_pl_number(wiersz[1]))
            dane['osobolata'].append(int(wiersz[2]))
            dane['oczekiwane'].append(parse_pl_number(wiersz[3]))
    return dane


def fmt_pl(wartosc: float, miejsca: int = 2) -> str:
    """Formatuje liczbę w polskiej notacji (przecinek dziesiętny)."""
    return f"{wartosc:.{miejsca}f}".replace('.', ',')


def fmt_pl_int(wartosc: int) -> str:
    """Formatuje liczbę całkowitą z separatorem tysięcy."""
    return f"{wartosc:,}".replace(',', '\u202f')


def rysuj_wykres(dane: dict, sciezka_wyj: Path) -> None:
    """Rysuje wykres trójpanelowy."""
    grupy = dane['grupa']
    wsp = np.array(dane['wsp'])
    osobolata = np.array(dane['osobolata'])
    oczekiwane = np.array(dane['oczekiwane'])
    suma_e = oczekiwane.sum()
    cum_pct = np.cumsum(oczekiwane) / suma_e * 100

    x = np.arange(len(grupy))

    fig = plt.figure(figsize=(13, 9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.15], hspace=0.45, wspace=0.25)

    # --- Panel 1: Współczynniki zachorowalności (Mazowsze) ---
    ax1 = fig.add_subplot(gs[0, 0])
    bars1 = ax1.bar(x, wsp, color='#5B7FB9', edgecolor='black', linewidth=0.4)
    ax1.set_title('Współczynniki zachorowalności – Mazowsze',
                  fontsize=11, fontweight='bold')
    ax1.set_xlabel('Grupa wiekowa')
    ax1.set_ylabel('Wsp. surowy na 100 tys. mężczyzn')
    ax1.set_xticks(x)
    ax1.set_xticklabels(grupy, rotation=45, ha='right')
    ax1.grid(axis='y', linestyle='--', alpha=0.4)
    ax1.set_ylim(0, max(wsp) * 1.15)
    for bar, w in zip(bars1, wsp):
        ax1.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + max(wsp) * 0.02,
                 fmt_pl(w, 1),
                 ha='center', fontsize=8)

    # --- Panel 2: Osobolata Płońsk ---
    ax2 = fig.add_subplot(gs[0, 1])
    bars2 = ax2.bar(x, osobolata, color='#7FB97F', edgecolor='black', linewidth=0.4)
    ax2.set_title('Osobolata mężczyzn – powiat płoński (2019–2023)',
                  fontsize=11, fontweight='bold')
    ax2.set_xlabel('Grupa wiekowa')
    ax2.set_ylabel('Liczba osobolat (osoby × lata)')
    ax2.set_xticks(x)
    ax2.set_xticklabels(grupy, rotation=45, ha='right')
    ax2.grid(axis='y', linestyle='--', alpha=0.4)
    ax2.set_ylim(0, max(osobolata) * 1.18)
    for bar, l in zip(bars2, osobolata):
        ax2.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + max(osobolata) * 0.02,
                 fmt_pl_int(int(l)),
                 ha='center', fontsize=8)

    # --- Panel 3: Oczekiwane zachorowania (z linią skumulowaną) ---
    ax3 = fig.add_subplot(gs[1, :])
    bars3 = ax3.bar(x, oczekiwane, color='#D97A4D', edgecolor='black',
                    linewidth=0.4, label='Oczekiwane zachorowania $E_i$')
    ax3.set_title(
        f'Oczekiwane zachorowania w okresie 2019–2023  '
        f'(E = {fmt_pl(suma_e, 2)}  |  E/5 = {fmt_pl(suma_e / 5, 2)} rocznie)',
        fontsize=11, fontweight='bold')
    ax3.set_xlabel('Grupa wiekowa')
    ax3.set_ylabel('Liczba oczekiwanych zachorowań')
    ax3.set_xticks(x)
    ax3.set_xticklabels(grupy)
    ax3.grid(axis='y', linestyle='--', alpha=0.4)
    ax3.set_ylim(0, max(oczekiwane) * 1.20)
    for bar, e in zip(bars3, oczekiwane):
        ax3.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + max(oczekiwane) * 0.02,
                 fmt_pl(e, 2),
                 ha='center', fontsize=9)

    # Linia skumulowanego udziału na osi pomocniczej
    ax3b = ax3.twinx()
    ax3b.plot(x, cum_pct, color='#3A3A3A', marker='o', linewidth=1.8,
              label='Skumulowany udział % w E')
    ax3b.set_ylabel('Skumulowany udział (%)')
    ax3b.set_ylim(0, 105)
    ax3b.set_yticks(np.arange(0, 101, 25))
    for xi, val in zip(x, cum_pct):
        ax3b.text(xi, val + 3, f'{val:.0f}%',
                  ha='center', fontsize=8, color='#3A3A3A')

    # Wspólna legenda dla obu osi panelu 3
    lin1, lab1 = ax3.get_legend_handles_labels()
    lin2, lab2 = ax3b.get_legend_handles_labels()
    ax3.legend(lin1 + lin2, lab1 + lab2,
               loc='upper left', fontsize=9, framealpha=0.95)

    fig.suptitle(
        'Dekompozycja oczekiwanej liczby zachorowań na raka prostaty\n'
        'metodą standaryzacji pośredniej – powiat płoński, 2019–2023',
        fontsize=13, fontweight='bold', y=0.995)

    fig.text(0.5, 0.005,
             ' ',
             ha='center', fontsize=8, style='italic', color='#555555')

    plt.savefig(sciezka_wyj, dpi=150, bbox_inches='tight')
    print(f"Zapisano wykres: {sciezka_wyj}")


def main() -> None:
    if not PLIK_WEJSCIOWY.exists():
        print(f"BŁĄD: nie znaleziono pliku wejściowego:")
        print(f"  {PLIK_WEJSCIOWY}")
        print()
        print("Najpierw uruchom skrypt:")
        print("  python standaryzacja_bezposrednia_plonsk_2019_2023.py")
        print("który wygeneruje plik wejściowy dla tego wykresu.")
        sys.exit(1)

    dane = wczytaj_dane(PLIK_WEJSCIOWY)
    rysuj_wykres(dane, PLIK_WYJSCIOWY)
    plt.show()


if __name__ == '__main__':
    main()
