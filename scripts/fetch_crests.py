"""Crests for the clubs ESPN has no logo for (mostly clubs last in a top flight before about 2001), from the infobox of
each club's English Wikipedia article: the clubs' trademarks, shown small for identification, like the ESPN logos.

python -I scripts/fetch_crests.py      (after fetch_logos.py) -> logos/<club id>.png, adds the ids to logos.json, crests.json

The article is the first Wikipedia search hit for the club's name with its country and "football club" (CREST_TITLE
pins it by hand). Its page_image is taken when it looks like a crest; clubs with none keep their colour.
Wikipedia API calls ask for at most 25 titles at a time.
"""
import io, json, re, sys, time, urllib.parse, urllib.request
from PIL import Image

UA = 'cross-era-sim-builder/1.0 (static site data build)'
API = 'https://en.wikipedia.org/w/api.php?'
COUNTRY = {'eng': 'England', 'esp': 'Spain', 'ger': 'Germany', 'ita': 'Italy', 'fra': 'France'}
CREST_TITLE = {"avignon": "Avignon Football 84", "merida": "CP Mérida", "salamanca": "UD Salamanca", "lleida-esportiu": "Lleida Esportiu", "ancona": "US Ancona 1905", "andrea-doria": "SG Andrea Doria", "compostela": "SD Compostela", "liguria": "AC Liguria", "sampierdarenese": "AC Sampierdarenese", "troyes-savinienne": "AS Troyes-Savinienne"}
NOTLOGO = re.compile(r'^(Flag|Map|Location|Coat_of_arms_of_(?!.*(club|calcio|futbol|football)))|stadium|panorama|aerial|team_photo|squad', re.I)


def api(**p):
    url = API + urllib.parse.urlencode(dict(p, format='json', formatversion=2))
    for k in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60))
            if 'error' in r:
                raise RuntimeError(r['error'].get('code'))
            return r
        except Exception as e:
            print('retry', k + 1, e, file=sys.stderr)
            time.sleep(10 * (k + 1))
    print('GAVE UP', url[:120], file=sys.stderr)
    return {}


C = json.load(open('clubs.json', encoding='utf-8'))
have = set(json.load(open('logos.json', encoding='utf-8')))
miss = [t for t in C['teams'] if t['id'] not in have]
title = {}
for t in miss:
    if t['id'] in CREST_TITLE:
        title[t['id']] = CREST_TITLE[t['id']]
        continue
    r = api(action='query', list='search', srsearch=f"{t['nm']} football club {COUNTRY[t['lg']]}", srlimit=3)
    hits = [h['title'] for h in r.get('query', {}).get('search', [])]
    if hits:
        title[t['id']] = hits[0]
    time.sleep(1)
img = {}
ids = list(title)
for k in range(0, len(ids), 25):
    part = ids[k:k + 25]
    r = api(action='query', titles='|'.join(title[i] for i in part), redirects=1, prop='pageprops', ppprop='page_image|page_image_free').get('query', {})
    back = {}
    for m in r.get('normalized', []) + r.get('redirects', []):
        back[m['to']] = m['from']
    got = {}
    for pg in r.get('pages', []):
        pp = pg.get('pageprops', {})
        f = pp.get('page_image') or pp.get('page_image_free')
        t = pg['title']
        got[t] = f
        while t in back:
            t = back[t]
            got[t] = f
    for i in part:
        f = got.get(title[i])
        if f and not NOTLOGO.search(f):
            img[i] = 'File:' + f.replace('_', ' ')
    time.sleep(1)
files = sorted(set(img.values()))
info = {}
for k in range(0, len(files), 25):
    r = api(action='query', titles='|'.join(files[k:k + 25]), prop='imageinfo', iiprop='url', iiurlheight=96).get('query', {})
    norm = {m['to']: m['from'] for m in r.get('normalized', [])}
    for pg in r.get('pages', []):
        if pg.get('imageinfo'):
            info[norm.get(pg['title'], pg['title'])] = pg['imageinfo'][0]['thumburl']
            info[pg['title']] = pg['imageinfo'][0]['thumburl']
    time.sleep(1)
crests = json.load(open('crests.json', encoding='utf-8')) if __import__('os').path.exists('crests.json') else {}
for i, f in img.items():
    url = info.get(f)
    if not url:
        continue
    try:
        data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60).read()
    except Exception as e:
        print('download failed', i, e, file=sys.stderr)
        continue
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    im.thumbnail((64, 64))
    im.save(f'logos/{i}.png', optimize=True)
    crests[i] = {'article': title[i], 'file': f[5:]}
    time.sleep(0.5)
json.dump(sorted(have | set(crests)), open('logos.json', 'w', encoding='utf-8'), separators=(',', ':'))
json.dump(crests, open('crests.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
nm = {t['id']: t['nm'] for t in miss}
print('crests', len(crests), '| missing before this run', len(miss))
print('none:', [(nm[t['id']], title.get(t['id'])) for t in miss if t['id'] not in crests])
