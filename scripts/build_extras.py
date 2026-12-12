"""Managers, stadiums and rivalries for the published clubs, from Wikidata (CC0) and the game data.

python -I scripts/build_extras.py      (needs clubs.json, games-*.json, meta.json, raw/wd/*.csv)
-> managers.json, stadiums.json, rivalries.json
"""
import csv, json, math, os, collections, datetime, re

RAW = 'raw/wd'
M = json.load(open('meta.json', encoding='utf-8'))
C = json.load(open('clubs.json', encoding='utf-8'))
D0 = datetime.date.fromisoformat(M['d0'])
LAST = datetime.date.fromisoformat(M['lastDate'])
QID = json.load(open(os.path.join(RAW, 'club_qids.json'), encoding='utf-8'))
TIX = {t['id']: i for i, t in enumerate(C['teams'])}
BYQ = collections.defaultdict(list)
for k, q in QID.items():
    if q:
        BYQ[q].append(TIX[k])
G = []
for lg in ('eng', 'esp', 'ger', 'ita', 'fra'):
    G += json.load(open(f'games-{lg}.json', encoding='utf-8'))
G = sorted({tuple(g[:6]): g for g in G}.values(), key=lambda g: g[0])   # cup games appear in two files
NT = len(C['teams'])
LS = C['ls']
SEASON = {}
for r in C['seasons']:
    SEASON[(r[0], r[1])] = r


def q(u):
    return u.rsplit('/', 1)[-1] if u else ''


def dt(s):
    if not s:
        return None
    m = re.match(r'(-?\d{4})-(\d\d)-(\d\d)', s)
    if not m or m.group(1).startswith('-'):
        return None
    y, mo, d = int(m.group(1)), max(1, int(m.group(2))), max(1, int(m.group(3)))
    return datetime.date(y, mo, d)


def day(d):
    return (d - D0).days


def season_of_day(n):
    d = D0 + datetime.timedelta(days=n)
    return d.year if d.month >= 7 else d.year - 1


