import requests

BASE = "https://api.nfz.gov.pl/app-itl-api"

def get_urology_queues(locality="Płońsk", case_type=1):
    params = {
        "page": 1,
        "limit": 25,
        "format": "json",
        "case": case_type,       # 1 = stabilny, 2 = pilny
        "province": "07",        # mazowieckie
        "benefit": "ŚWIADCZENIA Z ZAKRESU UROLOGII",
        "locality": locality,
    }
    r = requests.get(f"{BASE}/queues", params=params)
    r.raise_for_status()
    data = r.json()

    print(f"Znaleziono rekordów: {data['meta']['count']}")
    for item in data["data"]:
        a = item["attributes"]
        stat = a.get("statistics") or {}
        pd   = stat.get("provider-data") or {}   # ← or {} chroni przed None
        cd   = stat.get("computed-data") or {}   # ← to był powód błędu

        print({
            "provider":     a.get("provider"),
            "locality":     a.get("locality"),
            "address":      a.get("address"),
            "phone":        a.get("phone"),
            "teryt-place":  a.get("teryt-place"),
            "termin":       (a.get("dates") or {}).get("due", {}).get("date"),
            "oczekujący":   pd.get("awaiting"),
            "avg_dni_prov": pd.get("average-period"),  # dane od świadczeniodawcy
            "avg_dni_nfz":  cd.get("average-period"),  # dane obliczone przez NFZ
        })

    return data

def get_all_province_queues(province="07", benefit="ŚWIADCZENIA Z ZAKRESU UROLOGII", case_type=1):
    """Pobiera wszystkie rekordy z województwa (wszystkie strony)."""
    all_results = []
    page = 1

    while True:
        r = requests.get(f"{BASE}/queues", params={
            "page": page,
            "limit": 25,
            "format": "json",
            "case": case_type,
            "province": province,
            "benefit": benefit,
        })
        r.raise_for_status()
        data = r.json()

        total = data["meta"]["count"]
        all_results.extend(data["data"])
        print(f"  Pobieranie: strona {page} — łącznie {len(all_results)}/{total}")

        if len(all_results) >= total or not data["links"].get("next"):
            break
        page += 1

    return all_results


def calculate_avg_waiting(province="07", benefit="ŚWIADCZENIA Z ZAKRESU UROLOGII", case_type=1):
    """
    Wylicza średnią liczbę dni oczekiwania w województwie:
      - wg danych od świadczeniodawców (provider-data)
      - wg danych obliczonych przez NFZ (computed-data)
    Ignoruje rekordy z brakującymi danymi (None).
    """
    print(f"\nPobieram wszystkie rekordy dla: '{benefit}' | province={province} | case={case_type}")
    results = get_all_province_queues(province, benefit, case_type)

    days_provider = []
    days_nfz      = []

    for item in results:
        a    = item["attributes"]
        stat = a.get("statistics") or {}
        pd   = stat.get("provider-data") or {}
        cd   = stat.get("computed-data") or {}

        val_prov = pd.get("average-period")
        val_nfz  = cd.get("average-period")

        if val_prov is not None:
            days_provider.append(val_prov)
        if val_nfz is not None:
            days_nfz.append(val_nfz)

    def stats(values):
        if not values:
            return {"średnia": None, "min": None, "max": None, "próbek": 0}
        return {
            "średnia": round(sum(values) / len(values), 1),
            "min":     min(values),
            "max":     max(values),
            "próbek":  len(values),   # ile placówek dostarczyło dane
        }

    total = len(results)
    print(f"\n{'='*55}")
    print(f"Świadczenie : {benefit}")
    print(f"Województwo : {province}  |  Tryb: {'stabilny' if case_type == 1 else 'pilny'}")
    print(f"Placówek łącznie        : {total}")
    print(f"{'='*55}")

    s_prov = stats(days_provider)
    s_nfz  = stats(days_nfz)

    print(f"\n📋 Dane od świadczeniodawców (provider-data):")
    print(f"   Placówki z danymi : {s_prov['próbek']}/{total}")
    print(f"   Średnia           : {s_prov['średnia']} dni")
    print(f"   Min / Max         : {s_prov['min']} / {s_prov['max']} dni")

    print(f"\n🏥 Dane obliczone przez NFZ (computed-data):")
    print(f"   Placówki z danymi : {s_nfz['próbek']}/{total}")
    print(f"   Średnia           : {s_nfz['średnia']} dni")
    print(f"   Min / Max         : {s_nfz['min']} / {s_nfz['max']} dni")

    print(f"\n⚠️  Placówki bez danych provider : {total - s_prov['próbek']}")
    print(f"⚠️  Placówki bez danych NFZ      : {total - s_nfz['próbek']}")
    print(f"{'='*55}\n")

    return {
        "total":         total,
        "provider_data": s_prov,
        "nfz_data":      s_nfz,
    }


