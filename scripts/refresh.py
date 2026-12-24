"""Weekly refresh of the current season: results, Elo, tables, upsets, stadium records and managers. Works from a fresh clone.

python3 -I -X utf8 scripts/refresh.py            # check, then update the site files
python3 -I -X utf8 scripts/refresh.py --dry-run  # check and report, change nothing

Needs polars (pip install polars). Everything is built in raw/stage and checked there; the site files are only written if
every check passes.

- Results: Soccerverse and openfootball through 2025-26, pinned to the commits below so the past can't shift; ESPN from
  2026-27 (scripts/espn.py).
- Managers: Wikidata, for the clubs in scripts/club_qids.json, spells running since this season began. Older spells stay as
  published. If Wikidata can't be read, spells still running are carried on to the new date.
- Everything numbered by club (managers, stadiums, rivalries, fanbase) relies on the club list, so a new club stops the run.

Exit code 0: updated, or nothing new (the last line says which). Anything else: nothing was changed.
"""
import collections
import concurrent.futures
import csv
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import espn  # noqa: E402

ROOT = os.path.dirname(HERE)
STAGE = os.path.join(ROOT, 'raw', 'stage')
RAW = os.path.join(STAGE, 'raw')
GH = 'https://raw.githubusercontent.com/'
SOURCES = {
    'sv/games.parquet': 'schochastics/football-data/6ba5e7e8f8657b6ccdeb0e89778765423f8d5aaf/data/results/games.parquet',
    'of/eng-2025-26.txt': 'openfootball/england/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34/2025-26/1-premierleague.txt',
    'of/esp-2025-26.txt': 'openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2025-26/1-liga.txt',
    'of/ger-2025-26.txt': 'openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2025-26/1-bundesliga.txt',
    'of/ita-2025-26.txt': 'openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2025-26/1-seriea.txt',
    'of/fra-2025-26.txt': 'openfootball/france/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2025-26_fr1.txt',
    'of/cl-2025-26.txt': 'openfootball/champions-league/abfaeddc2ee3d14f99ecc163c9ddb46cb4d67cef/2025-26/cl.txt',
}
LGS = ('eng', 'esp', 'ger', 'ita', 'fra')
DATA = ['clubs.json', 'meta.json', 'upsets.json', 'stadiums.json', 'managers.json'] + [f'games-{k}.json' for k in LGS]
D0 = datetime.date(1888, 1, 1)
MAX_DRIFT = 10      # Elo points a past game's rating may move (home edge and era level are smoothed over later seasons)


def fail(msg):
    raise SystemExit(f'STOPPED, nothing changed: {msg}')


def load(folder, f):
    return json.load(open(os.path.join(folder, f), encoding='utf-8'))


def save(f, o):
    json.dump(o, open(os.path.join(STAGE, f), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


def day(d):
    return (d - D0).days


def date(n):
    return D0 + datetime.timedelta(days=n)


def download(item):
    path, url = os.path.join(RAW, item[0]), GH + item[1]
    for k in range(4):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'sports-history-data-builder/1.0'}), timeout=90).read()
            open(path, 'wb').write(data)
            return
        except Exception as e:
            err = e
            time.sleep(3 * (k + 1))
    raise RuntimeError(f'could not download {url}: {err}')


def run(*args, timeout=600):
    try:
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', *args], cwd=STAGE, capture_output=True, text=True,
                           encoding='utf-8', timeout=timeout)
    except subprocess.TimeoutExpired:
        print(args[0], 'timed out')
        return 1
    print((r.stdout + r.stderr).strip())
    return r.returncode


def games_of(folder, clubs):
    """[((date, home, away, cup), row)] by date, named since opponents' numbers change. Cup games are in two files but
    counted once; Soccerverse's few old fixtures with two scores on one day both count, as in build_extras.py."""
    names = [t['id'] for t in clubs['teams']] + clubs['others']
    rows = {tuple(g[:6]): g for lg in LGS for g in load(folder, f'games-{lg}.json')}
    return [((g[0], names[g[1]], names[g[2]], g[5]), g) for g in sorted(rows.values(), key=lambda g: g[0])]


