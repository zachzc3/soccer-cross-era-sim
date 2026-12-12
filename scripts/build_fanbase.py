"""Inputs for the fanbase model: NUTS-3 regions with population, and where each club played.

python -I scripts/build_fanbase.py raw/geo     -> fanbase.json (needs clubs.json, stadiums.json)
Regions: Eurostat GISCO NUTS 2016, 1:20 million (© EuroGeographics for the administrative boundaries),
population on 1 January 2019 from Eurostat demo_r_pjanaggr3 (CC BY 4.0).
England and Wales count as the English league's country (Scotland and Northern Ireland have their own
leagues); the Canary Islands, Ceuta, Melilla and France's overseas regions are left out of the map.
"""
import json, os, sys, datetime

SRC = sys.argv[1]
CC = {'UK': 'eng', 'ES': 'esp', 'DE': 'ger', 'IT': 'ita', 'FR': 'fra'}
DROP = ('UKM', 'UKN', 'ES7', 'ES63', 'ES64', 'FRY')
# clubs with no stadium coordinates in Wikidata: their town (latitude, longitude)
TOWN = {'andrea-doria': (44.41, 8.93), 'liguria': (44.41, 8.93), 'sampierdarenese': (44.41, 8.90),
        'blau-weiss-90-berlin': (52.45, 13.38), 'ca-paris': (48.85, 2.35), 'stade-francais': (48.84, 2.25),
        'cd-leonesa': (42.60, -5.57), 'darwen': (53.698, -2.465), 'glossop-north-end': (53.443, -1.949),
        'excelsior-roubaix': (50.69, 3.18), 'rc-roubaix': (50.69, 3.17), 'fives': (50.63, 3.09),
        'limoges': (45.83, 1.26), 'strasbourg': (48.560, 7.755), 'vfb-leipzig': (51.34, 12.37)}


def main():
    topo = json.load(open(os.path.join(SRC, 'nuts3_2016.json'), encoding='utf-8'))
    obj = list(topo['objects'])[0]
    geoms = []
    for g in topo['objects'][obj]['geometries']:
        p = g['properties']
        nid = p['NUTS_ID']
        if p['CNTR_CODE'] not in CC or nid.startswith(DROP):
            continue
        geoms.append(dict(type=g['type'], arcs=g['arcs'], id=nid, properties=dict(n=p['NAME_LATN'])))
    topo['objects'] = {'r': dict(type='GeometryCollection', geometries=geoms)}
    # keep only the arcs used, renumbered
    used = set()

    def walk(a):
        if isinstance(a, int):
            used.add(a if a >= 0 else ~a)
        else:
            for x in a:
                walk(x)
    for g in geoms:
        walk(g['arcs'])
    order = sorted(used)
    new = {o: i for i, o in enumerate(order)}

    def remap(a):
        if isinstance(a, int):
            return new[a] if a >= 0 else ~new[~a]
        return [remap(x) for x in a]
    for g in geoms:
        g['arcs'] = remap(g['arcs'])
    topo['arcs'] = [topo['arcs'][o] for o in order]
    # population
    d = json.load(open(os.path.join(SRC, 'pop3.json'), encoding='utf-8'))
    inv = {v: k for k, v in d['dimension']['geo']['category']['index'].items()}
    pop = {inv[int(k)]: v for k, v in d['value'].items()}
    ids = {g['id'] for g in geoms}
    # Sardinia's provinces changed in the 2021 NUTS: spread its 2019 total evenly over the 2016 provinces
    sard_new = sum(v for k, v in pop.items() if len(k) == 5 and k.startswith('ITG2') and k not in ids)
    sard_old = [k for k in ids if k.startswith('ITG2') and k not in pop]
    for k in sard_old:
        pop[k] = round(sard_new / len(sard_old))
    regions = [[g['id'], g['properties']['n'], CC[g['id'][:2]], pop.get(g['id'], 0)] for g in geoms]
    missing = [r[0] for r in regions if not r[3]]
    print('regions', len(regions), 'without population', missing)
    # club locations by season, from the stadium spells
    C = json.load(open('clubs.json', encoding='utf-8'))
    S = json.load(open('stadiums.json', encoding='utf-8'))
    d0 = datetime.date(1888, 1, 1)
    loc = {}
    seasons = {}
    for r in C['seasons']:
        seasons.setdefault(r[0], []).append(r[1])
    for ti, t in enumerate(C['teams']):
        rr = S['use'].get(str(ti), [])
        out = []
        for s in range(min(seasons[ti]), max(max(seasons[ti]), 2026) + 1):
            n = (datetime.date(s + 1, 1, 1) - d0).days
            best = None
            for v, a, b in rr:
                if S['v'][v][2] is None:
                    continue
                if a <= n <= b and (best is None or a > best[1]):
                    best = (v, a)
            if best is None:   # outside every dated spell: the nearest spell in time
                cands = [(min(abs(n - a), abs(n - b)), v) for v, a, b in rr if S['v'][v][2] is not None]
                best = (min(cands)[1], 0) if cands else None
            if best:
                ll = (round(S['v'][best[0]][2], 3), round(S['v'][best[0]][3], 3))
            elif t['id'] in TOWN:
                ll = TOWN[t['id']]
            else:
                continue
            if not out or (out[-1][1], out[-1][2]) != ll:
                out.append([s, ll[0], ll[1]])
        if out:
            loc[ti] = out
    print('clubs placed', len(loc), 'of', len(C['teams']))
    json.dump(dict(topo=topo, r=regions, loc=loc), open('fanbase.json', 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
