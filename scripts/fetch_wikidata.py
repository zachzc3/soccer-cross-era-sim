"""Wikidata (CC0) lookups: club items, managers, stadiums, rivalries.

python -I scripts/fetch_wikidata.py clubs        # clubs.json -> raw/wd/club_qids.json (search + check; slow, unused)
python -I scripts/fetch_wikidata.py match        # raw/wd/allclubs.csv (from allclubs.rq) -> raw/wd/club_qids.json
python -I scripts/fetch_wikidata.py facts        # SPARQL: managers, venues, rivalries -> raw/wd/*.csv
Requests are spaced out, at most 25 ids per entity request, with a generic User-Agent.
"""
import json, os, sys, time, urllib.parse, urllib.request

UA = 'cross-era-sim-builder/1.0 (static site data build)'
API = 'https://www.wikidata.org/w/api.php'
SPARQL = 'https://query.wikidata.org/sparql'
RAW = 'raw/wd'
FOOTBALL_CLUB = {'Q476028', 'Q103229495', 'Q15944511', 'Q847017', 'Q1194951', 'Q28140340'}
COUNTRY = {'eng': {'Q21', 'Q145', 'Q25', 'Q174193'}, 'esp': {'Q29'}, 'ger': {'Q183'}, 'ita': {'Q38'}, 'fra': {'Q142', 'Q235'}}
LANG = {'eng': 'en', 'esp': 'es', 'ger': 'de', 'ita': 'it', 'fra': 'fr'}
# looked up by hand where the search picks the wrong item
MANUAL = {
    'arsenal': 'Q9617', 'chelsea': 'Q9616', 'liverpool': 'Q1130849', 'everton': 'Q5794', 'manchester-united': 'Q18656',
    'manchester-city': 'Q50602', 'tottenham-hotspur': 'Q18741', 'real-madrid': 'Q8682', 'fc-barcelona': 'Q7156',
    'atletico-madrid': 'Q8701', 'bayern-munich': 'Q15789', 'borussia-dortmund': 'Q41420', 'juventus': 'Q1422',
    'ac-milan': 'Q1543', 'inter-milan': 'Q631', 'as-roma': 'Q2739', 'napoli': 'Q2641', 'lazio': 'Q2609',
    'paris-saint-germain': 'Q483020', 'marseille': 'Q132885', 'lyon': 'Q704',
    'deportivo-la-coruna': 'Q8760', 'troyes': 'Q501693', 'wimbledon-fc': 'Q19482', 'racing-paris': 'Q982889',
    'accrington': 'Q580259', 'stade-francais': 'Q1474354', 'sunderland': 'Q18739', 'monaco': 'Q180305',
    'andrea-doria': None, 'atletico-tetuan': None, 'ca-paris': None, 'vfb-leipzig': None,
    'athletic-club': 'Q8687', 'valencia': 'Q10333', 'sevilla': 'Q10329', 'real-betis': 'Q8723',
}


def get(url, accept='application/json', data=None):
    req = urllib.request.Request(url, data=data, headers={'User-Agent': UA, 'Accept': accept})
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read().decode('utf-8')
        except Exception as e:
            print('retry', k, e, file=sys.stderr)
            time.sleep(30 * (k + 1))
    raise RuntimeError(url)


def api(**p):
    p['format'] = 'json'
    time.sleep(1.5)
    return json.loads(get(API + '?' + urllib.parse.urlencode(p)))


def entities(ids):
    out = {}
    ids = list(ids)
    for i in range(0, len(ids), 25):
        d = api(action='wbgetentities', ids='|'.join(ids[i:i + 25]), props='claims|labels|sitelinks', languages='en')
        out.update(d.get('entities', {}))
    return out


def claim_ids(e, p):
    return [c['mainsnak'].get('datavalue', {}).get('value', {}).get('id') for c in e.get('claims', {}).get(p, [])]


