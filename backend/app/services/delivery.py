"""Expected delivery dates inside Türkiye.

Simple, explainable model (good enough for a prototype, easy to tune):

1. Every province (il) belongs to a delivery ZONE, by distance from our warehouse in İstanbul.
   The zone gives the courier time in working days (min, max).
2. The ORDER TYPE adds time before the parcel leaves the warehouse:
     normal        -> nothing extra
     prescription  -> 1 working day for the pharmacist review (only while not yet approved)
     import        -> 10 to 20 working days to bring a rare/foreign medicine from the supplier
3. Orders confirmed after 15:00 (Türkiye time) leave the next working day.
4. Working days are Monday to Saturday (Turkish couriers deliver on Saturdays);
   Sundays and official public holidays are skipped.
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

# Türkiye has used UTC+3 all year round since 2016 (no daylight saving).
# A fixed offset avoids needing the "tzdata" package on Windows.
TR_TZ = timezone(timedelta(hours=3), "TRT")
CUTOFF = time(15, 0)  # orders confirmed after this leave the next working day

ORDER_TYPES = ("normal", "prescription", "import")

# ---- provinces and zones -----------------------------------------------------
ZONE_DAYS: dict[int, tuple[int, int]] = {
    1: (1, 1),  # İstanbul: next working day
    2: (1, 2),  # nearby big cities and Marmara
    3: (2, 3),  # most of Anatolia, Aegean, Mediterranean, western/central Black Sea
    4: (3, 5),  # eastern Black Sea, Eastern and South-eastern Anatolia
}
ZONE_LABEL = {1: "İstanbul", 2: "Near (Marmara and big cities)", 3: "Standard", 4: "Far (East and South-east)"}

_ZONE_2 = ["Balıkesir", "Bilecik", "Bursa", "Çanakkale", "Edirne", "Kırklareli", "Kocaeli", "Sakarya",
           "Tekirdağ", "Yalova", "Ankara", "İzmir", "Eskişehir", "Bolu", "Düzce", "Zonguldak", "Manisa"]
_ZONE_3 = ["Afyonkarahisar", "Aydın", "Denizli", "Kütahya", "Muğla", "Uşak",
           "Adana", "Antalya", "Burdur", "Hatay", "Isparta", "Kahramanmaraş", "Mersin", "Osmaniye",
           "Aksaray", "Çankırı", "Karaman", "Kayseri", "Kırıkkale", "Kırşehir", "Konya", "Nevşehir", "Niğde",
           "Sivas", "Yozgat",
           "Amasya", "Bartın", "Çorum", "Karabük", "Kastamonu", "Ordu", "Samsun", "Sinop", "Tokat",
           "Gaziantep", "Kilis", "Malatya"]
_ZONE_4 = ["Artvin", "Bayburt", "Giresun", "Gümüşhane", "Rize", "Trabzon",
           "Ağrı", "Ardahan", "Bingöl", "Bitlis", "Elazığ", "Erzincan", "Erzurum", "Hakkari", "Iğdır", "Kars",
           "Muş", "Tunceli", "Van",
           "Adıyaman", "Batman", "Diyarbakır", "Mardin", "Siirt", "Şanlıurfa", "Şırnak"]

PROVINCE_ZONE: dict[str, int] = {"İstanbul": 1}
PROVINCE_ZONE.update({p: 2 for p in _ZONE_2})
PROVINCE_ZONE.update({p: 3 for p in _ZONE_3})
PROVINCE_ZONE.update({p: 4 for p in _ZONE_4})
assert len(PROVINCE_ZONE) == 81, "Türkiye has 81 provinces"

# Sorted the Turkish way is not needed for a dropdown; plain sort is fine.
PROVINCES: list[str] = sorted(PROVINCE_ZONE, key=lambda p: p.replace("İ", "I").replace("Ç", "C")
                              .replace("Ş", "S").replace("Ğ", "G").replace("Ü", "U").replace("Ö", "O"))


def _key(name: str) -> str:
    """Normalise a city name so 'istanbul', 'ISTANBUL' and 'İstanbul' all match."""
    table = str.maketrans("İIıÇçŞşĞğÜüÖö", "iiiccssgguuoo")
    return name.strip().translate(table).lower()


_BY_KEY = {_key(p): p for p in PROVINCE_ZONE}


def normalise_city(name: str | None) -> str | None:
    """Return the official province name, or None if it is not a Turkish province."""
    if not name:
        return None
    return _BY_KEY.get(_key(name))


def zone_of(city: str | None) -> int:
    """Zone of a province. Unknown city -> the slowest zone, so we never promise too early."""
    official = normalise_city(city)
    return PROVINCE_ZONE[official] if official else 4


# ---- working days ----------------------------------------------------------
# Fixed-date national holidays (month, day).
FIXED_HOLIDAYS = {(1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)}
# Religious holidays move every year (Ramazan and Kurban Bayramı). Add next year's dates from the
# official calendar. Only full days off are listed (the half-day "arife" is treated as a working day).
MOVING_HOLIDAYS = {
    # 2026: Ramazan Bayramı 20-22 March, Kurban Bayramı 27-30 May
    date(2026, 3, 20), date(2026, 3, 21), date(2026, 3, 22),
    date(2026, 5, 27), date(2026, 5, 28), date(2026, 5, 29), date(2026, 5, 30),
    # 2027: Ramazan Bayramı 9-11 March, Kurban Bayramı 16-19 May (19 May is also a fixed holiday)
    date(2027, 3, 9), date(2027, 3, 10), date(2027, 3, 11),
    date(2027, 5, 16), date(2027, 5, 17), date(2027, 5, 18), date(2027, 5, 19),
    # Add the next year's dates here each year (Diyanet announces them in advance).
}


def is_working_day(d: date) -> bool:
    return d.weekday() != 6 and (d.month, d.day) not in FIXED_HOLIDAYS and d not in MOVING_HOLIDAYS


def next_working_day(d: date) -> date:
    d += timedelta(days=1)
    while not is_working_day(d):
        d += timedelta(days=1)
    return d


def add_working_days(d: date, n: int) -> date:
    for _ in range(n):
        d = next_working_day(d)
    return d


def now_tr() -> datetime:
    return datetime.now(TR_TZ)


def to_tr(moment: datetime) -> datetime:
    """Database times are stored as UTC without a time zone; convert to Türkiye time."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(TR_TZ)