def check(cur, oldC, newC, was, now):
    if [t['id'] for t in oldC['teams']] != [t['id'] for t in newC['teams']]:
        fail('the list of published clubs changed; managers, stadiums, rivalries and the fanbase need rebuilding by hand')
    if max(k[1] for k in map(lambda r: (0, r[1]), newC['seasons'])) != cur:
        fail('there are games from a new season; see "Starting a new season" in REFRESH.md')
    fact = lambda g: (g[3], g[4], g[6], g[12])
    a = collections.Counter((k, fact(g)) for k, g in was if g[13] < cur)
    b = collections.Counter((k, fact(g)) for k, g in now if g[13] < cur)
    if a != b:
        bad = sorted((a - b) + (b - a))[:2]
        fail(f'results before {cur}-{cur + 1 - 2000} changed, e.g. {bad}')
    was, now = dict(was), dict(now)
    drift = max(max(abs(g[7] - now[k][7]), abs(g[8] - now[k][8])) for k, g in was.items() if g[13] < cur)
    if drift > MAX_DRIFT:
        fail(f'a rating before this season moved {drift} Elo points')
    today = day(datetime.date.today())
    season = {k: g for k, g in now.items() if g[13] == cur}
    if any(k[0] > today for k in season):
        fail('a game dated in the future has a score')
    league = [k[1:3] for k in season if not k[3]]
    if len(league) != len(set(league)):
        fail('a league fixture appears twice')
    for r in newC['seasons']:
        if r[1] == cur and (r[4] > 38 or r[5] + r[6] + r[7] != r[4]):
            fail(f"{newC['teams'][r[0]]['nm']}'s record does not add up: {r}")
    # published games of this season: still there, though a date or score may have been corrected
    at = collections.defaultdict(list)
    for k in season:
        at[k[1:]].append(k)
    fixed, moved = [], set()
    for k, g in was.items():
        if g[13] != cur:
            continue
        m = k if k in season else next(iter(at.get(k[1:], [])), None)
        if m is None:
            fail(f'a published game is missing from the new data: {date(k[0])} {k[1]} v {k[2]}')
        moved.add(m)
        if m != k or g[3:5] != season[m][3:5]:
            fixed.append((k, g, m, season[m]))
    return sorted(k for k in season if k not in moved), fixed, drift


def stadiums(clubs, meta, games):
    """Home records per stadium, club and season, as build_extras.py counts them, from the published stadium dates."""
    S = load(ROOT, 'stadiums.json')
    agg, n = {}, len(clubs['teams'])
    for g in games:
        if g[5] or g[1] >= n or g[12]:
            continue
        best = None
        for v, s, e in S['use'].get(str(g[1]), []):
            if s <= g[0] <= e and (best is None or s > best[1]):
                best = (v, s)
        if not best:
            continue
        T = clubs['ls'].get(f"{clubs['teams'][g[1]]['lg']}|{g[13]}", [2.7])[0]
        exp = T * (2 / (1 + math.exp(-(g[7] - g[8]) / meta['c'])) - 1)
        x = agg.setdefault((best[0], g[1], g[13]), [0, 0, 0, 0, 0, 0, 0.0])
        x[0] += 1
        x[1 if g[3] > g[4] else 2 if g[3] == g[4] else 3] += 1
        x[4] += g[3]
        x[5] += g[4]
        x[6] += g[3] - g[4] - exp
    S['g'] = [[*k, *x[:6], round(x[6], 1)] for k, x in sorted(agg.items())]
    return S


