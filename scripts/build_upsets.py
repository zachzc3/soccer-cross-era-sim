"""Biggest upsets (lowest pregame win chance for the winner) and the underdog's win share by season.

python -I scripts/build_upsets.py     (needs games-*.json, clubs.json, nations.json) -> upsets.json
"""
import json, datetime, collections

C = json.load(open('clubs.json', encoding='utf-8'))
NA = json.load(open('nations.json', encoding='utf-8'))
NT = len(C['teams'])
G = {}
for lg in ('eng', 'esp', 'ger', 'ita', 'fra'):
    for g in json.load(open(f'games-{lg}.json', encoding='utf-8')):
        G[tuple(g[:5])] = g
D0 = datetime.date(1888, 1, 1)


def season(n):
    d = D0 + datetime.timedelta(days=n)
    return d.year if d.month >= 7 else d.year - 1


def chance(g):
    pw, pd = g[10] / 1000, g[11] / 1000
    if g[3] > g[4]:
        return pw
    if g[4] > g[3]:
        return 1 - pw - pd
    return None


club = []
share = collections.defaultdict(lambda: [0, 0])
for g in G.values():
    p = chance(g)
    if g[5] == 0:
        lg = C['teams'][g[1]]['lg'] if g[1] < NT else None
        if p is not None:
            x = share[f'{lg}|{g[13]}']
            x[0] += p < 0.5 - 1e-9 and 1 or 0
            x[1] += 1
    if p is not None and p < 0.2:
        club.append(g[:12] + [round(p * 1000), g[13]])


def keep(rows, year, teams, per_team):
    """The 400 lowest chances overall, the 150 lowest since 1945, 1992 and 2010 (the page's start-year filter),
    and each team's own lowest, so the team filter has rows for every club."""
    rows.sort(key=lambda g: g[12])
    out = {id(g): g for g in rows[:400]}
    for y0 in (1945, 1992, 2010):
        for g in [g for g in rows if year(g) >= y0][:150]:
            out[id(g)] = g
    n = collections.Counter()
    for g in rows:
        for t in (g[1], g[2]):
            if t in teams and n[t] < per_team:
                n[t] += 1
                out[id(g)] = g
    return sorted(out.values(), key=lambda g: g[12])


club_rows = keep(club, lambda g: (D0 + datetime.timedelta(days=g[0])).year, set(range(NT)), 15)
nat = []
for g in NA['games']:
    p = chance(g)
    if p is not None and p < 0.15:
        nat.append(g[:12] + [round(p * 1000)])
N0 = datetime.date(1872, 1, 1)
nat_rows = keep(nat, lambda g: (N0 + datetime.timedelta(days=g[0])).year, set(range(len(NA['names']))), 10)
json.dump(dict(c=club_rows, n=nat_rows, share={k: [v[0], v[1]] for k, v in share.items()}),
          open('upsets.json', 'w', encoding='utf-8'), separators=(',', ':'))
print(len(club), len(nat), 'kept', len(club_rows), len(nat_rows))
