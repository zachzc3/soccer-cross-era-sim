"""National teams: Elo from every men's international since 1872 (martj42/international_results, CC0).

python -I scripts/build_nations.py raw .     -> nations.json, and adds nation settings to meta.json

Method after the World Football Elo Ratings (eloratings.net): K by match type, a goal-difference
multiplier, 100 Elo of home advantage, no regression between years.
"""
import csv, json, math, os, sys, collections, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import pois_probs, mov

RAW, OUT = sys.argv[1], sys.argv[2]
D0 = datetime.date(1872, 1, 1)
HFA = 100
K60 = {'FIFA World Cup'}
K50 = {'UEFA Euro', 'Copa América', 'African Cup of Nations', 'AFC Asian Cup', 'Gold Cup', 'CONCACAF Championship',
       'Confederations Cup', 'Oceania Nations Cup'}
MAJOR = ['FIFA World Cup', 'UEFA Euro', 'Copa América', 'African Cup of Nations', 'AFC Asian Cup', 'Gold Cup',
         'CONCACAF Championship', 'Confederations Cup', 'Oceania Nations Cup', 'UEFA Nations League']
SKIP = {'CONIFA World Football Cup', 'CONIFA European Football Cup', 'CONIFA Africa Football Cup',
        'CONIFA Asia Cup', 'CONIFA South America Football Cup', 'Island Games', 'Muratti Vase',
        'Inter Games Football Tournament', 'Viva World Cup', 'FIFI Wild Cup', 'ELF Cup', 'UNIFFAC Cup',
        'World Unity Cup', 'Niamh Challenge Cup', 'Corsica Cup', 'Atlantic Heritage Cup', 'Dragon Cup',
        'Benedikt Fontanarosa Cup', 'Mayor\'s Cup', 'Tynwald Hill International Football Tournament',
        'Mauritius Four Nations Cup', 'Kuneitra Cup', 'Coupe de l\'Outre-Mer', 'Coupe de l\'Outre-Mer qualification'}
# a team counts as a national team if it ever played in one of these
QUALIFY = ('FIFA World Cup', 'UEFA Euro', 'Copa América', 'African Cup of Nations', 'AFC Asian Cup', 'Gold Cup',
           'CONCACAF Championship', 'Oceania Nations Cup', 'British Home Championship', 'CFU Caribbean Cup',
           'AFF Championship', 'Gulf Cup', 'SAFF Cup', 'CECAFA Cup', 'COSAFA Cup', 'Olympic Games', 'Nordic Championship')
# successor states carry the rating on; breakaway states start 150 below the state they left
SUCCESSOR = {'Czech Republic': 'Czechoslovakia', 'Serbia': 'Yugoslavia'}
BREAKAWAY = {'Croatia': 'Yugoslavia', 'Slovenia': 'Yugoslavia', 'Bosnia and Herzegovina': 'Yugoslavia',
             'North Macedonia': 'Yugoslavia', 'Montenegro': 'Serbia', 'Kosovo': 'Serbia', 'Slovakia': 'Czechoslovakia',
             'Ukraine': 'Russia', 'Belarus': 'Russia', 'Georgia': 'Russia', 'Armenia': 'Russia',
             'Azerbaijan': 'Russia', 'Kazakhstan': 'Russia', 'Uzbekistan': 'Russia', 'Lithuania': 'Russia',
             'Latvia': 'Russia', 'Estonia': 'Russia', 'Moldova': 'Russia', 'Kyrgyzstan': 'Russia',
             'Tajikistan': 'Russia', 'Turkmenistan': 'Russia'}
# the source files most Soviet matches under "Russia" and a few under "Soviet Union": one team here,
# shown as the Soviet Union for 1924-91 on the site
MERGE = {'Soviet Union': 'Russia', 'CIS': 'Russia'}
# editions decided by a final group whose last-listed match was not the decider
CHAMP_FIX = {('FIFA World Cup', 1950): 'Uruguay'}
START_EARLY, START_LATE = 1500, 1350   # first match before / after 1920


