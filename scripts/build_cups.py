"""Cup finals: the five domestic cups and the UEFA club competitions, from English Wikipedia's lists of finals
(CC BY-SA 4.0), read through the MediaWiki API (action=parse, generic User-Agent) into raw/cups/<title>.json.

python -I scripts/build_cups.py raw/cups     -> cups.json (needs clubs.json)

Each final: [season (year it began), winner, winner club index or -1, runner-up, index or -1, score, venue, note]
Two-legged finals and replays keep each game's score, joined by ", ". Footnote marks are dropped; a level score
went to extra time, a replay, away goals or penalties (the note says which where the page's symbol shows it).
"""
import json, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikitables import tables
from namematch import norm

SRC = sys.argv[1]
C = json.load(open('clubs.json', encoding='utf-8'))
TEAMS = C['teams']

COMPS = [  # key, file, name, league (for name matching first), kind
    ('fa', 'List_of_FA_Cup_finals', 'FA Cup', 'eng', 'dom'),
    ('cdr', 'List_of_Copa_del_Rey_finals', 'Copa del Rey', 'esp', 'dom'),
    ('dfb', 'List_of_DFB-Pokal_finals', 'DFB-Pokal', 'ger', 'dom'),
    ('ci', 'List_of_Coppa_Italia_finals', 'Coppa Italia', 'ita', 'dom'),
    ('cdf', 'List_of_Coupe_de_France_finals', 'Coupe de France', 'fra', 'dom'),
    ('ec', 'List_of_European_Cup_and_UEFA_Champions_League_finals', 'European Cup / Champions League', None, 'eur'),
    ('cwc', "List_of_UEFA_Cup_Winners'_Cup_finals", "Cup Winners' Cup", None, 'eur'),
    ('fairs', 'Inter-Cities_Fairs_Cup', 'Inter-Cities Fairs Cup', None, 'eur'),
    ('uc', 'List_of_UEFA_Cup_and_Europa_League_finals', 'UEFA Cup / Europa League', None, 'eur'),
    ('ecl', 'List_of_UEFA_Conference_League_finals', 'Conference League', None, 'eur'),
]

# names on the lists -> club ids, where token matching misses or picks the wrong club
ALIAS = {
    'madrid fc': 'real-madrid', 'madrid': 'real-madrid', 'real madrid': 'real-madrid',
    'athletic bilbao': 'athletic-club', 'athletic club': 'athletic-club', 'español': 'espanyol',
    'espanyol': 'espanyol', 'atlético madrid': 'atletico-madrid', 'atlético aviación': 'atletico-madrid',
    'barcelona': 'fc-barcelona', 'barcelona xi': 'fc-barcelona', 'fc barcelona': 'fc-barcelona',
    'inter milan': 'inter-milan', 'internazionale': 'inter-milan', 'ambrosiana-inter': 'inter-milan',
    'milan': 'ac-milan', 'ac milan': 'ac-milan', 'roma': 'as-roma', 'as roma': 'as-roma',
    'paris saint-germain': 'paris-saint-germain', 'psg': 'paris-saint-germain',
    'rc paris': 'racing-paris', 'racing paris': 'racing-paris', 'racing club de paris': 'racing-paris',
    'fc sochaux': 'sochaux', 'olympique de marseille': 'marseille', 'olympique lyonnais': 'lyon',
    'bayern munich': 'bayern-munich', 'fc bayern munich': 'bayern-munich', '1. fc köln': '1-fc-koln',
    'borussia mönchengladbach': 'borussia-monchengladbach', 'hamburger sv': 'hamburger-sv',
    'manchester united': 'manchester-united', 'manchester city': 'manchester-city',
    'tottenham hotspur': 'tottenham-hotspur', 'wolverhampton wanderers': 'wolverhampton-wanderers',
    'sunderland': 'sunderland', 'newcastle united': 'newcastle-united', 'west ham united': 'west-ham-united',
    'sheffield wednesday': 'sheffield-wednesday', 'the wednesday': 'sheffield-wednesday',
    'small heath': 'birmingham-city', 'woolwich arsenal': 'arsenal', 'newton heath': 'manchester-united',
    'sevilla': 'sevilla', 'valencia': 'valencia', 'real betis': 'real-betis', 'betis': 'real-betis',
    'real sociedad': 'real-sociedad', 'real zaragoza': 'real-zaragoza', 'zaragoza': 'real-zaragoza',
    'deportivo la coruña': 'deportivo-la-coruna', 'celta vigo': 'celta-vigo', 'real unión': None,
    'juventus': 'juventus', 'torino': 'torino', 'napoli': 'napoli', 'lazio': 'lazio', 'fiorentina': 'fiorentina',
    'sampdoria': 'sampdoria', 'genoa': 'genoa', 'parma': 'parma', 'bologna': 'bologna', 'atalanta': 'atalanta',
    'schalke 04': 'fc-schalke-04', 'werder bremen': 'werder-bremen', 'vfb stuttgart': 'vfb-stuttgart',
    'eintracht frankfurt': 'eintracht-frankfurt', 'borussia dortmund': 'borussia-dortmund',
    'bayer leverkusen': 'bayer-leverkusen', 'bayer 04 leverkusen': 'bayer-leverkusen',
    'kaiserslautern': '1-fc-kaiserslautern', '1. fc kaiserslautern': '1-fc-kaiserslautern',
    'saint-étienne': 'saint-etienne', 'as saint-étienne': 'saint-etienne', 'girondins de bordeaux': 'bordeaux',
    'atlético bilbao': 'athletic-club', 'rcd español': 'espanyol', 'espanya': None, 'español de madrid': None,
    'ambrosiana': 'inter-milan', 'genova': 'genoa', 'meidericher sv': 'msv-duisburg', 'bayer uerdingen': 'kfc-uerdingen',
    'monaco': 'monaco', 'as monaco': 'monaco', 'lille': 'lille', 'lille osc': 'lille', 'lens': 'lens', 'rc lens': 'lens',
}


