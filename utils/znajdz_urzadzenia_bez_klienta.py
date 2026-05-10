"""
Skrypt identyfikuje urządzenia aktywne (z pliku Untitled),
które NIE są powiązane z żadnym klientem (nie ma ich w plikach not-deleted-devices),
i wypisuje ich numery ICCID na podstawie arkuszy xlsx.

Użycie:
    python znajdz_urzadzenia_bez_klienta.py

Pliki wejściowe (powinny znajdować się w tym samym katalogu co skrypt lub podaj pełne ścieżki):
    - Arkusze_z_ID_SIM_KART_od_LIDA__Karolina_.xlsx
    - not-deleted-devices-from-apa.csv
    - not-deleted-devices-from-atp.csv
    - Untitled_2026-04-13-1322.csv

Plik wyjściowy:
    - urzadzenia_bez_klienta_z_iccid.csv
"""

import pandas as pd
from openpyxl import load_workbook
import os

# ── Ścieżki do plików (zmień jeśli pliki są w innym miejscu) ──────────────────
# XLSX_PATH = "Arkusze_z_ID_SIM_KART_od_LIDA__Karolina_.xlsx"
# APA_PATH  = "not-deleted-devices-from-apa.csv"
# ATP_PATH  = "not-deleted-devices-from-atp.csv"
# ACTIVE_PATH = "Untitled_2026-04-13-1432.csv"
XLSX_PATH   = r"D:\Dokumenty\ZDZ\Lidia\DaneDoMgr\PCancer\Arkusze_z_ID_SIM_KART_od_LIDA__Karolina_.xlsx"
APA_PATH    = r"D:\Dokumenty\ZDZ\Lidia\DaneDoMgr\PCancer\not-deleted-devices-from-apa.csv"
ATP_PATH    = r"D:\Dokumenty\ZDZ\Lidia\DaneDoMgr\PCancer\not-deleted-devices-from-atp.csv"
ACTIVE_PATH = r"D:\Dokumenty\ZDZ\Lidia\DaneDoMgr\PCancer\Untitled_2026-04-13-1322.csv"
OUTPUT_PATH = "urzadzenia_bez_klienta_z_iccid.csv"

# ── Kolumny ID w pliku XLSX które mogą mieć różne nagłówki ───────────────────
# Arkusze używają: 'ID', 'SN', 'SERIAL', 'Snsor ID'
ID_COLUMN_ALIASES  = {"id", "sn", "serial", "snsor id", "sensor id"}
ICCID_COLUMN_ALIASES = {"iccid", "iccid "}

def normalize(name):
    """Normalizuje nazwę kolumny do porównania."""
    return str(name).strip().lower() if name else ""

def find_column(headers, aliases):
    """Zwraca indeks pierwszej kolumny pasującej do jednego z aliasów."""
    for i, h in enumerate(headers):
        if normalize(h) in aliases:
            return i
    return None

# ── 1. Wczytaj ID urządzeń powiązanych z klientami ───────────────────────────
print("Wczytuję pliki not-deleted-devices...")

df_apa = pd.read_csv(APA_PATH, header=0)
df_atp = pd.read_csv(ATP_PATH, header=0)

# Pierwsza kolumna zawiera ID (nagłówek jest pierwszym ID w pliku)
ids_apa = set(df_apa.iloc[:, 0].astype(str).str.strip().str.upper())
ids_apa.add(str(df_apa.columns[0]).strip().upper())  # nagłówek też jest ID

ids_atp = set(df_atp.iloc[:, 0].astype(str).str.strip().str.upper())
ids_atp.add(str(df_atp.columns[0]).strip().upper())

linked_ids = ids_apa | ids_atp
print(f"  Urządzeń powiązanych z klientem: APA={len(ids_apa)}, ATP={len(ids_atp)}, łącznie unikalnych={len(linked_ids)}")

# ── 2. Wczytaj aktywne urządzenia ─────────────────────────────────────────────
print("Wczytuję aktywne urządzenia...")

df_active = pd.read_csv(ACTIVE_PATH, header=0)
active_ids = set(df_active.iloc[:, 0].astype(str).str.strip().str.upper())
active_ids.add(str(df_active.columns[0]).strip().upper())
print(f"  Aktywnych urządzeń: {len(active_ids)}")

# ── 3. Wyznacz urządzenia bez klienta ─────────────────────────────────────────
orphan_ids = active_ids - linked_ids
print(f"  Urządzeń aktywnych BEZ klienta: {len(orphan_ids)}")

# ── 4. Wczytaj mapowanie ID → ICCID z arkuszy xlsx ───────────────────────────
print("Wczytuję mapowanie ID → ICCID z arkusza xlsx...")

# Arkusze do pominięcia (nie zawierają danych urządzeń)
SKIP_SHEETS = {"legenda - tcu 1.2", "aktywne kart sim", "wszystkie"}

id_to_iccid = {}  # ID (uppercase) → ICCID (str)

wb = load_workbook(XLSX_PATH, read_only=True)
for sheet_name in wb.sheetnames:
    if normalize(sheet_name) in SKIP_SHEETS:
        continue

    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        continue

    headers = rows[0]
    id_col   = find_column(headers, ID_COLUMN_ALIASES)
    iccid_col = find_column(headers, ICCID_COLUMN_ALIASES)

    if id_col is None or iccid_col is None:
        print(f"  UWAGA: Arkusz '{sheet_name}' – nie znaleziono kolumn ID/ICCID "
              f"(nagłówki: {[h for h in headers if h]}), pomijam.")
        continue

    for row in rows[1:]:
        dev_id = row[id_col]
        iccid  = row[iccid_col]
        if dev_id is None:
            continue
        dev_id_str = str(dev_id).strip().upper()
        iccid_str  = str(iccid).strip() if iccid is not None else ""

        # Konwersja ICCID z notacji naukowej jeśli to liczba float
        if iccid_str and "E+" in iccid_str.upper():
            try:
                iccid_str = str(int(float(iccid_str)))
            except ValueError:
                pass

        if dev_id_str and dev_id_str not in id_to_iccid:
            id_to_iccid[dev_id_str] = iccid_str

wb.close()
print(f"  Załadowano mapowań ID→ICCID: {len(id_to_iccid)}")

# ── 5. Połącz wyniki ───────────────────────────────────────────────────────────
print("Generuję wynik...")

results = []
for dev_id in sorted(orphan_ids):
    iccid = id_to_iccid.get(dev_id, "")
    results.append({
        "Device_ID": dev_id,
        "ICCID": iccid,
        "ICCID_znalezione": "TAK" if iccid else "NIE"
    })

df_result = pd.DataFrame(results)

# Sortuj: najpierw te z ICCID, potem bez
df_result = df_result.sort_values(["ICCID_znalezione", "Device_ID"], ascending=[False, True])

df_result.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

# ── 6. Podsumowanie ───────────────────────────────────────────────────────────
total       = len(df_result)
with_iccid  = df_result["ICCID_znalezione"].eq("TAK").sum()
without_iccid = total - with_iccid

print("\n" + "="*55)
print("PODSUMOWANIE")
print("="*55)
print(f"  Aktywnych urządzeń razem:          {len(active_ids)}")
print(f"  Powiązanych z klientem:            {len(linked_ids & active_ids)}")
print(f"  BEZ klienta (wynik):               {total}")
print(f"    - z odnalezionym ICCID:          {with_iccid}")
print(f"    - bez ICCID w arkuszu:           {without_iccid}")
print(f"\nWynik zapisany do: {os.path.abspath(OUTPUT_PATH)}")
print("="*55)
