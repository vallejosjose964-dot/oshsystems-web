#!/usr/bin/env python3
"""Dependency-free integrity and local-link checks. Run: python3 tests/verify_site.py."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import hashlib, json
import xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.elements=[]
    def handle_starttag(self, tag, attrs):
        self.elements.append((tag,dict(attrs)))
p=Page(); content=(ROOT/'research.html').read_text();p.feed(content)
m=json.loads((ROOT/'preservation-manifest.json').read_text())
for name,digest in m['original_files'].items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest, 'Changed original: '+name
for asset in m['embedded_assets']:
    assert hashlib.sha256((ROOT/asset['path']).read_bytes()).hexdigest()==asset['sha256'], 'Changed extracted bytes: '+asset['path']
ids=[a['id'] for _,a in p.elements if 'id' in a];assert len(ids)==len(set(ids)), 'Duplicate ID'
for tag,a in p.elements:
    for key in ('src','href','poster','data-photo','data-fallback'):
        value=a.get(key) or ''
        if value.startswith('./'):assert (ROOT/unquote(urlsplit(value).path[2:])).is_file(), value
        if key=='href' and value.startswith('#'):
            assert value!='#' and unquote(value[1:]) in ids, 'Broken anchor: '+value
    for key in ('aria-controls','aria-labelledby','aria-describedby'):
        for target in (a.get(key) or '').split():assert target in ids, key+': '+target
    if tag=='img':assert 'alt' in a, 'Missing image alt'
downloads={a['href'] for t,a in p.elements if t=='a' and 'download' in a}
assert len(downloads)==32, 'Expected 28 PDFs, the original BMP and three audit scripts'
assert ';base64,' not in content, 'Unexpected embedded binary'
assert len(content.encode()) < 210_000, 'HTML budget exceeded'
print(f'PASS: {len(m["original_files"])} original files + {len(m["embedded_assets"])} extracted assets have exact SHA-256.')
print(f'PASS: {len(ids)} unique IDs, local links, ARIA references, image descriptions and {len(downloads)} native downloads.')
print(f'PASS: HTML {len(content.encode()):,} bytes; no binary payloads or placeholder links.')

# Discovery URLs must agree with the existing custom domain and canonical page.
origin = 'https://' + (ROOT/'CNAME').read_text().strip() + '/'
canonical = [a.get('href') for tag,a in p.elements if tag=='link' and a.get('rel')=='canonical']
assert canonical == [origin+'research.html'], 'Canonical differs from custom domain'
robots = (ROOT/'robots.txt').read_text()
assert 'User-agent: *' in robots and 'Allow: /' in robots, 'Expected public crawling policy'
assert 'Disallow:' not in robots, 'Unexpected crawl exclusion'
assert 'Sitemap: '+origin+'sitemap.xml' in robots, 'Wrong sitemap URL'
sitemap = ET.parse(ROOT/'sitemap.xml').getroot()
ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
assert sitemap.tag == '{http://www.sitemaps.org/schemas/sitemap/0.9}urlset'
locations = [node.text for node in sitemap.findall('s:url/s:loc', ns)]
assert locations == [origin, origin+'zh.html', origin+'research.html'], 'Missing public page'
assert not sitemap.findall('.//s:lastmod', ns), 'No invented modification date'
print('PASS: robots.txt, sitemap.xml, CNAME and canonical consistently use '+origin)


# Technical PDFs remain in the research library. The two commercial plans
# are distributed through their respective business sections.
strategies = {'index.html':'OSH-Strategy-12M-EN.pdf','zh.html':'OSH-Strategy-12M-ZH.pdf'}
library = content.split('id="report-list">', 1)[1].split('</section>', 1)[0]
library = content[content.index('id="documentos"'):content.index('id="report-list"')] + library
current_report = (ROOT/'benchmarks/r106/index.html').read_text()
archive_report = (ROOT/'benchmarks/r105/index.html').read_text()
assert './benchmarks/r106/index.html' in library
assert '../r105/index.html' in current_report
pilot_report = "OSH_FARO_Post_Quantum.pdf"
pilot_digest = hashlib.sha256((ROOT / pilot_report).read_bytes()).hexdigest()
for pdf in ROOT.rglob('*.pdf'):
    relative = pdf.relative_to(ROOT).as_posix()
    if relative in strategies.values() or relative == pilot_report:
        assert pdf.read_bytes().startswith(b'%PDF-')
    elif relative.startswith('benchmarks/r105/'):
        archive_text = archive_report + (ROOT/'benchmarks/r105/report.js').read_text()
        assert pdf.name in archive_text, 'PDF missing from R105 archive: '+str(pdf)
    else:
        assert './'+relative in library, 'PDF missing from library: '+str(pdf)
print('PASS: All research PDF files are discoverable in the evidence library.')

for filename in ('index.html', 'zh.html'):
    home = Page()
    html = (ROOT/filename).read_text()
    home.feed(html)
    pilot = html.split('id="case-security"', 1)[1].split('</div>', 1)[0]
    assert f'href="./{pilot_report}"' in pilot and pilot_digest in pilot, 'Pilot report link or SHA-256 mismatch'
    plan = html.split('<details id="roadmap">',1)[1].split('</details>',1)[0]
    assert plan.count('<li><b>') == 6 and '11–12' in plan
    assert 'href="./'+strategies[filename]+'" download' in plan
    assert html.index('id="roadmap"') < html.index('class="om-close"')
    anchors = [a['id'] for _,a in home.elements if 'id' in a]
    assert len(anchors) == len(set(anchors))
    expected = origin + (filename if filename != 'index.html' else '')
    assert [a['href'] for t,a in home.elements if t=='link' and a.get('rel')=='canonical'] == [expected]
    records = [(a['value'],a['data-status'],a['data-action'],a['data-error'])
               for t,a in home.elements if t=='option' and 'data-status' in a]
    assert len(records)==16 and len({r[0] for r in records})==16
    if filename == 'zh.html':
        assert records==english_records
    else:
        english_records=records
        english_anchors=set(anchors)
        assert set(ids) <= set(anchors), 'Missing original research sections'
        assert {'que-es','benchmark3','microcontroladores','negocio','documentos','contacto'} <= set(anchors)
        assert any(t=='source' and a.get('src')=='./demo.mp4' for t,a in home.elements)
        assert {a['href'] for t,a in home.elements if t=='a' and 'download' in a} == downloads | {'./assets/wechat-osh.png', './'+strategies[filename]}
    for tag,a in home.elements:
        if tag=='img': assert 'alt' in a
        for key in ('href','src'):
            u=urlsplit(a.get(key,''))
            if u.scheme: continue
            if u.path and u.path!='./': assert (ROOT/u.path).is_file(),u.path
            if u.fragment:
                targets={'./index.html':english_anchors,'./research.html':ids,'':anchors}
                assert u.fragment in targets[u.path],u
    print('PASS: '+filename+' links, content and canonical')

# Keep the introduction, film and migration ahead of the later experiments.
for filename in ('index.html','research.html'):
    page=Page()
    page.feed((ROOT/filename).read_text())
    library=[(tag,a) for tag,a in page.elements if a.get('id')=='documentos']
    assert len(library)==1 and library[0][0]=='details' and 'open' not in library[0][1]
    if filename=='index.html':
        order=[a['id'] for _,a in page.elements if 'id' in a]
        assert len(order)==len(set(order))
        route=['que-es','benchmark-video','microcontroladores','physical-migrations',
               'isa-independence','state-resilience','faro-20b-final','faro-vs-llms',
               'negocio','documentos','founder']
        assert sorted(route,key=order.index)==route
        for _,attrs in page.elements:
            for key in ('aria-controls','aria-labelledby','aria-describedby'):
                assert all(i in order for i in attrs.get(key,'').split())
print('PASS: original film, chapter order and collapsed libraries')

# Protect the lightweight first visit on both landing pages.
for filename in ('index.html', 'zh.html'):
    page = Page()
    page.feed((ROOT / filename).read_text())
    assert any(a.get('id') == 'vision' for _, a in page.elements)
    folded = {a.get('id') for t, a in page.elements if t == 'details' and 'open' not in a}
    assert {'roadmap', 'intellectual-property'} <= folded
    videos = [a for t, a in page.elements if t == 'video']
    assert len(videos) >= 2
    for video in videos:
        assert video.get('preload') == 'none' and 'autoplay' not in video
        assert (ROOT / (video.get('poster') or video['data-cover'])).is_file()
    emblem = next(i for i,(t,a) in enumerate(page.elements)
                  if t == 'img' and a.get('src') == './assets/light/orbit.webp')
    film = next(i for i,(t,a) in enumerate(page.elements)
                if t == 'section' and a.get('id') == 'film')
    assert emblem < film, 'Keep the original OSH emblem above the visible film'
    assert any(v.get('id') == 'osh-film-player' and v.get('poster') and 'controls' in v for v in videos)
    for _, attrs in page.elements:
        for item in attrs.get('srcset', '').split(','):
            if item.strip():
                assert (ROOT / item.split()[0]).is_file(), item
print('PASS: bilingual vision, folded business details and deferred media')

# Each market has readable HTML even when interactive tabs are unavailable.
for filename in ('index.html', 'zh.html'):
    page = Page()
    page.feed((ROOT / filename).read_text())
    cases = [a['aria-controls'] for t,a in page.elements
             if t == 'button' and a.get('id','').startswith('portfolio-tab-')]
    panels = [a['id'] for _,a in page.elements if a.get('class') == 'om-case' and 'hidden' not in a]
    assert len(set(cases)) == 8 and cases == panels
    routes = {a.get('data-commercial-interest') for _,a in page.elements}
    assert {'Architecture licensing','OEM / platform partnership','Strategic investment'} <= routes
print('PASS: eight application examples and commercial contact routes in both languages')