def fold(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()


ID2I = {t['id']: i for i, t in enumerate(TEAMS)}
NORM = {}
for i, t in enumerate(TEAMS):
    NORM.setdefault((t['lg'], frozenset(norm(t['nm']))), i)
    NORM.setdefault((None, frozenset(norm(t['nm']))), i)


def club_index(name, lg):
    k = name.lower().strip()
    if k in ALIAS:
        return ID2I.get(ALIAS[k], -1) if ALIAS[k] else -1
    toks = frozenset(norm(name))
    if not toks:
        return -1
    for key in ((lg, toks), (None, toks)):
        if key in NORM:
            return NORM[key]
    # one name's tokens a subset of the other's, within the league (e.g. "Hertha BSC" / "Hertha")
    cands = [i for i, t in enumerate(TEAMS) if (lg is None or t['lg'] == lg) and
             (toks <= frozenset(norm(t['nm'])) or frozenset(norm(t['nm'])) <= toks) and len(toks) and
             len(frozenset(norm(t['nm'])))]
    return cands[0] if len(cands) == 1 else -1


def clean_name(s):
    s = re.sub(r'\s*\(\d+\)', '', s)
    s = re.sub(r'\s*\((?:Level|D)\s*\d[^)]*\)', '', s)
    s = re.sub(r'\s*\((?:II|III|IV|V|am\.)\)', '', s)
    s = re.sub(r'[‡†§#¤\*\^]+', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def season_key(s):
    s = s.strip()
    m = re.match(r'(\d{4})\s*[–-]\s*\d{2,4}', s)
    if m:
        return int(m.group(1))
    m = re.search(r'(\d{1,2})\s+([A-Z][a-z]+)\s+(\d{4})', s)
    if m:
        mon = 'January February March April May June July August September October November December'.split()
        mo = mon.index(m.group(2)) + 1 if m.group(2) in mon else 5
        y = int(m.group(3))
        return y if mo >= 7 else y - 1
    m = re.match(r'(\d{4})\b', s)        # "1932", or "1910 UECF" when two federations held finals
    if m:
        return int(m.group(1)) - 1      # a cup named by one year was decided in its spring
    return None


def col(head, *names):
    for n in names:
        for i, h in enumerate(head):
            if h.lower().startswith(n):
                return i
    return None


def note_of(score):
    if '*' in score or '†' in score or 'a.e.t' in score or 'aet' in score:
        return 'aet'
    return ''


def parse(key, fname, lg):
    h = json.load(open(os.path.join(SRC, fname + '.json'), encoding='utf-8'))['parse']['text']['*']
    for t in tables(h):
        head = [c[0] for c in t[0]]
        cw = col(head, 'winner', 'champion')
        cr = col(head, 'runner')
        cs = col(head, 'score', 'result')
        if cw is None or cr is None or cs is None:
            continue
        csea = col(head, 'season', 'date', 'year')
        cv = col(head, 'venue')
        out = []
        for r in t[1:]:
            cells = [c[0] for c in r]
            if len(cells) <= max(cw, cr, cs):
                continue
            w, ru, sc = cells[cw], cells[cr], cells[cs]
            if w == ru or not re.search(r'\d', sc) or 'not played' in w.lower():
                continue
            s = season_key(cells[csea]) if csea is not None else None
            if s is None:
                continue
            venue = cells[cv] if cv is not None and cv < len(cells) else ''
            out.append([s, clean_name(w), clean_name(ru), re.sub(r'\s*\[.*?\]', '', sc).strip(), venue, note_of(sc)])
        # merge legs, replays and an aggregate row of one final
        fin = []
        for s, w, ru, sc, v, nt in out:
            scs = re.sub(r'[‡†§#\*]+', '', sc).strip()
            if fin and fin[-1][0] == s and {fin[-1][1], fin[-1][3]} == {w, ru}:
                f = fin[-1]
                f[5] = f[5] + ', ' + (scs if v else 'agg. ' + scs)
                if v and v not in f[6].split('; '):
                    f[6] = f[6] + '; ' + v
                f[7] = f[7] or nt
                continue
            fin.append([s, w, -1, ru, -1, scs, v, nt])
        for f in fin:
            f[2] = club_index(f[1], lg)
            f[4] = club_index(f[3], lg)
        return fin
    return []


def main():
    out = []
    for key, fname, name, lg, kind in COMPS:
        fin = parse(key, fname, lg)
        out.append(dict(k=key, name=name, lg=lg, kind=kind, f=fin))
        miss = sorted({f[1] for f in fin if f[2] < 0} | {f[3] for f in fin if f[4] < 0})
        print(key, len(fin), 'finals', fin[0][0] if fin else '', '-', fin[-1][0] if fin else '',
              '| unmatched:', ', '.join(miss[:40]) if kind == 'dom' else len(miss))
    json.dump(out, open('cups.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
