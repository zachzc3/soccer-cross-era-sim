"""Crests for the clubs ESPN has no logo for (mostly clubs last in a top flight before about 2001), from the infobox of
each club's English Wikipedia article: the clubs' trademarks, shown small for identification, like the ESPN logos.

python -I scripts/fetch_crests.py      (after fetch_logos.py) -> logos/<club id>.png, adds the ids to logos.json, crests.json
python -I scripts/fetch_crests.py others   the same for the European cup opponents (clubs.json 'others', "Name (Country)"),
                                           as logos/o-<slug of the name>.png; the article must share a word with the name
python -I scripts/fetch_crests.py cups     the same for cup finalists outside the five leagues (cups.json names), as logos/c-<slug>.png

The article is the first Wikipedia search hit for the club's name with its country and "football club" (CREST_TITLE
pins it by hand). Its page_image is taken when it looks like a crest; clubs with none keep their colour.
Wikipedia API calls ask for at most 25 titles at a time.
"""
import io, json, re, sys, time, unicodedata, urllib.parse, urllib.request
from PIL import Image

UA = 'cross-era-sim-builder/1.0 (static site data build)'
API = 'https://en.wikipedia.org/w/api.php?'
COUNTRY = {'eng': 'England', 'esp': 'Spain', 'ger': 'Germany', 'ita': 'Italy', 'fra': 'France'}
CREST_TITLE = {"avignon": "Avignon Football 84", "merida": "CP Mérida", "salamanca": "UD Salamanca", "lleida-esportiu": "Lleida Esportiu", "ancona": "US Ancona 1905", "andrea-doria": "SG Andrea Doria", "compostela": "SD Compostela", "liguria": "AC Liguria", "sampierdarenese": "AC Sampierdarenese", "troyes-savinienne": "AS Troyes-Savinienne", "o-agf-denmark": "Aarhus Gymnastikforening", "o-grasshoppers-switzerland": "Grasshopper Club Zürich", "o-olympiakos-piraeus-greece": "Olympiacos F.C.", "o-hradec-kralove-czech-republic": "FC Hradec Králové", "o-kr-iceland": "Knattspyrnufélag Reykjavíkur", "o-hjk-finland": "HJK Helsinki", "o-arge-piteti-romania": "FC Argeș Pitești", "o-oergryte-is-sweden": "Örgryte IS", "o-bk-frem-kobenhavn-denmark": "Boldklubben Frem", "o-kb-koebenhavn-denmark": "Kjøbenhavns Boldklub", "o-hps-helsinki-finland": "Helsingin Palloseura", "o-fcm-bacu-romania": "FCM Bacău", "o-epa-larnaca-cyprus": "EPA Larnaca FC", "o-b1901-nykoebing-denmark": "B.1901", "o-olympiakos-nikosia-cyprus": "Olympiakos Nicosia", "o-naestved-bk-denmark": "Næstved BK", "o-fc-amsterdam-netherlands": "FC Amsterdam", "o-koge-bk-denmark": "Køge Boldklub", "o-holbaek-b-i-denmark": "Holbæk B&I", "o-brann-norway": "SK Brann", "o-sportul-studenesc-romania": "FC Sportul Studențesc București", "o-mjoendalen-if-norway": "Mjøndalen IF", "o-valur-reykjavik-iceland": "Valur (men's football)", "o-diosgyor-hungary": "Diósgyőri VTK", "o-limerick-fc-ireland-republic": "Limerick F.C.", "o-ksc-winterslag-belgium": "K. Winterslag", "o-dnipro-dnipropetrovsk-ukraine": "FC Dnipro", "o-lillestroem-sk-norway": "Lillestrøm SK", "o-fc-wettingen-switzerland": "FC Wettingen", "o-excelsior-mouscron-belgium": "Royal Excelsior Mouscron", "o-stabaek-if-norway": "Stabæk Fotball", "o-bod-glimt-norway": "FK Bodø/Glimt", "o-fk-krivbas-ukraine": "FC Kryvbas Kryvyi Rih", "o-constelacio-andorra": "Constel·lació Esportiva", "o-fk-pobeda-macedonia-fyr": "FK Pobeda", "o-chernomorets-novorossisk-russia": "FC Chernomorets Novorossiysk", "o-pfc-litex-lovech-bulgaria": "PFC Litex Lovech", "o-zalaegerszeg-hungary": "Zalaegerszegi TE", "o-metalurg-zaporizhya-ukraine": "FC Metalurh Zaporizhzhia", "o-cementarnica-skopje-macedonia-fyr": "FK Cementarnica 55", "o-mypa-kouvola-finland": "Myllykosken Pallo −47", "o-nk-kamen-ingrad-velika-croatia": "NK Kamen Ingrad", "o-ae-larisa-greece": "Athlitiki Enosi Larissa F.C.", "o-fk-amkar-perm-russia": "FC Amkar Perm", "o-metalurgi-rustavi-georgia": "FC Metalurgi Rustavi", "o-karabuekspor-turkey": "Kardemir Karabükspor", "o-samax-azerbaijan": "Shamakhi FK", "o-fk-kairat-kazakhstan": "FC Kairat", "o-osmanlispor-fk-turkey": "Osmanlıspor", "o-shkendija-macedonia-fyr": "KF Shkëndija", "o-oestersunds-fk-sweden": "Östersunds FK", "o-fk-illichivets-ukraine": "FC Mariupol", "o-oleksandria-ukraine": "FC Oleksandriya", "o-ks-perparimi-kukes-albania": "FK Kukësi", "o-rigas-fs-latvia": "FK RFS", "o-kpv-kokkola-finland": "Kokkolan Palloveikot", "c-ferencvaros": "Ferencvárosi TC", "c-les-herbiers": "Les Herbiers VF", "c-wanderers": "Wanderers F.C.", "c-racing-de-irun": "Racing Club de Irún", "c-olympique-de-pantin": "Olympique de Pantin", "c-lsv-hamburg": "LSV Hamburg", "c-castilla": "Real Madrid Castilla", "c-blackburn-olympic": "Blackburn Olympic F.C.", "o-ao-aigaleo-greece": "Egaleo F.C.", "o-asa-targu-mure-old-romania": "ASA Târgu Mureș (1962)", "o-debrecen-hungary": "Debreceni VSC", "o-ferencvaros-hungary": "Ferencvárosi TC", "o-halmstad-sweden": "Halmstads BK", "o-mlada-boleslav-czech-republic": "FK Mladá Boleslav", "o-olimpija-slovenia": "NK Olimpija Ljubljana (1945)", "o-ops-oulu-finland": "Oulun Palloseura", "o-rovaniemi-ps-finland": "Rovaniemen Palloseura", "o-tatabanya-fc-hungary": "FC Tatabánya", "o-troms-norway": "Tromsø IL", "o-vardar-skopje-macedonia-fyr": "FK Vardar", "o-viborg-denmark": "Viborg FF", "o-zilina-slovakia": "MŠK Žilina"}
NOTLOGO = re.compile(r'^(Flag|Map|Location|Coat_of_arms_of_(?!.*(club|calcio|futbol|football)))|stadium|panorama|aerial|team_photo|squad|mairie|town_hall|fot[oó]|\d{4}\.jpe?g$', re.I)