def fresh_managers():
    """This week's spells from Wikidata for the current clubs, built by build_extras.py in raw/stage; None if unreachable."""
    wd = os.path.join(RAW, 'wd')
    os.makedirs(wd)
    shutil.copyfile(os.path.join(HERE, 'club_qids.json'), os.path.join(wd, 'club_qids.json'))
    if run('scripts/fetch_wikidata.py', 'facts', 'coaches.csv', timeout=240):
        return None
    with open(os.path.join(wd, 'coaches.csv'), encoding='utf-8') as f:
        if sum(1 for _ in f) < 1500:
            print('Wikidata returned too few coaches')
            return None
    if run('-c', 'import sys; sys.path.insert(0, "scripts"); import build_extras; build_extras.managers()'):
        return None
    return load(STAGE, 'managers.json')


def managers(cur, clubs, games, last0, last1):
    """Published spells, with those of the current clubs since 1 July replaced by Wikidata's. Returns (file, changes)."""
    old, new = load(ROOT, 'managers.json'), fresh_managers()
    who = lambda M: [[t[0], M['people'][t[1]][1], t[2], t[3]] for t in M['ten']]
    label = {q: n for n, q in old['people']}
    since = day(datetime.date(cur, 7, 1))
    spells = who(old)
    changes = []
    if new:
        label = {**{q: n for n, q in new['people']}, **label}
        fresh = collections.defaultdict(list)
        for t in who(new):
            if t[3] >= since:
                fresh[t[0]].append(t)
        keep = [t for t in spells if t[3] < since or t[0] not in fresh]
        end = {}
        for t in keep:
            end[t[0]] = max(end.get(t[0], -1), t[3])
        spells = keep + [t for ti in fresh for t in fresh[ti]]
        before = {(t[0], t[1]) for t in who(old) if t[3] >= since}
        running = {(t[0], t[1]) for t in who(old) if t[3] >= last0}
        nm = lambda t: f"{clubs['teams'][t[0]]['nm']}: {label[t[1]]}"
        changes = [f'{nm(t)} from {date(t[2])}' for t in spells if t[3] >= since and (t[0], t[1]) not in before]
        changes += [f'{nm(t)} until {date(t[3])}' for t in spells if since <= t[3] < last1 and (t[0], t[1]) in running]
    for t in spells:                       # still in charge at the old date and not re-read: carry on to the new one
        if t[3] == last0 and (not new or t[0] not in fresh):
            t[3] = last1
    by = collections.defaultdict(list)
    for g in games:
        for side in (1, 2):
            if g[side] < len(clubs['teams']):
                by[g[side]].append(g)
    people = sorted({q for _, q in old['people']} | {t[1] for t in spells}, key=lambda q: label[q])
    pix = {q: i for i, q in enumerate(people)}
    out = []
    for ti, q, s, e in spells:
        r, el = [0, 0, 0, 0, 0], 0.0
        for g in by[ti]:
            if s <= g[0] <= e:
                home = g[1] == ti
                a, b = (g[3], g[4]) if home else (g[4], g[3])
                r[0 if a > b else 1 if a == b else 2] += 1
                r[3] += a
                r[4] += b
                el += (g[7] if home else g[8]) - clubs['era'][str(g[13])] + 1500
        n = sum(r[:3])
        if n:
            out.append([ti, pix[q], s, e, *r, round(el / n)])
    out.sort(key=lambda r: (r[0], r[2]))
    return dict(people=[[label[q], q] for q in people], ten=out), changes, bool(new)


def sub_once(text, pattern, repl, what):
    text, n = re.subn(pattern, repl, text)
    if n != 1:
        fail(f'expected one {what}, found {n}')
    return text


def next_version(html):
    m = re.search(r"const DATA_V='(\d{8})([a-z])'", html)
    if not m:
        fail('DATA_V not found in index.html')
    today = datetime.date.today().strftime('%Y%m%d')
    return today + 'a' if m.group(1) < today else m.group(1) + chr(ord(m.group(2)) + 1)


