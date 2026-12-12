"""Parse openfootball's football.txt match files (CC0) into rows.

Two layouts are in use:
  20:00  Arsenal FC              v Coventry City FC         3-0 (2-0)
  20:45   Rennes  1-0 (0-0)  Olympique Marseille
Date lines look like "Fri Aug 21 2026" or "Sat Aug 22" (year carried over).
Only played matches (with a score) are returned.
"""
import re, datetime

MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
DATE = re.compile(r'^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\.?\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$')
TIME = r'(?:\d{1,2}[:.]\d\d\s+)?'
SCORE = r'((?:\d+-\d+\s*pen\.\s+)?)(\d+)-(\d+)((?:\s*a\.e\.t\.)?)(?:\s*\([^)]*\))?'
V_ROW = re.compile(r'^\s*' + TIME + r'(.+?)\s+v\s+(.+?)\s+' + SCORE + r'\s*(?:\[.*)?$')
MID_ROW = re.compile(r'^\s*' + TIME + r'(.+?)\s+' + SCORE + r'\s+(.+?)\s*$')


def parse(path, season_start):
    """season_start: the year the season starts (dates without a year are placed in Jul..Jun)."""
    rows, cur = [], None
    with open(path, encoding='utf-8') as f:
        for line in f:
            if line.lstrip().startswith(('#', '=', '(', '▪')) or not line.strip():
                continue
            m = DATE.match(line)
            if m:
                mon, day = MON[m.group(1)], int(m.group(2))
                y = int(m.group(3)) if m.group(3) else (season_start if mon >= 7 else season_start + 1)
                cur = datetime.date(y, mon, day)
                continue
            # a date may also lead the row: "Fri Aug 21 2026  20:00 A v B 1-0"
            m = V_ROW.match(line)
            if m:
                h, a, pen, gh, ga, aet = m.groups()
            else:
                m = MID_ROW.match(line)
                if not m:
                    continue
                h, pen, gh, ga, aet, a = m.groups()
            if cur is None:
                continue
            ft = 'P' if pen.strip() else 'E' if aet.strip() else 'F'
            rows.append(dict(date=cur, home=clean(h), away=clean(a), gh=int(gh), ga=int(ga), full_time=ft))
    return rows


def clean(n):
    return re.sub(r'\s+', ' ', n).strip()


def country_of(name):
    """'Arsenal FC (ENG)' -> ('Arsenal FC', 'ENG')"""
    m = re.match(r'^(.*?)\s*\(([A-Z]{3})\)$', name)
    return (m.group(1), m.group(2)) if m else (name, None)