def get_queue_dates_info(benefit="", province="07",
                         case_type=1, locality=None):
    """
    Pobiera informacje dotyczące dat dla kolejek NFZ:
      - dates.due.date                    → pierwszy wolny termin
      - dates.due.date-situation-as-at    → na kiedy informacja była aktualna
      - statistics.provider-data.update   → miesiąc raportowania przez świadczeniodawcę
      - statistics.computed-data.update   → miesiąc obliczeń NFZ
      - meta.date-modified                → ostatnia aktualizacja całego zasobu
    """
    params = {
        "page":     1,
        "limit":    25,
        "format":   "json",
        "case":     case_type,
        "province": province,
        "benefit":  benefit,
    }
    if locality:
        params["locality"] = locality

    all_results = []
    page = 1

    while True:
        params["page"] = page
        r = requests.get(f"{BASE}/queues", params=params)
        r.raise_for_status()
        data = r.json()

        # meta.date-modified — dotyczy całego zasobu, wystarczy pobrać raz
        meta_date_modified = data.get("meta", {}).get("date-modified")
        total = data["meta"]["count"]

        all_results.extend(data["data"])

        if len(all_results) >= total or not data["links"].get("next"):
            break
        page += 1

    # Buduj listę wyników z samymi polami dat
    results = []
    for item in all_results:
        a    = item["attributes"]
        stat = a.get("statistics") or {}
        pd   = stat.get("provider-data") or {}
        cd   = stat.get("computed-data") or {}
        due  = (a.get("dates") or {}).get("due") or {}

        results.append({
            # Identyfikacja placówki
            "provider":                      a.get("provider"),
            "locality":                      a.get("locality"),
            "address":                       a.get("address"),

            # Daty — główny cel funkcji
            "dates.due.date":                due.get("date"),
            "dates.due.date-situation-as-at": due.get("date-situation-as-at"),
            "statistics.provider-data.update": pd.get("update"),
            "statistics.computed-data.update": cd.get("update"),
            "meta.date-modified":            meta_date_modified,
        })

    # Wydruk
    print(f"\n{'='*65}")
    print(f"Świadczenie  : {benefit}")
    print(f"Województwo  : {province}  |  Tryb: {'stabilny' if case_type == 1 else 'pilny'}")
    if locality:
        print(f"Miejscowość  : {locality}")
    print(f"Znaleziono   : {len(results)} rekordów")
    print(f"{'='*65}")

    for i, row in enumerate(results, 1):
        print(f"\n[{i}] {row['provider']}")
        print(f"     Adres                              : {row['locality']}, {row['address']}")
        print(f"     dates.due.date                    : {row['dates.due.date']}")
        print(f"     dates.due.date-situation-as-at    : {row['dates.due.date-situation-as-at']}")
        print(f"     statistics.provider-data.update   : {row['statistics.provider-data.update']}")
        print(f"     statistics.computed-data.update   : {row['statistics.computed-data.update']}")
        print(f"     meta.date-modified                : {row['meta.date-modified']}")

    print(f"\n{'='*65}\n")
    return results


# --- Użycie ---

# Dla konkretnej miejscowości
get_queue_dates_info(
    benefit="ŚWIADCZENIA Z ZAKRESU UROLOGII",
    province="07",
    case_type=1,
    locality="Płońsk"
)

# Dla całego województwa mazowieckiego
#  get_queue_dates_info(
#     benefit="ŚWIADCZENIA Z ZAKRESU UROLOGII",
#     province="07",
#     case_type=1,
# )


# --- Uruchomienie ---

# Konkretna miejscowość
get_urology_queues(locality="Płońsk", case_type=1)

# Statystyki dla całego województwa mazowieckiego
calculate_avg_waiting(province="07", benefit="ŚWIADCZENIA Z ZAKRESU UROLOGII", case_type=1)