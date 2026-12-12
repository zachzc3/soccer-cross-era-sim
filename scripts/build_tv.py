"""TV audiences of football broadcasts from English Wikipedia's most-watched lists (CC BY-SA 4.0).

python -I scripts/build_tv.py raw/tv      -> tv.json
raw/tv holds the API answers for "List of most-watched television broadcasts" (France, Germany, Spain
sections), "List of most watched television broadcasts in the United Kingdom", "... in the United States"
and "... in Canada" (fetched through the MediaWiki API, generic User-Agent).
"""
import json, os, re, sys, glob

FOOT = re.compile(r'(?i)FIFA|UEFA|World Cup|\bEuro\b|Euro 19|Euro 20|Champions League|European Cup|FA Cup|Copa|'
                  r'football|soccer|Coupe du monde|Weltmeisterschaft|Mundial|Eurocopa|Bundesliga|Premier League|'
                  r'Ligue 1|La Liga|Serie A|Cup final|Cup Final')
NOTFOOT = re.compile(r'(?i)Super Bowl|NFL|AFC|NFC|rugby|cricket|Stanley Cup|hockey|Grey Cup|Rugby|Olympic|Cricket|'
                     r'Gridiron|American football|Australian|college football|Rose Bowl|Sugar Bowl|Orange Bowl|Fiesta Bowl|'
                     r'Cotton Bowl|BCS|CFP')
MONTHS = {m: i for i, m in enumerate('January February March April May June July August September October November December'.split(), 1)}


def text(page):
    return page['revisions'][0]['slots']['main']['content']


def clean(s):
    s = re.sub(r'<ref[^>]*/>', '', s)
    s = re.sub(r'<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    s = re.sub(r'\{\{nowrap\|([^}]*)\}\}', r'\1', s)
    s = re.sub(r'\{\{dts\|(?:format=\w+\|)?(\d{4})\|(\w+)\|(\d+)\}\}', r'\3 \2 \1', s)
    s = re.sub(r'\{\{[^}]*\}\}', '', s)
    s = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r"''+", '', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'\s+', ' ', s)
    return s.strip(' |')


def cells_of(row):
    """Split one wikitable row (text after '|-') into cells, dropping attribute prefixes."""
    out = []
    for line in row.split('\n'):
        line = line.strip()
        if not line or line.startswith('|}'):
            continue
        if line[0] in '|!':
            for c in re.split(r'\|\||!!', line[1:]):
                # strip 'align="center"|' style attributes
                m = re.match(r'^\s*(?:[a-z]+="[^"]*"\s*)+\|(?!\|)(.*)$', c)
                attrs = c[:len(c) - len(m.group(1))] if m else ''
                c = m.group(1) if m else c
                out.append((c, attrs))
        elif out:
            out[-1] = (out[-1][0] + ' ' + line, out[-1][1])
    return out


def tables(t):
    for m in re.finditer(r'\{\|(.*?)\n\|\}', t, flags=re.S):
        yield m.group(1)


def num(s):
    s = clean(s)
    m = re.search(r'(\d[\d,.]*)\s*(million)?', s)
    if not m:
        return None
    v = m.group(1).replace(',', '')
    try:
        x = float(v)
    except ValueError:
        return None
    if x > 1000:
        x /= 1e6
    return round(x, 2)


def year(s):
    m = re.search(r'(19[3-9]\d|20[0-2]\d)', clean(s))
    return int(m.group(1)) if m else None


def parse(t, country, ev_hint=None):
    rows = []
    for tb in tables(t):
        parts = tb.split('\n|-')
        head = cells_of(parts[0].split('\n', 1)[1] if '\n' in parts[0] else '')
        hdr = [clean(c).lower() for c, _ in head]
        if not hdr and len(parts) > 1:
            head = cells_of(parts[1])
            hdr = [clean(c).lower() for c, _ in head]
            parts = parts[1:]
        if not any('view' in h or 'audience' in h for h in hdr):
            continue
        iv = next(i for i, h in enumerate(hdr) if 'view' in h or 'audience' in h)
        ie = [i for i, h in enumerate(hdr) if h in ('event', 'show', 'programme', 'program', 'broadcast', 'episode', 'title', 'match')]
        idt = next((i for i, h in enumerate(hdr) if 'date' in h or h == 'year'), None)
        inet = next((i for i, h in enumerate(hdr) if 'network' in h or 'channel' in h), None)
        carry = {}
        for p in parts[1:]:
            cs = cells_of(p)
            if not cs:
                continue
            # rowspan: a cell spanning rows is reused for the following rows
            full, k = [], 0
            for col in range(len(hdr)):
                if col in carry and carry[col][1] > 0:
                    full.append(carry[col][0])
                    carry[col][1] -= 1
                elif k < len(cs):
                    c, attrs = cs[k]
                    k += 1
                    m = re.search(r'rowspan="?(\d+)', attrs)
                    if m:
                        carry[col] = [c, int(m.group(1)) - 1]
                    full.append(c)
                else:
                    full.append('')
            ev = ' — '.join(clean(full[i]) for i in ie if i < len(full) and clean(full[i]))
            if not ev or not FOOT.search(ev) or NOTFOOT.search(ev):
                continue
            v = num(full[iv]) if iv < len(full) else None
            y = year(full[idt]) if idt is not None and idt < len(full) else year(ev)
            if v is None or y is None:
                continue
            rows.append(dict(c=country, e=ev[:160], v=v, y=y, n=clean(full[inet])[:80] if inet is not None and inet < len(full) else ''))
    return rows


def main():
    src = sys.argv[1]
    pages = {}
    for f in glob.glob(os.path.join(src, '*.json')):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for p in d.get('query', {}).get('pages', []):
            if 'revisions' in p:
                pages[p['title']] = text(p)
    out = []
    g = pages['List of most-watched television broadcasts']
    for sec, cc in (('==France==', 'fra'), ('== Germany ==', 'ger'), ('== Spain ==', 'esp'), ('== Italy ==', 'ita')):
        i = g.find(sec)
        j = i + len(sec)
        while True:
            j = g.find('\n==', j + 1)
            if j < 0 or not g[j:j + 4] == '\n===':
                break
        out += parse(g[i:j if j > 0 else None], cc)
    out += parse(pages['List of most watched television broadcasts in the United Kingdom'], 'eng')
    out += parse(pages['List of most watched television broadcasts in the United States'], 'usa')
    out += parse(pages['List of most watched television broadcasts in Canada'], 'can')
    seen, uniq = set(), []
    for r in sorted(out, key=lambda r: -r['v']):
        k = (r['c'], r['e'][:60], r['y'])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    json.dump(uniq, open('tv.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    import collections
    print(len(uniq), collections.Counter(r['c'] for r in uniq))
    for r in uniq[:12]:
        print(r)


if __name__ == '__main__':
    main()