def k_of(t):
    if t in K60:
        return 60
    if t in K50:
        return 50
    if 'qualification' in t or t in ('UEFA Nations League', 'CONCACAF Nations League'):
        return 40
    if t == 'Friendly':
        return 20
    return 30


def main():
    rows = []
    with open(os.path.join(RAW, 'intl', 'results.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['home_score'] in ('', 'NA') or r['tournament'] in SKIP:
                continue
            for k in ('home_team', 'away_team'):
                r[k] = MERGE.get(r[k], r[k])
            rows.append(r)
    shoot = {}
    with open(os.path.join(RAW, 'intl', 'shootouts.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            shoot[(r['date'], r['home_team'], r['away_team'])] = r['winner']
    nations = set()
    for r in rows:
        if r['tournament'].replace(' qualification', '') in QUALIFY:
            nations |= {r['home_team'], r['away_team']}
    rows = [r for r in rows if r['home_team'] in nations and r['away_team'] in nations]
    rows.sort(key=lambda r: r['date'])
    R, first, handed = {}, {}, set()
    out, ys = [], collections.defaultdict(lambda: collections.Counter())
    gsum = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        y = int(r['date'][:4])
        gsum[y][0] += int(r['home_score']) + int(r['away_score'])
        gsum[y][1] += 1
    T = {}
    for y in gsum:
        w = [gsum[t] for t in range(y - 2, y + 3) if t in gsum]
        T[y] = sum(a for a, b in w) / sum(b for a, b in w)
    names = sorted(nations)
    ix = {n: i for i, n in enumerate(names)}
    tours = sorted({r['tournament'] for r in rows}, key=lambda t: (t != 'Friendly', t))
    tix = {t: i for i, t in enumerate(tours)}
    c = json.load(open(os.path.join(OUT, 'meta.json'), encoding='utf-8'))['c']
    for r in rows:
        d = datetime.date.fromisoformat(r['date'])
        h, a = r['home_team'], r['away_team']
        for t in (h, a):
            if t not in R:
                if t in BREAKAWAY and BREAKAWAY[t] in R and d.year >= 1990:
                    R[t] = R[BREAKAWAY[t]] - 150
                else:
                    R[t] = START_EARLY if d.year < 1920 else START_LATE
                first[t] = d.year
        # a successor taking over (Russia 1992, which also has pre-1917 games): continue from the old team's rating
        for t in (h, a):
            if t in SUCCESSOR and t not in handed and d.year >= 1991 and SUCCESSOR[t] in R:
                R[t] = R[SUCCESSOR[t]]
                handed.add(t)
        gh, ga = int(r['home_score']), int(r['away_score'])
        H = 0 if r['neutral'] == 'TRUE' else HFA
        rh, ra = R[h], R[a]
        e = 1 / (1 + 10 ** (-(rh - ra + H) / 400))
        w = 1 if gh > ga else 0.5 if gh == ga else 0
        dl = k_of(r['tournament']) * mov(gh - ga) * (w - e)
        R[h], R[a] = rh + dl, ra - dl
        sg = 1 / (1 + math.exp(-(rh - ra + H) / c))
        t = T[d.year]
        pw, pd = pois_probs(t * sg, t * (1 - sg))
        sw = shoot.get((r['date'], h, a))
        out.append([(d - D0).days, ix[h], ix[a], gh, ga, tix[r['tournament']], 1 if H == 0 else 0, round(rh), round(ra),
                    round(dl, 1), round(pw * 1000), round(pd * 1000), (1 if sw == h else 2) if sw else 0])
    # successor hand-over: Russia's first rating comes from the Soviet Union, so make sure Russia's
    # early (pre-1917 "Russia") games don't block it: handled by first-seen order above.
    # champions of the major tournaments: the winner of each edition's last match, or the table leader
    # when the edition was a round robin
    champs = []
    by = collections.defaultdict(list)
    lastd = {}
    for i, r in enumerate(rows):
        tn = r['tournament']
        if tn in MAJOR:
            d = datetime.date.fromisoformat(r['date'])
            # an edition is a run of matches with no gap over 120 days, named for the year it began
            if tn not in lastd or (d - lastd[tn][0]).days > 120:
                lastd[tn] = [d, d.year]
            lastd[tn][0] = d
            by[(tn, lastd[tn][1])].append(i)
    for (tn, y), idx in sorted(by.items(), key=lambda kv: kv[0][1]):
        tm = {rows[i]['home_team'] for i in idx} | {rows[i]['away_team'] for i in idx}
        pairs = [frozenset((rows[i]['home_team'], rows[i]['away_team'])) for i in idx]
        rr = len(idx) == len(tm) * (len(tm) - 1) // 2 and len(set(pairs)) == len(idx) and len(tm) > 2
        if rr:
            pts = collections.Counter()
            gd = collections.Counter()
            for i in idx:
                r = rows[i]
                gh, ga = int(r['home_score']), int(r['away_score'])
                pts[r['home_team']] += 2 if gh > ga else 1 if gh == ga else 0
                pts[r['away_team']] += 2 if ga > gh else 1 if gh == ga else 0
                gd[r['home_team']] += gh - ga
                gd[r['away_team']] += ga - gh
            win = max(tm, key=lambda t: (pts[t], gd[t]))
            ru = max(tm - {win}, key=lambda t: (pts[t], gd[t]))
            last = idx[-1]
        else:
            last = idx[-1]
            r = rows[last]
            gh, ga = int(r['home_score']), int(r['away_score'])
            if gh == ga:
                sw = shoot.get((r['date'], r['home_team'], r['away_team']))
                win = sw or r['home_team']
            else:
                win = r['home_team'] if gh > ga else r['away_team']
            ru = r['away_team'] if win == r['home_team'] else r['home_team']
        if (tn, y) in CHAMP_FIX:
            fx = CHAMP_FIX[(tn, y)]
            ru = win if win != fx else ru
            win = fx
        champs.append([tix[tn], y, ix[win], ix[ru], 1 if rr else 0, out[last][0]])
    # nation-years
    nyears = collections.defaultdict(lambda: [0, 0, 0, 0, 0, None, None])
    for row in out:
        y = (D0 + datetime.timedelta(days=row[0])).year
        for side, me, op in ((0, 1, 2), (1, 2, 1)):
            t = row[me]
            x = nyears[(t, y)]
            gf, ga = (row[3], row[4]) if side == 0 else (row[4], row[3])
            x[0 if gf > ga else 1 if gf == ga else 2] += 1
            x[3] += gf
            x[4] += ga
            pre = row[7] if side == 0 else row[8]
            post = pre + (row[9] if side == 0 else -row[9])
            if x[5] is None:
                x[5] = pre
            x[6] = post
    ny = [[t, y] + v[:5] + [round(v[5]), round(v[6])] for (t, y), v in sorted(nyears.items(), key=lambda kv: (kv[0][1], kv[0][0]))]
    with open(os.path.join(OUT, 'nations.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(names=names, tours=tours, games=out, champs=champs, years=ny,
                       T={y: round(v, 3) for y, v in T.items()}, first={ix[t]: y for t, y in first.items()}),
                  f, ensure_ascii=False, separators=(',', ':'))
    m = json.load(open(os.path.join(OUT, 'meta.json'), encoding='utf-8'))
    m['nations'] = dict(HFA=HFA, d0=str(D0), games=len(out), lastDate=rows[-1]['date'], teams=len(names),
                        Tmodern=round(sum(T[y] for y in range(2021, 2027) if y in T) / len([y for y in range(2021, 2027) if y in T]), 3))
    json.dump(m, open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    top = sorted(R.items(), key=lambda kv: -kv[1])[:15]
    print(len(out), 'games', len(names), 'teams'); print([(t, round(v)) for t, v in top])
    for ch in champs:
        if tours[ch[0]] in ('Copa América', 'African Cup of Nations', 'AFC Asian Cup', 'Gold Cup') and ch[1] > 1985:
            print(tours[ch[0]], ch[1], names[ch[2]], 'rr' if ch[4] else '')


if __name__ == '__main__':
    main()
