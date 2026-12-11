"""Build data/world-manuscripts.json: every place on Wikidata that keeps manuscripts and has coordinates.

    python3 tools/world_manuscripts.py [out]

Wikidata has no single class for "manuscript library", so the layer joins two sources:
  1. holders: places named as the collection (P195) or location (P276) of an item that is a manuscript
     (Q87167 or any subclass: codex, palm-leaf manuscript, illuminated manuscript, ...);
  2. names: items with coordinates whose label or description says manuscript / oriental research
     (in several languages), found with Wikidata's search, and whose class is an institution.
Wikidata is CC0. Runs weekly in GitHub Actions (.github/workflows/world-manuscripts.yml): the sandbox it
was written in cannot reach Wikidata, so the first Actions run is the first real test.
"""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date

# Closed, or no longer a place you can visit, though Wikidata does not say so yet (Om, 2026-12-10). Same list in all walls.
CLOSED = {'Q7433553',    # Science Gallery Dublin, closed 2022
          'Q124618436'}  # Science Gallery Atlanta, now pop-ups only, no gallery

UA = {'User-Agent': 'wall-of-manuscripts-data/1.0 (open data project)', 'Accept': 'application/sparql-results+json'}
MANUSCRIPT = 'Q87167'
SEARCH = ['manuscript library', 'manuscripts library', 'manuscript centre', 'manuscript center', 'manuscripts institute', 'oriental research institute',
          'oriental library', 'oriental manuscripts', 'Handschriftenbibliothek', 'Handschriften', 'bibliothèque manuscrits', 'biblioteca manoscritti',
          'biblioteca manuscritos', 'yazma eser kütüphanesi', 'gyan bhandar', 'jnana bhandar', 'sarasvati bhavan', 'pothi', 'palm leaf manuscripts']
# The class a place is an instance of decides its kind; first match wins. Anything else stays 'manuscript' and app.js sorts it by name.
KINDS = [('digital', r'digital|virtual'),
         ('religious', r'monaster|abbey|priory|convent|cathedral|church|mosque|temple|synagogue|seminary|chapter|religious|diocese|vihara|gompa'),
         ('oriental', r'oriental|research institute|learned society|scholarly society|academy of sciences'),
         ('academic', r'universit|college|academic|school'),
         ('national', r'national|state library|state archive|public library|municipal|archive|government'),
         ('family', r'private library|family|palace|castle|foundation|manor|estate')]
# A name hit must be an institution, not a manuscript, a street or a person.
PLACE = re.compile(r'librar|archiv|institut|centre|center|museum|monaster|abbey|society|academ|universit|college|foundation|collection|organi[sz]ation|mosque|temple|church|seminar|school|palace', re.I)


def sparql(query, tries=6):
    for attempt in range(tries):
        try:
            body = urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql', urllib.parse.urlencode({'query': query}).encode(), UA), timeout=120).read()
            return json.loads(body)['results']['bindings']
        except urllib.error.HTTPError as error:
            if error.code in (400, 500):  # 500 is usually a query timeout: the caller splits the batch
                raise
            print('retry', error, file=sys.stderr)
        except Exception as error:  # 429s, resets and client timeouts: back off
            print('retry', error, file=sys.stderr)
        time.sleep(10 * (attempt + 1))
    raise SystemExit('Wikidata did not answer')


def qid(uri):
    return uri.rsplit('/', 1)[1]


def kind_of(label):
    for kind, pattern in KINDS:
        if re.search(pattern, label or '', re.I):
            return kind
    return 'manuscript'


