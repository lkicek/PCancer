"""
Skrypt zabezpieczający plik PDF hasłem.

Użycie:
    python pdf_password_protect.py
    python pdf_password_protect.py sciezka/do/pliku.pdf
    python pdf_password_protect.py wejscie.pdf wyjscie.pdf

Jeżeli nie podano argumentów, skrypt poprosi o wybranie pliku przez okno dialogowe.
Hasło wprowadzane jest w okno dialogowe w trakcie wykonywania programu.
"""

import sys
import os
import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox
from pypdf import PdfReader, PdfWriter


def wybierz_plik_wejsciowy() -> str | None:
    """Otwiera okno dialogowe do wyboru pliku PDF."""
    sciezka = filedialog.askopenfilename(
        title="Wybierz plik PDF do zabezpieczenia",
        filetypes=[("Pliki PDF", "*.pdf"), ("Wszystkie pliki", "*.*")],
    )
    return sciezka or None


def pobierz_haslo(root: tk.Tk) -> str | None:
    """
    Pobiera hasło od użytkownika w dwóch krokach (hasło + potwierdzenie).
    Zwraca hasło lub None, jeśli użytkownik anulował / hasła nie pasują.
    """
    while True:
        haslo = simpledialog.askstring(
            title="Hasło PDF",
            prompt="Wprowadź hasło do zaszyfrowania pliku PDF:",
            show="*",
            parent=root,
        )
        if haslo is None:  # użytkownik kliknął "Anuluj"
            return None
        if not haslo:
            messagebox.showwarning("Uwaga", "Hasło nie może być puste. Spróbuj ponownie.")
            continue

        potwierdzenie = simpledialog.askstring(
            title="Potwierdź hasło",
            prompt="Wprowadź hasło ponownie, aby potwierdzić:",
            show="*",
            parent=root,
        )
        if potwierdzenie is None:
            return None

        if haslo != potwierdzenie:
            messagebox.showerror("Błąd", "Hasła nie są identyczne. Spróbuj ponownie.")
            continue

        return haslo


def zabezpiecz_pdf(plik_wejsciowy: str, plik_wyjsciowy: str, haslo: str) -> None:
    """Zabezpiecza plik PDF hasłem za pomocą pypdf."""
    reader = PdfReader(plik_wejsciowy)

    if reader.is_encrypted:
        raise ValueError("Ten plik PDF jest już zaszyfrowany.")

    writer = PdfWriter()
    for strona in reader.pages:
        writer.add_page(strona)

    # Kopiujemy metadane, jeśli istnieją
    if reader.metadata is not None:
        writer.add_metadata(reader.metadata)

    # Szyfrowanie AES-256 (algorithm="AES-256") — najbezpieczniejsza opcja w pypdf
    writer.encrypt(user_password=haslo, owner_password=haslo, algorithm="AES-256")

    with open(plik_wyjsciowy, "wb") as f:
        writer.write(f)


def main() -> int:
    root = tk.Tk()
    root.withdraw()  # ukrywamy główne okno, używamy tylko dialogów

    # --- Argumenty wiersza poleceń ---
    args = sys.argv[1:]
    plik_wejsciowy: str | None = None
    plik_wyjsciowy: str | None = None

    if len(args) >= 1:
        plik_wejsciowy = args[0]
    if len(args) >= 2:
        plik_wyjsciowy = args[1]

    # --- Wybór pliku wejściowego ---
    if plik_wejsciowy is None:
        plik_wejsciowy = wybierz_plik_wejsciowy()
        if plik_wejsciowy is None:
            messagebox.showinfo("Anulowano", "Nie wybrano pliku. Kończę działanie.")
            return 0

    if not os.path.isfile(plik_wejsciowy):
        messagebox.showerror("Błąd", f"Plik nie istnieje:\n{plik_wejsciowy}")
        return 1

    # --- Plik wyjściowy ---
    if plik_wyjsciowy is None:
        baza, rozszerzenie = os.path.splitext(plik_wejsciowy)
        plik_wyjsciowy = f"{baza}_zabezpieczony{rozszerzenie or '.pdf'}"

    # --- Hasło ---
    haslo = pobierz_haslo(root)
    if haslo is None:
        messagebox.showinfo("Anulowano", "Anulowano wprowadzanie hasła. Kończę działanie.")
        return 0

    # --- Szyfrowanie ---
    try:
        zabezpiecz_pdf(plik_wejsciowy, plik_wyjsciowy, haslo)
    except Exception as e:
        messagebox.showerror("Błąd", f"Nie udało się zabezpieczyć pliku:\n{e}")
        return 1

    messagebox.showinfo(
        "Sukces",
        f"Plik został zabezpieczony hasłem.\n\n"
        f"Plik wyjściowy:\n{plik_wyjsciowy}",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
