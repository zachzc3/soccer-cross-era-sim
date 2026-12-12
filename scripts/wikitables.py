"""Read the wikitables of a page rendered by the MediaWiki API (action=parse) into rows of cell texts,
with rowspan and colspan filled in."""
import html.parser, re


class _P(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []          # each: list of rows; row: list of (text, rowspan, colspan, is_header)
        self.stack = []
        self.cell = None
        self.skip = 0             # inside <sup class=reference>, <style>, hidden sort keys

    def handle_starttag(self, tag, a):
        a = dict(a)
        cls = a.get('class') or ''
        if tag in ('style', 'script') or (tag == 'sup' and 'reference' in cls) or 'sortkey' in cls or \
                'display:none' in (a.get('style') or '').replace(' ', ''):
            self.skip += 1
            self._skipping = getattr(self, '_skipping', []) + [tag]
            return
        if self.skip:
            if tag == getattr(self, '_skipping', [None])[-1]:
                self.skip += 1
                self._skipping.append(tag)
            return
        if tag == 'table':
            self.stack.append([] if 'wikitable' in cls else None)
        elif tag == 'tr' and self.stack and self.stack[-1] is not None:
            self.stack[-1].append([])
        elif tag in ('td', 'th') and self.stack and self.stack[-1] is not None and self.stack[-1]:
            self.cell = [[], int(re.sub(r'\D', '', a.get('rowspan', '1')) or 1),
                         int(re.sub(r'\D', '', a.get('colspan', '1')) or 1), tag == 'th']
        elif tag == 'br' and self.cell:
            self.cell[0].append(' ')

    def handle_endtag(self, tag):
        if self.skip:
            if getattr(self, '_skipping', []) and tag == self._skipping[-1]:
                self._skipping.pop()
                self.skip -= 1
            return
        if tag in ('td', 'th') and self.cell is not None:
            txt = re.sub(r'\s+', ' ', ''.join(self.cell[0])).strip()
            self.stack[-1][-1].append((txt, self.cell[1], self.cell[2], self.cell[3]))
            self.cell = None
        elif tag == 'table' and self.stack:
            t = self.stack.pop()
            if t is not None:
                self.tables.append(t)

    def handle_data(self, d):
        if self.cell is not None and not self.skip:
            self.cell[0].append(d)


def tables(html_text):
    p = _P()
    p.feed(html_text)
    out = []
    for t in p.tables:
        grid, pend = [], {}
        for row in t:
            r, col, cells = [], 0, list(row)
            while cells or col in pend:
                if col in pend:
                    txt, left, hdr = pend[col]
                    r.append((txt, hdr))
                    if left <= 1:
                        del pend[col]
                    else:
                        pend[col] = (txt, left - 1, hdr)
                    col += 1
                    continue
                txt, rs, cs, hdr = cells.pop(0)
                for k in range(cs):
                    r.append((txt, hdr))
                    if rs > 1:
                        pend[col] = (txt, rs - 1, hdr)
                    col += 1
            grid.append(r)
        out.append(grid)
    return out
