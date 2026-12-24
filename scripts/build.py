"""Build the club data: Elo for every European top-flight club, tables and ratings for the big five.

python -I scripts/build.py raw .      (raw/sv/games.csv, raw/of/*.txt, raw/espn.csv -> clubs.json, games-*.json, meta.json)

Elo runs over every European top-flight league and the European cups in Soccerverse (ODC-BY),
so the five leagues sit on one scale through their clubs' European matches. Only the five
leagues' clubs and games are published.
"""
import csv, json, math, os, sys, collections, datetime, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openfootball as of
import namematch as nm
from clubs_meta import ALIAS, LEAGUES, COMP2LG, FIRST_PUBLISHED, THREE_POINTS, DISPLAY, COLORS, COUNTRY_COLOR

RAW, OUT = sys.argv[1], sys.argv[2]
CUPS = {'UEFA CL': 1, 'UEFA EL': 2}
D0 = datetime.date(1888, 1, 1)

# ---- parameters (see README: "How the ratings are built") ----
P = dict(K=12.0, REG=0.2, PROMO_GAP=0, NEW_CUP=1400.0, OFFSET_WIN=(5, 15), PASSES=1)


def day(d):
    return (d - D0).days


def load():
    games = []
    last = collections.defaultdict(lambda: datetime.date(1800, 1, 1))
    with open(os.path.join(RAW, 'sv', 'games.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            comp = r['competition']
            if r['continent'] != 'Europe' or not comp:
                continue
            if r['level'] == 'international' and comp not in CUPS:
                continue
            if not r['gh'] or not r['ga']:
                continue
            d = datetime.date.fromisoformat(r['date'])
            h, a = ALIAS.get(r['home_ident'], r['home_ident']), ALIAS.get(r['away_ident'], r['away_ident'])
            games.append([d, h, a, int(r['gh']), int(r['ga']), r['full_time'], comp])
            last[comp] = max(last[comp], d)
    # openfootball (CC0) after Soccerverse's last date, big five leagues and the Champions League
    idents = collections.defaultdict(dict)   # country display -> {display: ident}
    for g in games:
        for t in (g[1], g[2]):
            m = re.match(r'^(.*) \((.*)\)$', t)
            if m:
                idents[m.group(2)][m.group(1)] = t
    seen = {(g[0], g[1], g[2]) for g in games if g[0] > datetime.date(2025, 7, 1)}
    unmatched = set()
    files = [(f'{k}-{s}.txt', COMP2LG_INV[k], int(s[:4])) for k in ('eng', 'esp', 'ger', 'ita', 'fra') for s in ('2025-26',)]
    files.append(('cl-2025-26.txt', 'UEFA CL', 2025))
    added = 0
    for fn, comp, y in files:
        p = os.path.join(RAW, 'of', fn)
        if not os.path.exists(p):
            continue
        for r in of.parse(p, y):
            if r['date'] <= last[comp]:
                continue
            ids = []
            for t in (r['home'], r['away']):
                if comp in CUPS:
                    t, code = of.country_of(t)
                    country = nm.CODE2COUNTRY.get(code, '')
                else:
                    country = LEAGUES[COMP2LG[comp]][2]
                i = nm.match(t, idents.get(country, {})) if country else None
                if country == 'England' and i is None:
                    i = nm.match(t, idents.get('Wales', {}))
                if i is None:
                    unmatched.add((comp, t))
                ids.append(ALIAS.get(i, i))
            if None in ids or (r['date'], ids[0], ids[1]) in seen:
                continue
            seen.add((r['date'], ids[0], ids[1]))
            games.append([r['date'], ids[0], ids[1], r['gh'], r['ga'], r['full_time'], comp])
            added += 1
    if unmatched:
        print('unmatched openfootball names:', sorted(unmatched))
    print('openfootball games added:', added)
    # ESPN from 2026-27 on (scripts/espn.py), already under Soccerverse's names
    p, n = os.path.join(RAW, 'espn.csv'), len(games)
    if os.path.exists(p):
        known = {t for g in games for t in (g[1], g[2])}
        for r in csv.DictReader(open(p, encoding='utf-8')):
            for t in (r['home'], r['away']):
                if t not in known:
                    raise SystemExit(f'{t} in espn.csv is not a Soccerverse club')
            games.append([datetime.date.fromisoformat(r['date']), r['home'], r['away'], int(r['gh']), int(r['ga']),
                          r['full_time'], r['competition']])
    print('ESPN games added:', len(games) - n)
    games.sort(key=lambda g: (g[0], g[6], g[1]))
    return games


COMP2LG_INV = {k: v[0] for k, v in LEAGUES.items()}


def season_months(games):
    """Per league and decade, the month with fewest games starts the season (July for autumn-spring leagues)."""
    cnt = collections.defaultdict(lambda: [0] * 13)
    for g in games:
        if g[6] in CUPS:
            continue
        cnt[(g[6], g[0].year // 10)][g[0].month] += 1
    bm = {}
    for k, c in cnt.items():
        order = sorted(range(1, 13), key=lambda m: (c[m], 0 if m == 7 else 1))
        bm[k] = order[0]
    return bm


COVID = (datetime.date(2020, 7, 1), datetime.date(2020, 8, 23))   # 2019-20 finished in July-August 2020


def season_of(comp, d, bm):
    if comp in CUPS:
        if COVID[0] <= d <= COVID[1]:
            return 2019
        # qualifiers start in late June, after the May final
        return d.year if (d.month, d.day) >= (6, 15) else d.year - 1
    if comp in COMP2LG:
        if COVID[0] <= d <= datetime.date(2020, 8, 15):
            return 2019
        return d.year if d.month >= 7 else d.year - 1
    m = bm.get((comp, d.year // 10), 7)
    if m <= 2:          # calendar-year league
        return d.year
    return d.year if d.month >= m else d.year - 1


def prepare(games):
    bm = season_months(games)
    for g in games:
        g.append(season_of(g[6], g[0], bm))          # g[7] season
    # clubs per league-season, previous season per league
    members = collections.defaultdict(set)
    for g in games:
        if g[6] not in CUPS:
            members[(g[6], g[7])] |= {g[1], g[2]}
    seasons_of = collections.defaultdict(list)
    for (c, s) in members:
        seasons_of[c].append(s)
    prev = {}
    for c, ss in seasons_of.items():
        ss.sort()
        for i, s in enumerate(ss):
            prev[(c, s)] = ss[i - 1] if i else None
    # home edge per league-season: Elo needed to give the home side its points share, smoothed over 5 seasons
    hs = collections.defaultdict(lambda: [0.0, 0])
    for g in games:
        if g[6] not in CUPS:
            x = hs[(g[6], g[7])]
            x[0] += 1 if g[3] > g[4] else 0.5 if g[3] == g[4] else 0
            x[1] += 1
    hfa = {}
    for c, ss in seasons_of.items():
        for i, s in enumerate(ss):
            win = ss[max(0, i - 2): i + 3]
            p = sum(hs[(c, t)][0] for t in win) / max(1, sum(hs[(c, t)][1] for t in win))
            p = min(max(p, 0.5), 0.75)
            hfa[(c, s)] = 400 * math.log10(p / (1 - p))
    # finals: a cup season's last match day is a neutral final when its finalists play only each other then (a final
    # and its replay, as in 1974). A pair may have met months earlier in a group (Manchester United and Bayern in
    # 1998-99), but a meeting within 30 days before means a two-legged final, played at the clubs' grounds.
    neutral = set()
    by = collections.defaultdict(list)
    for i, g in enumerate(games):
        if g[6] in CUPS:
            by[(g[6], g[7])].append(i)
    for k, ix in by.items():
        lastd = max(games[i][0] for i in ix)
        if k[1] >= 2025 and lastd < datetime.date(k[1] + 1, 5, 15):
            continue                    # a cup still being played: its last match day so far isn't the final
        for i in ix:
            g = games[i]
            if (lastd - g[0]).days <= 3:
                # the final (and a replay two days later, as in 1974); the pair plays on the last day
                pair = {g[1], g[2]}
                # games of either finalist in those days (in 2020 the next season's qualifiers overlap the final)
                recent = [j for j in ix if (lastd - games[j][0]).days <= 3 and pair & {games[j][1], games[j][2]}]
                legs = [j for j in ix if {games[j][1], games[j][2]} == pair and 3 < (lastd - games[j][0]).days <= 30]
                on_last = any(games[j][0] == lastd for j in recent)
                if on_last and len(recent) <= 2 and all({games[j][1], games[j][2]} == pair for j in recent) and not legs:
                    neutral.add(i)
    return members, prev, seasons_of, hfa, neutral


def mov(gd):
    gd = abs(gd)
    return 1 if gd <= 1 else 1.5 if gd == 2 else (11 + gd) / 8


def run(games, members, prev, seasons_of, hfa, neutral, offset, record=False):
    K, REG = P['K'], P['REG']
    R = {}
    club_ctx = {}          # club -> (comp, season) of its last league game
    club_last = {}         # club -> date of last league game
    club_league = {}       # club -> comp
    snap = {}              # (comp, season) -> regression target / promoted level, set when the season opens
    pre = [None] * len(games) if record else None
    brier = [0.0, 0]
    for i, g in enumerate(games):
        d, h, a, gh, ga, ft, comp, s = g
        if comp not in CUPS:
            key = (comp, s)
            if key not in snap:
                ps = prev.get(key)
                if ps is None:
                    snap[key] = (1500 + offset.get(comp, 0), 1500 + offset.get(comp, 0))
                else:
                    old = [R[c] for c in members[(comp, ps)] if c in R]
                    mean = sum(old) / len(old) if old else 1500 + offset.get(comp, 0)
                    rel = [R[c] for c in members[(comp, ps)] - members[key] if c in R]
                    n_new = len(members[key] - members[(comp, ps)])
                    # newcomers take the level of the clubs that went down; any beyond that number
                    # (the league grew) start at the league mean
                    if n_new and rel:
                        promo = (sum(rel) * min(1, n_new / len(rel)) + max(0, n_new - len(rel)) * mean) / n_new
                    else:
                        promo = mean
                    snap[key] = (mean, promo)
            mean, promo = snap[key]
            for c in (h, a):
                if club_ctx.get(c) == key:
                    continue
                last = club_ctx.get(c)
                if c in R and last and last[0] == comp and last[1] == prev.get(key):
                    R[c] = mean + (R[c] - mean) * (1 - REG)
                elif c in R and last and (d - club_last[c]).days < 300:
                    R[c] = mean + (R[c] - mean) * (1 - REG)     # moved league (e.g. DDR to Bundesliga)
                else:
                    # promoted (or new): the level of the clubs that went down, then the same pull to the mean,
                    # so promotion and regression leave the league's mean where it was
                    R[c] = mean + (promo - mean) * (1 - REG)
                club_ctx[c], club_league[c] = key, comp
            H = hfa[key]
        else:
            for c in (h, a):
                if c not in R:
                    R[c] = P['NEW_CUP']
            if i in neutral:
                H = 0
            else:
                hk = club_ctx.get(h)
                H = hfa.get(hk, 60) if hk else 60
        rh, ra = R[h], R[a]
        e = 1 / (1 + 10 ** (-(rh - ra + H) / 400))
        w = 1 if gh > ga else 0.5 if gh == ga else 0
        if comp in COMP2LG and 1960 <= s <= 2025:
            brier[0] += (w - e) ** 2
            brier[1] += 1
        dlt = K * mov(gh - ga) * (w - e)
        if record:
            pre[i] = (rh, ra, H, dlt)
        R[h], R[a] = rh + dlt, ra - dlt
        if comp not in CUPS:
            club_last[h] = club_last[a] = d
    return R, pre, brier[0] / max(1, brier[1])


def league_offsets(games, pre, members, seasons_of):
    """Each league's mean Elo in the seasons 5-15 after its clubs' first European season, minus 1500."""
    first_cup = {}
    club_comp = {}
    for i, g in enumerate(games):
        if g[6] not in CUPS:
            club_comp[g[1]] = club_comp[g[2]] = g[6]
    for g in games:
        if g[6] in CUPS:
            for c in (g[1], g[2]):
                lc = club_comp.get(c)
                if lc and lc not in first_cup:
                    first_cup[lc] = g[7]
    # end-of-season rating of each club in each league-season
    end = {}
    for i, g in enumerate(games):
        if g[6] not in CUPS:
            rh, ra, H, dl = pre[i]
            end[(g[6], g[7], g[1])] = rh + dl
            end[(g[6], g[7], g[2])] = ra - dl
    off = {}
    a, b = P['OFFSET_WIN']
    for c, ss in seasons_of.items():
        f = max(first_cup.get(c, 1955), ss[0])
        win = [s for s in ss if f + a <= s <= f + b] or ss[-5:]
        ms = []
        for s in win:
            v = [end[(c, s, t)] for t in members[(c, s)] if (c, s, t) in end]
            if v:
                ms.append(sum(v) / len(v))
        # level in the season the clubs first played in Europe
        v0 = [end[(c, f, t)] for t in members.get((c, f), ()) if (c, f, t) in end]
        base = sum(v0) / len(v0) if v0 else 1500
        off[c] = sum(ms) / len(ms) - base if ms else 0
    return off


# ---------------- goals model ----------------
def fit_c(games, pre, T):
    """log(lambda_home / lambda_away) = D / c, with lambda_home + lambda_away = the league-season's goals per game."""
    sample = [(pre[i][0] - pre[i][1] + pre[i][2], g[3], g[4], T[(COMP2LG[g[6]], g[7])])
              for i, g in enumerate(games) if g[6] in COMP2LG and 1950 <= g[7] <= 2025]
    best = None
    for c in range(150, 501, 5):
        ll = 0.0
        for D, gh, ga, t in sample:
            s = 1 / (1 + math.exp(-D / c))
            lh, la = t * s, t * (1 - s)
            ll += gh * math.log(lh) - lh + ga * math.log(la) - la
        if best is None or ll > best[1]:
            best = (c, ll)
    return best[0]


def pois_probs(lh, la, n=12):
    ph = [math.exp(-lh)]
    pa = [math.exp(-la)]
    for k in range(1, n):
        ph.append(ph[-1] * lh / k)
        pa.append(pa[-1] * la / k)
    w = dr = 0.0
    for i in range(n):
        for j in range(n):
            p = ph[i] * pa[j]
            if i > j:
                w += p
            elif i == j:
                dr += p
    return w, dr


def goal_ratings(rows):
    """Per league-season Poisson fit: log mu_ij = m + home + att_i - def_j, 3 games of league-average prior."""
    teams = sorted({r[0] for r in rows} | {r[1] for r in rows})
    att = {t: 0.0 for t in teams}
    dfn = {t: 0.0 for t in teams}
    tot = sum(r[2] + r[3] for r in rows)
    n = len(rows)
    hg = sum(r[2] for r in rows) / n
    ag = sum(r[3] for r in rows) / n
    m = math.log(max((hg + ag) / 2, 0.2))
    home = math.log(max(hg, 0.1) / max(ag, 0.1)) / 2
    PRIOR = 3
    for _ in range(30):
        for t in teams:
            num, den = 0.0, 0.0
            for h, a, gh, ga in rows:
                if h == t:
                    num += gh
                    den += math.exp(m + home - dfn[a])
                elif a == t:
                    num += ga
                    den += math.exp(m - home - dfn[h])
            att[t] = math.log((num + PRIOR * math.exp(m)) / (den + PRIOR * math.exp(m)))
        for t in teams:
            num, den = 0.0, 0.0
            for h, a, gh, ga in rows:
                if h == t:
                    num += ga
                    den += math.exp(m - home + att[a])
                elif a == t:
                    num += gh
                    den += math.exp(m + home + att[h])
            dfn[t] = -math.log((num + PRIOR * math.exp(m)) / (den + PRIOR * math.exp(m)))
        ma = sum(att.values()) / len(teams)
        md = sum(dfn.values()) / len(teams)
        for t in teams:
            att[t] -= ma
            dfn[t] -= md
        m += ma - md
    return att, dfn, home


# ---------------- standings ----------------
def table(rows, three):
    st = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])   # P W D L GF GA
    for h, a, gh, ga in rows:
        for t, f, ag in ((h, gh, ga), (a, ga, gh)):
            x = st[t]
            x[0] += 1
            x[4] += f
            x[5] += ag
            x[1 if f > ag else 2 if f == ag else 3] += 1
    out = []
    for t, x in st.items():
        pts = x[1] * (3 if three else 2) + x[2]
        out.append((t, x, pts))
    out.sort(key=lambda r: (-r[2], -(r[1][4] - r[1][5]), -r[1][4], r[0]))
    return out


def slug(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r"[^a-z0-9]+", '-', s.lower()).strip('-')


def main():
    games = load()
    members, prev, seasons_of, hfa, neutral = prepare(games)
    offset = {}
    for p in range(P['PASSES']):
        R, pre, br = run(games, members, prev, seasons_of, hfa, neutral, offset, record=True)
        step = league_offsets(games, pre, members, seasons_of)
        offset = {k: offset.get(k, 0) + v for k, v in step.items()}
        print(f'pass {p}: brier {br:.5f}', {COMP2LG[c]: round(offset[c]) for c in COMP2LG})
    R, pre, br = run(games, members, prev, seasons_of, hfa, neutral, offset, record=True)
    print(f'final brier {br:.5f}')

    # ---- the published set ----
    def pub(g):
        return g[6] in COMP2LG and g[7] >= FIRST_PUBLISHED[COMP2LG[g[6]]]
    big = set()
    for g in games:
        if pub(g):
            big |= {g[1], g[2]}
    club_lg = {}
    for g in games:
        if pub(g):
            club_lg[g[1]] = club_lg[g[2]] = COMP2LG[g[6]]
    # goals per game per league-season
    gg = collections.defaultdict(lambda: [0, 0])
    for g in games:
        if g[6] in COMP2LG:
            x = gg[(COMP2LG[g[6]], g[7])]
            x[0] += g[3] + g[4]
            x[1] += 1
    T = {k: v[0] / v[1] for k, v in gg.items()}
    c = fit_c(games, pre, T)
    print('Elo per log goal ratio c =', c)

    # ids
    def disp(ident):
        n = re.sub(r' \([^)]*\)$', '', ident)
        return DISPLAY.get(n, n)
    others = {}
    ids = {}
    for t in sorted(big, key=disp):
        b = slug(disp(t))
        k = b
        n = 2
        while k in ids.values():
            k = f'{b}-{n}'
            n += 1
        ids[t] = k
    teams = sorted(big, key=lambda t: disp(t))
    tix = {t: i for i, t in enumerate(teams)}

    def oid(t):
        if t in tix:
            return tix[t]
        if t not in others:
            others[t] = len(teams) + len(others)
        return others[t]

    # ---- per league-season data ----
    lgseason = {}
    team_seasons = {}
    by_ls = collections.defaultdict(list)
    for i, g in enumerate(games):
        if pub(g):
            by_ls[(COMP2LG[g[6]], g[7])].append(i)
    end_elo = {}
    start_elo = {}
    for i, g in enumerate(games):
        rh, ra, H, dl = pre[i]
        # season key for every game: league season, or July-June for cups
        s = g[7]
        for t, r0, r1 in ((g[1], rh, rh + dl), (g[2], ra, ra - dl)):
            if t in tix:
                k = (t, s)
                if k not in start_elo:
                    start_elo[k] = r0
                end_elo[k] = r1
    for (lg, s), ix in sorted(by_ls.items()):
        rows = [(games[i][1], games[i][2], games[i][3], games[i][4]) for i in ix]
        tb = table(rows, s >= THREE_POINTS[lg])
        att, dfn, home = goal_ratings(rows)
        ends = [end_elo[(t, s)] for t, _, _ in tb]
        lmean = sum(ends) / len(ends)
        net = {t: att[t] + dfn[t] for t, _, _ in tb}
        for pos, (t, x, pts) in enumerate(tb, 1):
            team_seasons[(t, s)] = dict(lg=lg, pos=pos, n=len(tb), p=x[0], w=x[1], d=x[2], l=x[3], gf=x[4], ga=x[5],
                                        pts=pts, e0=start_elo[(t, s)], e1=end_elo[(t, s)], att=att[t], dfn=dfn[t],
                                        g=lmean + c * net[t])
        lgseason[(lg, s)] = dict(T=T[(lg, s)], hfa=hfa[(LEAGUES[lg][0], s)], n=len(tb), mean=lmean,
                                 champ=tb[0][0], games=len(ix))

    # ---- European results per team-season (cup games) ----
    cup_rec = collections.defaultdict(lambda: collections.Counter())
    finals = {}
    for i, g in enumerate(games):
        if g[6] in CUPS and (g[1] in tix or g[2] in tix):
            for t in (g[1], g[2]):
                if t in tix:
                    cup_rec[(t, g[7])][g[6]] += 1
            if i in neutral:
                finals[(g[6], g[7])] = i

    # ---- write games per league ----
    os.makedirs(OUT, exist_ok=True)
    per = collections.defaultdict(list)
    for i, g in enumerate(games):
        if not (pub(g) or (g[6] in CUPS and (g[1] in tix or g[2] in tix))):
            continue
        rh, ra, H, dl = pre[i]
        lgk = COMP2LG.get(g[6])
        if lgk:
            t = T[(lgk, g[7])]
        else:
            t = 2.7
        D = rh - ra + H
        sg = 1 / (1 + math.exp(-D / c))
        pw, pd = pois_probs(t * sg, t * (1 - sg))
        row = [day(g[0]), oid(g[1]), oid(g[2]), g[3], g[4], CUPS.get(g[6], 0), {'F': 0, 'E': 1, 'P': 2}[g[5]],
               round(rh), round(ra), round(dl, 1), round(pw * 1000), round(pd * 1000), 1 if i in neutral else 0, g[7]]
        if lgk:
            per[lgk].append(row)
        else:
            for lg2 in {club_lg[t2] for t2 in (g[1], g[2]) if t2 in club_lg}:
                per[lg2].append(row)
    for lg, rows in per.items():
        rows.sort(key=lambda r: r[0])
        with open(os.path.join(OUT, f'games-{lg}.json'), 'w', encoding='utf-8') as f:
            json.dump(rows, f, separators=(',', ':'))
        print(lg, len(rows), 'games')

    # ---- clubs.json ----
    tout = []
    for t in teams:
        n = disp(t)
        lg = club_lg[t]
        tout.append(dict(id=ids[t], nm=n, lg=lg, c1=COLORS.get(n, COUNTRY_COLOR[lg]), sv=t))
    oth = [None] * len(others)
    for t, i in others.items():
        oth[i - len(teams)] = disp(t) + (' (' + re.search(r'\(([^)]*)\)$', t).group(1) + ')' if re.search(r'\(([^)]*)\)$', t) else '')
    srows = []
    for (t, s), x in sorted(team_seasons.items(), key=lambda kv: (kv[0][1], tix[kv[0][0]])):
        cr = cup_rec.get((t, s), {})
        srows.append([tix[t], s, x['pos'], x['n'], x['p'], x['w'], x['d'], x['l'], x['gf'], x['ga'], x['pts'],
                      round(x['e0']), round(x['e1']), round(x['att'], 3), round(x['dfn'], 3), round(x['g']),
                      cr.get('UEFA CL', 0), cr.get('UEFA EL', 0)])
    lsout = {f'{lg}|{s}': [round(v['T'], 3), round(v['hfa'], 1), v['n'], round(v['mean']), tix[v['champ']], v['games']]
             for (lg, s), v in lgseason.items()}
    fin = []
    for (comp, s), i in sorted(finals.items(), key=lambda kv: kv[0][1]):
        g = games[i]
        fin.append([CUPS[comp], s, oid(g[1]), oid(g[2]), g[3], g[4], {'F': 0, 'E': 1, 'P': 2}[g[5]]])
    # mean Elo of each league by season (all clubs in it), for the league-strength chart
    lgmean = {}
    for (comp, s), mem in members.items():
        if comp in COMP2LG:
            v = [end_elo[(t, s)] for t in mem if (t, s) in end_elo]
            if v:
                lgmean[f'{COMP2LG[comp]}|{s}'] = round(sum(v) / len(v))
    # era level: the average of the five league means each season, smoothed over five seasons
    raw_era = {}
    for s in range(1888, 2030):
        v = [lgmean[f'{lg}|{s}'] for lg in LEAGUES if f'{lg}|{s}' in lgmean]
        if v:
            raw_era[s] = sum(v) / len(v)
    era = {}
    for s in raw_era:
        w = [raw_era[t] for t in range(s - 2, s + 3) if t in raw_era]
        era[s] = round(sum(w) / len(w))
    with open(os.path.join(OUT, 'clubs.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(teams=tout, others=oth, seasons=srows, ls=lsout, finals=fin, lgmean=lgmean, era=era), f,
                  ensure_ascii=False, separators=(',', ':'))
    last = max(g[0] for g in games)
    # environment for the simulator: goals per game, last five seasons of the big five
    recent = [v for (lg, s), v in T.items() if s >= 2021]
    meta = dict(K=P['K'], REG=P['REG'], c=c, d0=str(D0), lastDate=str(last), Tmodern=round(sum(recent) / len(recent), 3),
                offsets={COMP2LG[k]: round(v) for k, v in offset.items() if k in COMP2LG}, brier=round(br, 5),
                firstSeason={k: FIRST_PUBLISHED[k] for k in LEAGUES}, lastSeason=max(s for (_, s) in lgseason),
                leagues={k: v[1] for k, v in LEAGUES.items()}, nclubs=len(R), ngames=len(games))
    with open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=0)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == '__main__':
    main()