def holders(classes):
    """Q-ids of places that hold at least one manuscript item, one query per batch of manuscript classes, split on timeout."""
    out = {}
    def run(batch):
        try:
            rows = sparql(f'''SELECT ?a (COUNT(?m) AS ?n) WHERE {{ VALUES ?c {{ {' '.join('wd:' + c for c in batch)} }}
              ?m wdt:P31 ?c ; wdt:P195|wdt:P276 ?a . }} GROUP BY ?a''')
        except urllib.error.HTTPError:
            if len(batch) == 1:
                print('gave up on', batch[0], file=sys.stderr); return
            run(batch[:len(batch) // 2]); run(batch[len(batch) // 2:]); return
        for b in rows:
            out[qid(b['a']['value'])] = out.get(qid(b['a']['value']), 0) + int(b['n']['value'])
        time.sleep(0.5)
    rest = [c for c in classes if c != MANUSCRIPT]
    for i in range(0, len(rest), 40):
        run(rest[i:i + 40])
    run([MANUSCRIPT])  # the plain class holds the most items: a query of its own
    return out


def named():
    """Q-ids of items with coordinates whose text matches a SEARCH phrase (Wikidata's own search, 500 a page)."""
    out = set()
    for term in SEARCH:
        for offset in range(0, 2000, 500):
            q = {'action': 'query', 'list': 'search', 'srsearch': f'{term} haswbstatement:P625', 'srlimit': 500, 'sroffset': offset, 'srnamespace': 0, 'format': 'json'}
            for attempt in range(4):
                try:
                    hits = json.loads(urllib.request.urlopen(urllib.request.Request('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode(q), headers=UA), timeout=60).read())['query']['search']
                    break
                except Exception as error:
                    print('retry', term, error, file=sys.stderr); time.sleep(10 * (attempt + 1))
            else:
                hits = []
            out.update(h['title'] for h in hits)
            time.sleep(0.5)
            if len(hits) < 500:
                break
    return out


def details(ids):
    """[name, lat, lon, country, qid, class label] for each id that has coordinates and is not closed, 300 ids a query."""
    rows = {}
    ids = sorted(ids)
    for i in range(0, len(ids), 300):
        for b in sparql(f'''SELECT ?a ?aLabel ?coord ?countryLabel ?cLabel WHERE {{ VALUES ?a {{ {' '.join('wd:' + x for x in ids[i:i + 300])} }}
              ?a wdt:P625 ?coord . FILTER NOT EXISTS {{ ?a wdt:P576|wdt:P3999 [] }} OPTIONAL {{ ?a wdt:P17 ?country }} OPTIONAL {{ ?a wdt:P31 ?c }}
              SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fr,es,de,it,pt,ru,ar,fa,tr,hi,ja,zh". }} }}'''):
            key = qid(b['a']['value'])
            point = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', b['coord']['value'])
            name = b.get('aLabel', {}).get('value', key)
            if not point or key in CLOSED or re.fullmatch(r'Q\d+', name):
                continue
            cls = b.get('cLabel', {}).get('value', '')
            row = rows.setdefault(key, [name, round(float(point[2]), 3), round(float(point[1]), 3), b.get('countryLabel', {}).get('value', ''), key, ''])
            row[5] = (row[5] + ' | ' + cls).strip(' |') if cls and cls not in row[5] else row[5]
        time.sleep(0.5)
    return rows


def main(out):
    classes = [qid(b['c']['value']) for b in sparql(f'SELECT ?c WHERE {{ ?c wdt:P279* wd:{MANUSCRIPT} . }}')]
    held = holders(classes)
    found = named() - set(held)
    rows = details(set(held) | found)
    seen = {}
    for key, (name, lat, lon, country, q, cls) in rows.items():
        if key in found and not PLACE.search(cls):
            continue  # a search hit that is not an institution: a single manuscript, a street, a building
        seen[key] = [name, lat, lon, country, q, kind_of(cls)]
    assert len(seen) > 200, f'only {len(seen)} places: refusing to overwrite'
    json.dump({'source': 'Wikidata (CC0)', 'retrieved': date.today().isoformat(), 'count': len(seen),
               'fields': ['name', 'lat', 'lon', 'country', 'wikidata', 'kind'],
               'manuscripts': sorted(seen.values())}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(seen), 'places:', len(held), 'hold manuscript items,', len(found), 'found by name, from', len(classes), 'manuscript classes')


if __name__ == '__main__':
    assert [kind_of(x) for x in ('monastery | library', 'university library', 'national library', 'library')] == ['religious', 'academic', 'national', 'manuscript']
    main(sys.argv[1] if len(sys.argv) > 1 else 'data/world-manuscripts.json')