def clubs():
    C = json.load(open('clubs.json', encoding='utf-8'))
    path = os.path.join(RAW, 'club_qids.json')
    have = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    todo = [t for t in C['teams'] if t['id'] not in have]
    for t in todo:
        if t['id'] in MANUAL:
            have[t['id']] = MANUAL[t['id']]
            continue
        raw = t['sv'].rsplit(' (', 1)[0]
        cands = []
        for q, lang in ((t['nm'], 'en'), (raw, 'en'), (t['nm'], LANG[t['lg']])):
            for x in api(action='wbsearchentities', search=q, language=lang, type='item', limit=7).get('search', []):
                if x['id'] not in cands:
                    cands.append(x['id'])
        best = None
        if cands:
            es = entities(cands)
            for q in cands:
                e = es.get(q, {})
                if set(claim_ids(e, 'P31')) & FOOTBALL_CLUB and set(claim_ids(e, 'P17')) & COUNTRY[t['lg']]:
                    best = q
                    break
        have[t['id']] = best
        print(t['nm'], best, flush=True)
        json.dump(have, open(path, 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
    json.dump(have, open(path, 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
    print('missing:', [k for k, v in have.items() if not v])


def match():
    """Match clubs to the Wikidata clubs of their country (raw/wd/allclubs.csv, from allclubs.rq) by name."""
    import csv, collections
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from namematch import norm
    C = json.load(open('clubs.json', encoding='utf-8'))
    cc = {'Q145': 'eng', 'Q21': 'eng', 'Q25': 'eng', 'Q29': 'esp', 'Q183': 'ger', 'Q38': 'ita', 'Q142': 'fra', 'Q235': 'fra'}
    wd = collections.defaultdict(lambda: [set(), set(), 0, set()])
    for r in csv.DictReader(open(os.path.join(RAW, 'allclubs.csv'), encoding='utf-8')):
        q = r['club'].rsplit('/', 1)[1]
        x = wd[q]
        x[0] |= {r['en'], r['native']} - {''}
        x[1].add(cc[r['country'].rsplit('/', 1)[1]])
        x[2] = int(r['links'])
    out = {}
    for t in C['teams']:
        if t['id'] in MANUAL:
            out[t['id']] = MANUAL[t['id']]
            continue
        mine = [norm(t['nm']), norm(t['sv'].rsplit(' (', 1)[0])]
        best = (0, 0, None, '')
        for q, (labels, lgs, links, _) in wd.items():
            if t['lg'] not in lgs:
                continue
            for lab in labels:
                b = norm(lab)
                for a in mine:
                    j = len(a & b) / len(a | b) if a | b else 0
                    if (j, links) > best[:2]:
                        best = (j, links, q, lab)
        out[t['id']] = best[2] if best[0] >= 0.5 else None
        print(f"{t['nm']}\t{best[3]}\t{best[2]}\t{best[0]:.2f}\t{best[1]}")
    json.dump(out, open(os.path.join(RAW, 'club_qids.json'), 'w', encoding='utf-8'), indent=0, ensure_ascii=False)


def sparql(q, out):
    time.sleep(2)
    if ONLY and out not in ONLY:
        return
    txt = get(SPARQL, 'text/csv', urllib.parse.urlencode({'query': q}).encode())
    open(os.path.join(RAW, out), 'w', encoding='utf-8').write(txt)
    print(out, txt.count('\n'), 'rows')


def facts():
    qids = [q for q in json.load(open(os.path.join(RAW, 'club_qids.json'), encoding='utf-8')).values() if q]
    vals = ' '.join('wd:' + q for q in sorted(set(qids)))
    # head coaches: on the club (P286) and on the person (P6087 coach of sports team)
    sparql(f'''SELECT ?club ?coach ?coachLabel ?start ?end ?role ?src WHERE {{
  VALUES ?club {{ {vals} }}
  {{ ?club p:P286 ?st . ?st ps:P286 ?coach . BIND("club" AS ?src) }}
  UNION
  {{ ?coach p:P6087 ?st . ?st ps:P6087 ?club . BIND("person" AS ?src) OPTIONAL {{ ?st pq:P2868 ?role }} OPTIONAL {{ ?st pq:P39 ?role }} }}
  OPTIONAL {{ ?st pq:P580 ?start }} OPTIONAL {{ ?st pq:P582 ?end }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,de,es,it,fr". }}
}}''', 'coaches.csv')
    sparql(f'''SELECT ?club ?venue ?venueLabel ?start ?end ?coord ?cap ?opened ?closed WHERE {{
  VALUES ?club {{ {vals} }}
  ?club p:P115 ?st . ?st ps:P115 ?venue .
  OPTIONAL {{ ?st pq:P580 ?start }} OPTIONAL {{ ?st pq:P582 ?end }}
  OPTIONAL {{ ?venue wdt:P625 ?coord }} OPTIONAL {{ ?venue wdt:P1083 ?cap }}
  OPTIONAL {{ ?venue wdt:P1619 ?opened }} OPTIONAL {{ ?venue wdt:P3999 ?closed }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,de,es,it,fr". }}
}}''', 'venues.csv')
    sparql(f'''SELECT ?club ?coord ?inception ?city ?cityLabel WHERE {{
  VALUES ?club {{ {vals} }}
  OPTIONAL {{ ?club wdt:P625 ?coord }} OPTIONAL {{ ?club wdt:P571 ?inception }}
  OPTIONAL {{ ?club wdt:P159 ?city }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,de,es,it,fr". }}
}}''', 'clubinfo.csv')
    sparql(f'''SELECT ?riv ?rivLabel ?club WHERE {{
  VALUES ?club {{ {vals} }}
  ?riv wdt:P1923 ?club .
  ?riv wdt:P31 ?cls .
  VALUES ?cls {{ wd:Q3246109 wd:Q116597750 wd:Q40434727 wd:Q1047113 wd:Q1074458 }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,de,es,it,fr". }}
}}''', 'rivalries.csv')


ONLY = set(sys.argv[2:])   # facts: optionally only these output files

if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True)
    {'clubs': clubs, 'match': match, 'facts': facts}[sys.argv[1]]()