def api(**p):
    url = API + urllib.parse.urlencode(dict(p, format='json', formatversion=2))
    for k in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60))
            if 'error' in r:
                raise RuntimeError(r['error'].get('code'))
            return r
        except Exception as e:
            print('retry', k + 1, e, file=sys.stderr, flush=True)
            time.sleep(10 * (k + 1))
    print('GAVE UP', url[:120], file=sys.stderr)
    return {}


def slug(x):
    x = unicodedata.normalize('NFKD', x).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', x).strip('-')


GENERIC = {'fc', 'cf', 'sc', 'ac', 'as', 'sk', 'fk', 'nk', 'club', 'sport', 'sporting', 'de', 'the', 'city', 'united', 'real', 'football', 'calcio', 'afc', 'cd', 'sv', 'vfb', 'vfl', 'kv', 'kfc', 'rc'}
OTHERS = sys.argv[1:] in (['others'], ['cups'])
C = json.load(open('clubs.json', encoding='utf-8'))
have = set(json.load(open('logos.json', encoding='utf-8')))
if sys.argv[1:] == ['cups']:
    names = sorted({nm for c in json.load(open('cups.json', encoding='utf-8')) for f in c['f'] for nm, i in ((f[1], f[2]), (f[3], f[4])) if i < 0})
    miss = [{'id': 'c-' + slug(nm), 'nm': nm, 'co': ''} for nm in names]
    miss = [t for t in miss if t['id'] not in have]
