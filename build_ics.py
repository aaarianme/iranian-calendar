"""Build iranian-occasions.ics: Iranian occasions for this year plus the next 3.

Mother's Day and Father's Day follow the lunar Hijri calendar, which Iran sets
by moon sighting. The script looks up Iran's published dates on bahesab.ir
(a mirror of the official calendar) and keeps any it finds in
official-dates.json. Years that aren't published yet use a calculated date.
"""
import datetime as dt
import json
import re
import urllib.request
from pathlib import Path

import jdatetime
from hijridate import Gregorian, Hijri

ROOT = Path(__file__).parent
OUT = ROOT / "iranian-occasions.ics"
OFFICIAL_FILE = ROOT / "official-dates.json"
YEARS_AHEAD = 3

TODAY = dt.date.today()
START = dt.date(TODAY.year, 1, 1)
END = dt.date(TODAY.year + YEARS_AHEAD, 12, 31)

PERSIAN_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
                  "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
MARKERS = {"mother": "ولادت حضرت فاطمه", "father": "روز پدر"}


# ---------- official dates ----------

def load_official():
    if OFFICIAL_FILE.exists():
        return json.loads(OFFICIAL_FILE.read_text(encoding="utf-8"))
    return {}


def fetch_year_page(jy):
    req = urllib.request.Request(
        f"https://www.bahesab.ir/time/{jy}/",
        headers={"User-Agent": "Mozilla/5.0 (iranian-occasions feed builder)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception as e:  # not published yet (404) or site unreachable
        print(f"  bahesab {jy}: {e}")
        return None


def find_official(html, jy, marker):
    """Return the Gregorian date of the entry containing `marker`, or None."""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    date_re = re.compile(r"([۰-۹0-9]{1,2})\s+(" + "|".join(PERSIAN_MONTHS) + r")\b")
    hits = list(date_re.finditer(text))
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        segment = text[m.end():end]
        if marker in segment and "به روایتی" not in segment:
            day = int(m.group(1).translate(FA_DIGITS))
            month = PERSIAN_MONTHS.index(m.group(2)) + 1
            return jdatetime.date(jy, month, day).togregorian()
    return None


# ---------- calculated dates ----------

def calc_mother(hy):
    return dt.date(*Hijri(hy, 6, 20).to_gregorian().datetuple())


def calc_father(hy):
    # Iran's calendar has put 13 Rajab 23 days after 20 Jumada al-Thani in
    # every year checked (1447-1449), one day later than Umm al-Qura.
    return calc_mother(hy) + dt.timedelta(days=23)


def lunar_dates():
    official = load_official()
    first = Gregorian(START.year, 1, 1).to_hijri().year
    last = Gregorian(END.year, 12, 31).to_hijri().year
    pages = {}
    out = []
    for hy in range(first, last + 1):
        rec = official.setdefault(str(hy), {})
        for kind, calc in (("mother", calc_mother), ("father", calc_father)):
            guess = calc(hy)
            if kind not in rec:
                jy = jdatetime.date.fromgregorian(date=guess).year
                if jy not in pages:
                    pages[jy] = fetch_year_page(jy)
                found = pages[jy] and find_official(pages[jy], jy, MARKERS[kind])
                # sanity check: an official date is never far from the calculation
                if found and abs((found - guess).days) <= 2:
                    rec[kind] = found.isoformat()
                    print(f"  official {kind} {hy}: {found}")
            if kind in rec:
                out.append((hy, kind, dt.date.fromisoformat(rec[kind]), True))
            else:
                out.append((hy, kind, guess, False))
        if not rec:
            del official[str(hy)]
    OFFICIAL_FILE.write_text(json.dumps(official, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8")
    return out


# ---------- events ----------

def build_events():
    events = []

    def add(d, key, title, desc, alarm=False):
        if START <= d <= END:
            events.append((d, key, title, desc, alarm))

    for hy, kind, d, is_official in lunar_dates():
        note = ("Date from Iran's official calendar." if is_official else
                "Calculated date. Iran sets lunar dates by moon sighting, so the "
                "official date can differ by one day. Updates automatically once "
                "Iran publishes it.")
        if kind == "mother":
            add(d, f"mother-{hy}", "Iranian Mother's Day (روز مادر)",
                f"Mother's Day and Women's Day in Iran, 20 Jumada al-Thani {hy}. {note}", True)
        else:
            add(d, f"father-{hy}", "Iranian Father's Day (روز پدر)",
                f"Father's Day and Men's Day in Iran, 13 Rajab {hy}. {note}", True)

    first_jy = jdatetime.date.fromgregorian(date=START).year
    last_jy = jdatetime.date.fromgregorian(date=END).year
    for jy in range(first_jy - 1, last_jy + 1):
        def g(m, d):
            return jdatetime.date(jy, m, d).togregorian()

        add(g(1, 1), f"nowruz-{jy}", "Nowruz (نوروز)",
            f"Persian New Year, 1 Farvardin {jy}.", True)
        add(g(1, 13), f"sizdah-{jy}", "Sizdah Bedar (سیزده بدر)",
            f"Nature Day, 13 Farvardin {jy}.")
        add(g(4, 13), f"tirgan-{jy}", "Tirgan (تیرگان)",
            f"Midsummer festival, 13 Tir {jy}.")
        add(g(7, 16), f"mehregan-{jy}", "Mehregan (مهرگان)",
            f"Autumn festival, 16 Mehr {jy}.")
        add(g(9, 30), f"yalda-{jy}", "Shab-e Yalda (شب یلدا)",
            f"Longest night of the year, evening of 30 Azar {jy}.", True)
        add(g(11, 29), f"sepandarmazgan-{jy}", "Sepandarmazgan (سپندارمذگان)",
            f"Iranian day of love and women, 29 Bahman {jy}.")
        # Chaharshanbe Suri: the last Tuesday evening before next Nowruz
        d = jdatetime.date(jy + 1, 1, 1).togregorian() - dt.timedelta(days=1)
        while d.weekday() != 1:
            d -= dt.timedelta(days=1)
        add(d, f"suri-{jy}", "Chaharshanbe Suri (چهارشنبه سوری)",
            "Fire festival, evening of the last Tuesday before Nowruz.")

    return sorted(set(events))


# ---------- ics output ----------

def esc(s):
    return (s.replace("\\", "\\\\").replace(";", "\\;")
             .replace(",", "\\,").replace("\n", "\\n"))


def fold(line):
    parts, cur, limit = [], "", 75
    for ch in line:
        if len((cur + ch).encode("utf-8")) > limit:
            parts.append(cur)
            cur, limit = "", 74
        cur += ch
    parts.append(cur)
    return "\r\n ".join(parts)


def write_ics(events):
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0",
        "PRODID:-//aaarianme//Iranian Occasions//EN",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        "X-WR-CALNAME:Iranian Occasions",
        "X-WR-CALDESC:Iranian Mother's and Father's Day\\, Nowruz\\, Yalda and more",
        "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D",
    ]
    for d, key, title, desc, alarm in events:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{key}@iranian-occasions.aaarian",
            # fixed stamp so the file only changes when an event changes
            f"DTSTAMP:{d:%Y%m%d}T000000Z",
            f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
            f"DTEND;VALUE=DATE:{d + dt.timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{esc(title)}",
            f"DESCRIPTION:{esc(desc)}",
            "TRANSP:TRANSPARENT",
        ]
        if alarm:  # 9:00 the day before
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY",
                      f"DESCRIPTION:{esc(title)} tomorrow",
                      "TRIGGER:-PT15H", "END:VALARM"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    OUT.write_text("\r\n".join(fold(l) for l in lines) + "\r\n",
                   encoding="utf-8", newline="")


if __name__ == "__main__":
    print(f"Window {START} to {END}")
    evs = build_events()
    write_ics(evs)
    for d, _, title, desc, _ in evs:
        flag = "  (calculated)" if "Calculated date" in desc else ""
        print(f"{d} {d:%a}  {title}{flag}")
    print(f"{len(evs)} events -> {OUT.name}")