# ---------------- managers ----------------
def managers():
    rows = collections.defaultdict(list)
    names = {}
    for r in csv.DictReader(open(os.path.join(RAW, 'coaches.csv'), encoding='utf-8')):
        role = q(r['role'])
        if role and role != 'Q3246315':
            continue
        s, e = dt(r['start']), dt(r['end'])
        if not s:
            continue
        p = q(r['coach'])
        names[p] = r['coachLabel']
        for ti in BYQ.get(q(r['club']), []):
            rows[ti].append([p, s, e])
    tenures = []
    for ti, rs in rows.items():
        rs.sort(key=lambda x: x[1])
        merged = []
        def rough(d):           # Wikidata dates known only to the year come through as 1 January
            return d is not None and d.month == 1 and d.day == 1
        for p, s, e in rs:       # the same spell entered on the club and on the person
            win = 400 if rough(s) else 120
            dup = next((m for m in merged if m[0] == p and (abs((m[1] - s).days) <= win or
                        (rough(m[1]) and abs((m[1] - s).days) <= 400))), None)
            if dup:
                if rough(dup[1]) and not rough(s):
                    dup[1] = s
                    dup[2] = e or dup[2]
                elif not dup[2] or (rough(dup[2]) and e and not rough(e)):
                    dup[2] = e or dup[2]
                continue
            merged.append([p, s, e])
        merged.sort(key=lambda x: x[1])
        for i, (p, s, e) in enumerate(merged):
            nxt = next((m[1] for m in merged[i + 1:] if m[0] != p), None)
            if e is None:
                if nxt:
                    e = nxt - datetime.timedelta(days=1)
                elif s.year >= 2016:
                    e = LAST
                else:
                    continue
            # spells overlap where Wikidata has loose or repeated entries (Luis Aragones at Atletico, 1974-2003
            # and 1978-2003): a spell ends when the club's next spell begins, so each game has one manager
            later = next((m[1] for m in merged[i + 1:] if m[1] > s), None)
            if later and e >= later:
                e = later - datetime.timedelta(days=1)
            if e < s:
                continue
            tenures.append([ti, p, day(s), day(e)])
    # records from the games
    by_team = collections.defaultdict(list)
    for i, g in enumerate(G):
        for side in (1, 2):
            if g[side] < NT:
                by_team[g[side]].append(i)
    people = sorted({t[1] for t in tenures}, key=lambda p: names[p])
    pix = {p: i for i, p in enumerate(people)}
    out = []
    for ti, p, s, e in tenures:
        w = d = l = gf = ga = 0
        el = 0.0
        n = 0
        for i in by_team[ti]:
            g = G[i]
            if g[0] < s or g[0] > e:
                continue
            home = g[1] == ti
            a, b = (g[3], g[4]) if home else (g[4], g[3])
            w += a > b
            d += a == b
            l += a < b
            gf += a
            ga += b
            el += (g[7] if home else g[8]) - C['era'][str(g[13])] + 1500
            n += 1
        if n == 0:
            continue
        out.append([ti, pix[p], s, e, w, d, l, gf, ga, round(el / n)])
    out.sort(key=lambda r: (r[0], r[2]))
    json.dump(dict(people=[[names[p], p] for p in people], ten=out), open('managers.json', 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('managers', len(people), 'spells', len(out))


# ---------------- stadiums ----------------
def stadiums():
    ven = {}
    uses = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(RAW, 'venues.csv'), encoding='utf-8')):
        v = q(r['venue'])
        m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', r['coord'] or '')
        x = ven.setdefault(v, dict(nm=r['venueLabel'], lat=None, lon=None, cap=None, op=None, cl=None))
        if m:
            x['lon'], x['lat'] = float(m.group(1)), float(m.group(2))
        if r['cap']:
            x['cap'] = max(x['cap'] or 0, int(float(r['cap'])))
        x['op'] = x['op'] or (dt(r['opened']).year if dt(r['opened']) else None)
        x['cl'] = x['cl'] or (dt(r['closed']).year if dt(r['closed']) else None)
        for ti in BYQ.get(q(r['club']), []):
            s, e = dt(r['start']), dt(r['end'])
            u = [v, s, e]
            if u not in uses[ti]:
                uses[ti].append(u)
    vids = sorted(ven, key=lambda v: ven[v]['nm'])
    vix = {v: i for i, v in enumerate(vids)}
    rng = {}
    for ti, us in uses.items():
        rr = []
        for v, s, e in us:
            s = day(s) if s else (day(datetime.date(ven[v]['op'], 7, 1)) if ven[v]['op'] else -10 ** 6)
            e = day(e) if e else (day(datetime.date(ven[v]['cl'], 6, 30)) if ven[v]['cl'] else 10 ** 6)
            rr.append([vix[v], s, e])
        rng[ti] = rr

    def venue_at(ti, n):
        best = None
        for v, s, e in rng.get(ti, []):
            if s <= n <= e and (best is None or s > best[1]):
                best = (v, s)
        return best[0] if best else -1

    hg = []   # per home game: venue index, so the site can total records and home edge
    c = M['c']
    for g in G:
        if g[5] != 0 or g[1] >= NT or g[12]:
            continue
        v = venue_at(g[1], g[0])
        if v < 0:
            continue
        s = g[13]
        lg = C['teams'][g[1]]['lg']
        T = LS.get(f'{lg}|{s}', [2.7])[0]
        D = g[7] - g[8]
        sg = 1 / (1 + math.exp(-D / c))
        exp_gd = T * (2 * sg - 1)
        hg.append((v, g[1], s, g[3], g[4], g[3] - g[4] - exp_gd))
    agg = {}
    for v, t, s, a, b, edge in hg:     # per stadium, club and season: games, W, D, L, goals for/against, edge sum
        x = agg.setdefault((v, t, s), [0, 0, 0, 0, 0, 0, 0.0])
        x[0] += 1
        x[1 if a > b else 2 if a == b else 3] += 1
        x[4] += a
        x[5] += b
        x[6] += edge
    n_hg = len(hg)
    hg = [[v, t, s] + x[:6] + [round(x[6], 1)] for (v, t, s), x in sorted(agg.items())]
    vout = [[ven[v]['nm'], v, ven[v]['lat'], ven[v]['lon'], ven[v]['cap'], ven[v]['op'], ven[v]['cl']] for v in vids]
    json.dump(dict(v=vout, use={ti: rr for ti, rr in rng.items()}, g=hg), open('stadiums.json', 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('stadiums', len(vout), 'home games placed', n_hg)


# ---------------- rivalries ----------------
# well-known rivalries Wikidata does not record as rivalry items (names are common usage)
EXTRA = [
    ('Manchester derby', 'manchester-united', 'manchester-city'), ('Der Klassiker', 'bayern-munich', 'borussia-dortmund'),
    ('Revierderby', 'borussia-dortmund', 'fc-schalke-04'), ('Le Classique', 'paris-saint-germain', 'marseille'),
    ('Nordderby', 'hamburger-sv', 'werder-bremen'), ('Rheinderby', '1-fc-koln', 'borussia-monchengladbach'),
    ('Basque derby', 'athletic-club', 'real-sociedad'), ('Valencian Community derby', 'valencia', 'villarreal'),
    ("Derby de la Côte d'Azur", 'nice', 'monaco'), ('Derby breton', 'rennes', 'nantes'),
    ('Choc des Olympiques', 'marseille', 'lyon'), ('Arsenal–Manchester United rivalry', 'arsenal', 'manchester-united'),
    ('Second City derby', 'aston-villa', 'birmingham-city'), ('Steel City derby', 'sheffield-united', 'sheffield-wednesday'),
    ('Black Country derby', 'wolverhampton-wanderers', 'west-bromwich-albion'),
    ('East Lancashire derby', 'blackburn-rovers', 'burnley'), ('Derby del Sud', 'napoli', 'as-roma'),
    ('Derby dell\'Appennino', 'bologna', 'fiorentina'), ('West London derby', 'chelsea', 'fulham'),
    ('Liverpool–Chelsea rivalry', 'liverpool', 'chelsea'), ('Bavarian derby', 'bayern-munich', '1-fc-nurnberg'),
    ('Munich derby', 'bayern-munich', '1860-munich'), ('Andalusian derby', 'sevilla', 'malaga'),
    ('Derby asturiano', 'sporting-gijon', 'real-oviedo'), ('Derby de l\'Ouest', 'rennes', 'lorient'),
    ('Derby lorrain', 'metz', 'nancy'), ('Derby rhodanien', 'lyon', 'saint-etienne'),
]


def rivalries():
    labels = {}
    clubs = collections.defaultdict(set)
    for r in csv.DictReader(open(os.path.join(RAW, 'rivalries.csv'), encoding='utf-8')):
        labels[r['riv']] = r['rivLabel']
        for ti in BYQ.get(q(r['club']), []):
            clubs[r['riv']].add(ti)
    out, seen = [], set()
    for k, cs in clubs.items():
        if len(cs) != 2 or re.match(r'^Q\d+$', labels[k]):
            continue
        a, b = sorted(cs)
        nm = labels[k].split('#')[-1]
        nm = nm[0].upper() + nm[1:]
        if (a, b) not in seen:
            seen.add((a, b))
            out.append([nm, a, b, 'w'])
    for nm, x, y in EXTRA:
        if x not in TIX or y not in TIX:
            print('rivalry club not found:', x, y)
            continue
        a, b = sorted((TIX[x], TIX[y]))
        if (a, b) not in seen:
            seen.add((a, b))
            out.append([nm, a, b, 'h'])
    # Know Rivalry fan points (knowrivalry.com, CC BY-SA): English clubs only so far; the other four leagues'
    # surveys are still collecting data. Each pair gets [points A's fans give B, points B's fans give A].
    kr = kr_points()
    idx = {(r[1], r[2]): r for r in out}
    for (a, b), (pa, pb) in kr.items():
        if (a, b) in idx:
            idx[(a, b)] += [pa, pb]
        else:
            r = [C['teams'][a]['nm'] + ' v ' + C['teams'][b]['nm'], a, b, 'k', pa, pb]
            out.append(r)
            idx[(a, b)] = r
    for r in out:
        if len(r) == 4:
            r += [None, None]
    json.dump(out, open('rivalries.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('rivalries', len(out), 'with fan points', sum(r[4] is not None for r in out))


KR_ID = {'grimsby-town-f-c': 'grimsby-town', 'bournemouth': 'afc-bournemouth', 'brighton': 'brighton-hove-albion', 'newcastle': 'newcastle-united',
         'leeds': 'leeds-united', 'derby': 'derby-county', 'coventry': 'coventry-city', 'tottenham': 'tottenham-hotspur',
         'wolves': 'wolverhampton-wanderers', 'wolverhampton': 'wolverhampton-wanderers', 'west-ham': 'west-ham-united',
         'west-brom': 'west-bromwich-albion', 'sheffield-utd': 'sheffield-united', 'sheffield-wed': 'sheffield-wednesday',
         'qpr': 'queens-park-rangers', 'blackburn': 'blackburn-rovers', 'bolton': 'bolton-wanderers',
         'norwich': 'norwich-city', 'stoke': 'stoke-city', 'swansea': 'swansea-city', 'cardiff': 'cardiff-city',
         'hull': 'hull-city', 'leicester': 'leicester-city', 'birmingham': 'birmingham-city', 'luton': 'luton-town',
         'ipswich': 'ipswich-town', 'huddersfield': 'huddersfield-town', 'preston': 'preston-north-end',
         'charlton': 'charlton-athletic', 'wigan': 'wigan-athletic', 'oldham': 'oldham-athletic', 'bradford': 'bradford-city',
         'notts-county': 'notts-county', 'portsmouth': 'portsmouth', 'plymouth': 'plymouth-argyle'}


def kr_points():
    import glob
    row = re.compile(r'href="(?:https://knowrivalry.com)?/team/([a-z0-9-]+)/rival/([a-z0-9-]+)/".*?team-a-pts">([\d.]+)<'
                     r'.*?total-pts">([\d.]+)<.*?team-b-pts">([\d.]+)<', re.S)
    def club(slug):
        base = re.sub(r'-\d+$', '', slug)
        for k in (KR_ID.get(base), base, base + '-fc', base + '-city', base + '-united', base + '-town'):
            if k and k in TIX:
                return TIX[k]
        return None
    pairs, missing = {}, set()
    for f in glob.glob('raw/kr/team-*.html'):
        for a, b, pa, tot, pb in row.findall(open(f, encoding='utf-8').read()):
            ia, ib = club(a), club(b)
            if ia is None or ib is None:
                missing |= {x for x, i in ((a, ia), (b, ib)) if i is None}
                continue
            if ia == ib:
                continue
            key = tuple(sorted((ia, ib)))
            pairs[key] = (float(pa), float(pb)) if key == (ia, ib) else (float(pb), float(pa))
    print('know rivalry pairs', len(pairs), '| clubs not in the big five:', len(missing))
    return pairs


if __name__ == '__main__':
    managers()
    stadiums()
    rivalries()