elif OTHERS:
    miss = []
    for o in C['others']:
        m = re.match(r'(.*?) \((.*)\)$', o)
        nm, co = (m.group(1), m.group(2)) if m else (o, '')
        if not re.search(r'\bxi\b|select', nm, re.I):   # city select sides from the Fairs Cup have no crest
            miss.append({'id': 'o-' + slug(o), 'nm': nm, 'co': co})
    miss = [t for t in miss if t['id'] not in have]
else:
    miss = [dict(t, co=COUNTRY[t['lg']]) for t in C['teams'] if t['id'] not in have]
# search hits are cached (raw/crest_search.json) so a rerun after a stall picks up where it stopped
CACHE = 'raw/crest_search.json'
import os
cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
title = {}
CRESTY = re.compile(r'crest|logo|badge|emblem|escudo|wappen|stemma|herb|grb|embl', re.I)
if OTHERS:
    # first, likely titles 25 at a time (far fewer calls than one search each); a page counts when its image is a crest
    cand = {t['id']: [t['nm'], f"{t['nm']} F.C.", f"FC {t['nm']}", f"{t['nm']} FC"] for t in miss if t['id'] not in cache}
    alltitles = sorted({x for v in cand.values() for x in v})
    found = {}
    for k in range(0, len(alltitles), 25):
        part = alltitles[k:k + 25]
        r = api(action='query', titles='|'.join(part), redirects=1, prop='pageprops', ppprop='page_image|page_image_free').get('query', {})
        back = {}
        for m in r.get('normalized', []) + r.get('redirects', []):
            back[m['to']] = m['from']
        for pg in r.get('pages', []):
            pp = pg.get('pageprops', {})
            f = pp.get('page_image') or pp.get('page_image_free')
            if f and CRESTY.search(f):
                t = pg['title']
                found[t] = pg['title']
                while t in back:
                    t = back[t]
                    found[t] = pg['title']
        if k % 250 == 0:
            print('titles', k, 'of', len(alltitles), flush=True)
        time.sleep(1)
    for i, v in cand.items():
        hit = next((found[x] for x in v if x in found), None)
        if hit:
            cache[i] = hit
    print('found by title', sum(1 for i in cand if i in cache), 'of', len(cand), flush=True)
for n, t in enumerate(miss):
    if t['id'] in CREST_TITLE:
        title[t['id']] = CREST_TITLE[t['id']]
        continue
    if n % 25 == 0:
        print('searching', n, 'of', len(miss), flush=True)
        json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    if t['id'] in cache:
        if cache[t['id']]:
            title[t['id']] = cache[t['id']]
        continue
    r = api(action='query', list='search', srsearch=f"{t['nm']} football club {t['co']}", srlimit=3)
    hits = [h['title'] for h in r.get('query', {}).get('search', [])]
    if OTHERS:   # the article must share a distinctive word with the club's name
        words = {w for w in slug(t['nm']).split('-') if len(w) >= 3 and w not in GENERIC} or set(slug(t['nm']).split('-'))
        hits = [h for h in hits if words & set(slug(h).split('-'))]
    cache[t['id']] = hits[0] if hits else ''
    if hits:
        title[t['id']] = hits[0]
    time.sleep(3 if OTHERS else 1)   # the search API rate-limits long runs
json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
print('searched; articles for', len(title), flush=True)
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
# articles with no page image: the first image in the article whose name says crest or logo
for i in [i for i in ids if i not in img]:
    r = api(action='query', titles=title[i], redirects=1, prop='images', imlimit=50).get('query', {})
    for pg in r.get('pages', []):
        for im_ in pg.get('images', []):
            if re.search(r'crest|logo|badge|emblem|escudo|wappen|stemma|herb|grb', im_['title'], re.I) and not re.search(r'commons-logo|wiki|flag|kit|icon', im_['title'], re.I):
                img[i] = im_['title']
                break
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
