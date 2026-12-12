"""Club logos from ESPN's public logo CDN (as on the NFL and college football sites): trademarks of the clubs,
shown small for identification only.

python -I scripts/fetch_logos.py ids      # ESPN's team ids per season and league -> raw/logos/espn_teams.json
python -I scripts/fetch_logos.py match    # match to clubs.json, download, shrink to 64 px -> logos/<club id>.png, logos.json

ESPN's season lists start around 2001, so clubs last in a top flight before then mostly have no logo; the page
falls back to the club's colour.
"""
import json, os, sys, time, urllib.request, io

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
UA = 'cross-era-sim-builder/1.0 (static site data build)'
RAW = 'raw/logos'
LEAGUES = {'eng': ['eng.1', 'eng.2', 'eng.3'], 'esp': ['esp.1', 'esp.2'], 'ger': ['ger.1', 'ger.2'],
           'ita': ['ita.1', 'ita.2'], 'fra': ['fra.1', 'fra.2']}


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:
            print('retry', url, e, file=sys.stderr)
            time.sleep(3 + 5 * k)
    return None


def ids():
    out = {}
    path = os.path.join(RAW, 'espn_teams.json')
    if os.path.exists(path):
        out = json.load(open(path, encoding='utf-8'))
    for lg, codes in LEAGUES.items():
        for code in codes:
            for season in range(2001, 2027):
                b = get(f'https://sports.core.api.espn.com/v2/sports/soccer/leagues/{code}/seasons/{season}/teams?limit=60')
                time.sleep(0.5)
                if not b:
                    continue
                for it in json.loads(b).get('items', []):
                    tid = it['$ref'].split('/teams/')[1].split('?')[0]
                    if tid in out:
                        continue
                    t = get(f'https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/teams/{tid}')
                    time.sleep(0.5)
                    if not t:
                        continue
                    team = json.loads(t).get('team', {})
                    out[tid] = dict(lg=lg, name=team.get('displayName'), short=team.get('shortDisplayName'),
                                    loc=team.get('location'), logo=bool(team.get('logos')))
                    print(lg, code, season, tid, out[tid]['name'], flush=True)
                json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(out), 'teams')


def match():
    from namematch import norm
    from PIL import Image
    C = json.load(open('clubs.json', encoding='utf-8'))
    E = json.load(open(os.path.join(RAW, 'espn_teams.json'), encoding='utf-8'))
    manual = json.load(open('scripts/logo_manual.json', encoding='utf-8'))
    os.makedirs('logos', exist_ok=True)
    found = {}
    for t in C['teams']:
        if t['id'] in manual:
            found[t['id']] = manual[t['id']]
            continue
        mine = norm(t['nm'])
        best = None
        for tid, e in E.items():
            if e['lg'] != t['lg'] or not e['logo']:
                continue
            for nm in (e['name'], e['short'], e['loc']):
                if nm and norm(nm) == mine:
                    best = tid
            if best:
                break
        if best:
            found[t['id']] = best
    have = {}
    for cid, tid in found.items():
        if not tid:
            continue
        dst = f'logos/{cid}.png'
        if not os.path.exists(dst):
            b = get(f'https://a.espncdn.com/i/teamlogos/soccer/500/{tid}.png')
            time.sleep(0.3)
            if not b:
                continue
            im = Image.open(io.BytesIO(b)).convert('RGBA')
            im.thumbnail((64, 64), Image.LANCZOS)
            im.save(dst, optimize=True)
        have[cid] = tid
    json.dump(sorted(have), open('logos.json', 'w', encoding='utf-8'), separators=(',', ':'))
    miss = [t['nm'] for t in C['teams'] if t['id'] not in have]
    print(len(have), 'logos;', len(miss), 'without:', ', '.join(miss[:80]))


if __name__ == '__main__':
    {'ids': ids, 'match': match}[sys.argv[1]]()