def dispatch_day(moment: datetime) -> date:
    """The day the parcel can leave the warehouse when the order is confirmed at `moment`."""
    local = to_tr(moment)
    d = local.date()
    if not is_working_day(d) or local.time() >= CUTOFF:
        d = next_working_day(d)
    return d


# ---- the estimate ------------------------------------------------------------
@dataclass
class Estimate:
    earliest: date
    latest: date
    city: str | None
    zone: int
    order_type: str
    explanation: str


def estimate(city: str | None, order_type: str = "normal", start: datetime | None = None) -> Estimate:
    """Expected delivery window for an order confirmed at `start` (default: now)."""
    if order_type not in ORDER_TYPES:
        raise ValueError(f"order_type must be one of {ORDER_TYPES}")
    zone = zone_of(city)
    ship_min, ship_max = ZONE_DAYS[zone]
    extra_min, extra_max = {"normal": (0, 0), "prescription": (1, 1), "import": (10, 20)}[order_type]

    leave = dispatch_day(start or now_tr())
    earliest = add_working_days(leave, extra_min + ship_min)
    latest = add_working_days(leave, extra_max + ship_max)

    def days(a: int, b: int) -> str:
        return f"{a} working day{'s' if b > 1 else ''}" if a == b else f"{a}-{b} working days"

    parts = [f"{days(ship_min, ship_max)} by courier to {normalise_city(city) or 'your city'}"
             f" (zone {zone}: {ZONE_LABEL[zone]})"]
    if order_type == "prescription":
        parts.insert(0, "about 1 working day for the pharmacist to check your prescription")
    elif order_type == "import":
        parts.insert(0, "10-20 working days to bring the medicine from the supplier")
    explanation = "Includes " + " + ".join(parts) + ". Sundays and public holidays are not counted."
    return Estimate(earliest, latest, normalise_city(city), zone, order_type, explanation)