def main():
    dry = '--dry-run' in sys.argv
    try:
        import polars as pl
    except ImportError:
        fail('polars is not installed (pip install polars)')
    shutil.rmtree(STAGE, ignore_errors=True)
    for d in ('sv', 'of'):
        os.makedirs(os.path.join(RAW, d))
    shutil.copytree(HERE, os.path.join(STAGE, 'scripts'), ignore=shutil.ignore_patterns('__pycache__'))
    oldC, oldM = load(ROOT, 'clubs.json'), load(ROOT, 'meta.json')
    cur = oldM['lastSeason']
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as x:
            e = x.submit(espn.fetch, cur, os.path.join(RAW, 'espn.csv'))
            list(x.map(download, SOURCES.items()))
            skipped = e.result()
    except RuntimeError as err:
        fail(err)
    pl.read_parquet(os.path.join(RAW, 'sv', 'games.parquet')).write_csv(os.path.join(RAW, 'sv', 'games.csv'))
    if run('scripts/build.py', 'raw', '.'):
        fail('build.py failed')
    clubs, meta = load(STAGE, 'clubs.json'), load(STAGE, 'meta.json')
    was, now = games_of(ROOT, oldC), games_of(STAGE, clubs)
    added, fixed, drift = check(cur, oldC, clubs, was, now)

    last = meta['lastDate']
    if added or fixed:
        if run('scripts/build_upsets.py'):
            fail('build_upsets.py failed')
        rows = [g for _, g in now]
        save('stadiums.json', stadiums(clubs, meta, rows))
        lasts = [day(datetime.date.fromisoformat(m['lastDate'])) for m in (oldM, meta)]
        mans, changes, read = managers(cur, clubs, rows, *lasts)
        save('managers.json', mans)

    print('\n=== Report ===')
    lg = {t['id']: t['lg'] for t in clubs['teams']}
    count = collections.Counter('Champions League' if k[3] else meta['leagues'][lg[k[1]]] for k in added)
    print(f'New games: {len(added)}', dict(count) if added else '')
    for k in added[-10:]:
        g = dict(now)[k]
        print(f'  {date(k[0])}  {k[1]} {g[3]}-{g[4]} {k[2]}')
    if len(added) > 10:
        print('  (the last 10)')
    for k, g, m, h in fixed:
        print(f'Corrected: {k[1]} v {k[2]}  {date(k[0])} {g[3]}-{g[4]} -> {date(m[0])} {h[3]}-{h[4]}')
    if skipped:
        print(f'Skipped: {skipped} games of clubs with no Soccerverse history (None in scripts/espn.py)')
    if datetime.date.today() >= datetime.date(cur + 1, 6, 10):
        print(f'SEASON OVER: {cur}-{cur + 1 - 2000} is finished, so the weekly schedule can stop.')
    if not (added or fixed):
        print(f'NOTHING NEW: data already runs through {last}')
        return
    print(f'Largest shift in a past rating: {drift} Elo')
    print(f'Managers: {len(changes)} changes' if read else 'Managers: Wikidata could not be read, so current spells were only carried on')
    print('\n'.join('  ' + c for c in changes))
    logos = set(load(ROOT, 'logos.json'))
    slug = lambda s: re.sub(r'[^a-z0-9]+', '-', __import__('unicodedata').normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()).strip('-')
    bare = [n for n in clubs['others'] if n not in oldC['others'] and 'o-' + slug(n) not in logos]
    if bare:
        print('New opponents without a crest (they show a plain swatch):', ', '.join(bare))

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8', newline='').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8', newline='').read()
    ver = next_version(html)
    html = sub_once(html, r"const DATA_V='[^']*'", f"const DATA_V='{ver}'", 'DATA_V')
    d = datetime.date.fromisoformat(last)
    readme = sub_once(readme, r'results through \d+ \w+ \d{4}', f'results through {d.day} {d:%B} {d.year}', '"results through" date in the README')
    if dry:
        print(f'DRY RUN: would update through {last}, DATA_V {ver}')
        return
    for f in DATA:
        shutil.copyfile(os.path.join(STAGE, f), os.path.join(ROOT, f))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8', newline='').write(html)
    open(os.path.join(ROOT, 'README.md'), 'w', encoding='utf-8', newline='').write(readme)
    print(f'UPDATED: games through {last}, DATA_V {ver}')


if __name__ == '__main__':
    main()
