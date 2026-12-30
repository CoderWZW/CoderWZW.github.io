#!/usr/bin/env python3
"""Build a dependency-free academic homepage from contents/site.json."""
import argparse
import hashlib
import json
import re
from datetime import date
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check', action='store_true', help='Verify generated files are current without writing.')
args = parser.parse_args()
site = json.loads((ROOT / 'contents/site.json').read_text())
papers = sorted(site['publications'], key=lambda p: -p['year'])
by_id = {p['id']: p for p in papers}
assert len(by_id) == len(papers), 'Publication IDs must be unique.'
for p in papers:
    assert site['name'] in p['authors'], f'Missing author in {p["id"]}'
    assert p['year'] <= int(site['updated'][:4]), f'Future publication year in {p["id"]}'
    assert p['kind'] in {'conference', 'journal', 'tutorial', 'preprint'}
    assert set(p['topics']) <= {'agents', 'security', 'denoising', 'other'}
    if p.get('status') == 'accepted':
        assert p['kind'] == 'journal', f'Accepted journal status requires a journal record: {p["id"]}'
        assert date.fromisoformat(p['accepted_date']) <= date.fromisoformat(site['updated'])
    if p['kind'] == 'preprint':
        assert p.get('arxiv'), f'Preprint must have an arXiv identifier: {p["id"]}'

def e(value):
    return escape(str(value), quote=True)

def icon(name, cls=''):
    paths = {
        'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 6 9 7 9-7"/>',
        'code': '<path d="m8 7-5 5 5 5m8-10 5 5-5 5m-3-13-2 16"/>',
        'book': '<path d="M4 4h6a2 2 0 0 1 2 2v15a3 3 0 0 0-3-3H4V4Zm16 0h-6a2 2 0 0 0-2 2v15a3 3 0 0 1 3-3h5V4Z"/>',
        'shield': '<path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z"/><path d="m8 12 3 3 5-6"/>',
        'agents': '<circle cx="8" cy="7" r="3"/><circle cx="17" cy="9" r="2"/><path d="M2 21v-3a6 6 0 0 1 12 0v3m3-6a4 4 0 0 1 5 4v2"/>',
        'spark': '<path d="m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5L12 2Z"/>',
        'search': '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
        'sun': '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
        'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
        'copy': '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 8V3H3v13h5"/>',
    }
    return f'<svg class="icon {e(cls)}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths[name]}</svg>'

def link(url, text, cls='', title=None):
    assert url.startswith(('https://', 'mailto:', '#', 'contents/')), f'Unsafe URL: {url}'
    extra = ' target="_blank" rel="noopener noreferrer"' if url.startswith('https://') else ''
    title_attr = f' title="{e(title)}"' if title else ''
    return f'<a href="{e(url)}" class="{e(cls)}"{title_attr}{extra}>{text}</a>'

def paper_url(p):
    if p.get('doi'):
        return 'https://doi.org/' + p['doi']
    if p.get('arxiv'):
        return 'https://arxiv.org/abs/' + p['arxiv']
    return p.get('paper') or 'https://scholar.google.com/scholar?q=' + quote(p['title'])

def short_name(p):
    names = {'coars': 'CoARS', 'agentcom': 'AgentCom', 'ruleagent': 'RuleAgent', 'pamas': 'PAMAS',
             'outgroup': 'Agent–human bias', 'clear': 'CLeaR', 'backfires': 'GCL Backfires', 'idfree': 'ID-Free Not Risk-Free'}
    return names.get(p['id'], p['title'].split(':')[0])

def bibtex(p):
    names = {'ACM TOIS': 'ACM Transactions on Information Systems', 'ACM TIST': 'ACM Transactions on Intelligent Systems and Technology', 'IEEE TKDE': 'IEEE Transactions on Knowledge and Data Engineering'}
    kind = {'conference': 'inproceedings', 'tutorial': 'inproceedings', 'journal': 'article', 'preprint': 'misc'}[p['kind']]
    fields = [f'  title = {{{{{p["title"]}}}}}', f'  author = {{{" and ".join(p["authors"])}}}', f'  year = {{{p["year"]}}}']
    if p['kind'] != 'preprint':
        field = 'journal' if p['kind'] == 'journal' else 'booktitle'
        fields.append(f'  {field} = {{{names.get(p["venue"], p["venue"])}}}')
    if p.get('doi'):
        fields.append(f'  doi = {{{p["doi"]}}}')
    if p.get('status') == 'accepted':
        fields.append('  note = {Accepted for publication}')
    if p['kind'] == 'preprint':
        fields.extend([f'  eprint = {{{p["arxiv"]}}}', '  archivePrefix = {arXiv}'])
    fields.append(f'  url = {{{paper_url(p)}}}')
    return f'@{kind}{{{p["id"]}{p["year"]},\n' + ',\n'.join(fields) + '\n}'

def paper_links(p):
    has_paper = any(p.get(k) for k in ['doi', 'arxiv', 'paper'])
    paper_label = 'arXiv' if p.get('status') == 'accepted' and p.get('arxiv') and not p.get('doi') else ('Paper' if has_paper else 'Find paper')
    links = [link(paper_url(p), paper_label)]
    if p.get('arxiv') and p.get('doi'):
        links.append(link('https://arxiv.org/abs/' + p['arxiv'], 'arXiv'))
    if p.get('arxiv'):
        links.append(link('https://arxiv.org/pdf/' + p['arxiv'], 'PDF'))
    for field, label in [('code', 'Code'), ('website', 'Project')]:
        if p.get(field):
            links.append(link(p[field], label))
    if p.get('summary'):
        links.append(f'<details class="paper-summary-disclosure"><summary>Summary</summary><p class="paper-summary">{e(p["summary"])}</p></details>')
    citation = e(bibtex(p))
    links.append(f'<details class="citation"><summary>BibTeX</summary><div class="citation-panel"><pre><code>{citation}</code></pre><button class="copy-citation" type="button">{icon("copy")} Copy BibTeX</button></div></details>')
    return '<div class="paper-links">' + ''.join(links) + '</div>'

def render_paper(p):
    authors = ', '.join(f'<strong>{e(a)}</strong>' if a == site['name'] else e(a) for a in p['authors'])
    role = f'<span class="author-role">{e(p["role"])}</span>' if p.get('role') else ''
    badge = 'accepted' if p.get('status') == 'accepted' else ('preprint' if p['kind'] == 'preprint' else 'published')
    type_label = 'Accepted' if p.get('status') == 'accepted' else {'preprint': 'Preprint', 'conference': 'Conference', 'journal': 'Journal', 'tutorial': 'Tutorial'}[p['kind']]
    return f'''<article class="publication" id="paper-{e(p['id'])}" data-selected="{str(p['selected']).lower()}" data-topics="{e(' '.join(p['topics']))}" data-year="{p['year']}">
      <div class="publication-body"><h4>{link(paper_url(p), e(p['title']))}</h4><p class="paper-authors">{authors}</p>{role}<div class="paper-meta"><div class="publication-venue"><span class="venue-badge {badge}">{e(p['venue'])}</span><span class="paper-type">{type_label}</span></div>{paper_links(p)}</div></div>
    </article>'''

socials = ''.join(link(item['url'], e(item['label']), 'social-link') for item in site['links'])
bio = []
for paragraph in site['bio']:
    text = e(paragraph)
    for name, url in [('Prof. Min Gao', 'https://www.cse.cqu.edu.cn/info/2095/7111.htm'), ('Prof. Hongzhi Yin', 'https://sites.google.com/view/hongzhi-yin/home')]:
        text = text.replace(e(name), link(url, e(name)))
    bio.append(f'<p>{text}</p>')

directions = []
research_overview = []
research_anchors = ['research-security', 'research-agents', 'research-trust']
for index, direction in enumerate(site['research']):
    works = ''.join(link(paper_url(by_id[key]), e(short_name(by_id[key]))) for key in direction['works'])
    anchor = research_anchors[index]
    research_overview.append(link('#' + anchor, e(direction['title'])))
    directions.append(f'''<article class="direction" id="{anchor}"><h3>{e(direction['title'])}</h3><div><p>{e(direction['description'])}</p><div class="direction-works">{works}</div></div></article>''')

news = []
for item in site['news']:
    text = e(item['text'])
    if item.get('paper'):
        p = by_id[item['paper']]
        if 'has been accepted by' in item['text'] and p['kind'] == 'journal':
            text = 'Accepted by <strong>' + e(p['venue']) + '</strong>: ' + link(paper_url(p), e(short_name(p)), 'news-link', p['title']) + '.'
        elif item['text'].startswith(short_name(p) + ':'):
            text = link(paper_url(p), e(short_name(p)), 'news-link', p['title']) + ':' + e(item['text'].split(':', 1)[1])
        else:
            text += ' ' + link(paper_url(p), 'Read paper', 'news-link')
    news.append(f'<li><time datetime="{item["datetime"]}">{e(item["date"])}</time><p>{text}</p></li>')

years = sorted({p['year'] for p in papers}, reverse=True)
publications = []
for year in years:
    publications.append(f'<section class="publication-year" aria-labelledby="year-{year}" data-year="{year}"><h3 id="year-{year}" class="year-heading">{year}</h3><div>{"".join(render_paper(p) for p in papers if p["year"] == year)}</div></section>')

projects = []
for item in site['projects']:
    projects.append(f'''<article class="project"><div class="project-heading"><h3>{link(item['url'], e(item['name']))}</h3><div class="project-links">{link(item['url'], 'Code')}{link(paper_url(by_id[item['paper']]), 'Paper')}</div></div><p>{e(item['description'])}</p></article>''')

education = ''.join(f'<li><time>{e(item["date"])}</time><div><h3>{e(item["title"])}</h3><p>{e(item["detail"])}</p></div></li>' for item in site['education'])
service_conferences = ''.join(f'<span>{e(name)}</span>' for name in site['service']['conferences'])
service_journals = ''.join(f'<li>{e(name)}</li>' for name in site['service']['journals'])
updated = date.fromisoformat(site['updated']).strftime('%B %Y')
asset_version = hashlib.sha256(((ROOT / 'static/css/academic.css').read_text() + (ROOT / 'static/js/academic.js').read_text()).encode()).hexdigest()[:10]

profile_description = f'{site["name"]} ({site["chinese_name"]}), {site["position"]} at {site["affiliation"]}. Research on trustworthy recommender systems, AI agents, and recommendation security.'
jsonld = json.dumps({'@context': 'https://schema.org', '@type': 'Person', 'name': site['name'], 'alternateName': site['chinese_name'],
                    'url': 'https://coderwzw.github.io/', 'image': 'https://coderwzw.github.io/' + site['photo'],
                    'email': site['email'], 'jobTitle': site['position'],
                    'affiliation': {'@type': 'CollegeOrUniversity', 'name': site['affiliation']},
                    'worksFor': {'@type': 'CollegeOrUniversity', 'name': site['affiliation']},
                    'sameAs': [item['url'] for item in site['links']],
                    'knowsAbout': ['Recommender systems', 'AI agents', 'Adversarial machine learning', 'Recommendation denoising', 'Multi-agent systems']}, ensure_ascii=False).replace('</', '<\\/')

template = Template((ROOT / 'scripts/page.html').read_text())
html = template.substitute(
    name=e(site['name']), chinese_name=e(site['chinese_name']), email=e(site['email']),
    affiliation=e(site['affiliation']), school=e(site['school']), position=e(site['position']), photo=e(site['photo']),
    profile_description=e(profile_description),
    socials=socials, bio=''.join(bio), research=''.join(directions), research_overview=''.join(research_overview),
    news_recent=''.join(news[:3]), news_archive=''.join(news[3:]), news_archive_count=max(0, len(news) - 3),
    publications=''.join(publications), year_options=''.join(f'<option value="{y}">{y}</option>' for y in years),
    count=len(papers), selected_count=sum(p['selected'] for p in papers), projects=''.join(projects),
    education=education, service_conferences=service_conferences, service_journals=service_journals,
    icon_sun=icon('sun'), icon_menu=icon('menu'), icon_mail=icon('mail'), icon_search=icon('search'),
    updated=e(updated), year=site['updated'][:4], asset_version=asset_version, jsonld=jsonld,
)

home_md = f'# {site["name"]} | {site["chinese_name"]}\n\n' + '\n\n'.join(site['bio'])
home_md += '\n\n## Research\n\n' + '\n\n'.join('### ' + item['title'] + '\n\n' + item['description'] for item in site['research'])
home_md += '\n\n## Education and experience\n\n' + '\n'.join(f'- {item["date"]}: {item["title"]}. {item["detail"]}.' for item in site['education'])
home_md += f'\n\n## Contact\n\n{site["email"]}\n\n' + ' · '.join(f'[{x["label"]}]({x["url"]})' for x in site['links']) + '\n'
publications_md = '# Publications and preprints\n\nPreprints are explicitly marked.\n\n'
for year in years:
    publications_md += f'## {year}\n\n'
    for p in papers:
        if p['year'] != year:
            continue
        authors = ', '.join('**' + name + '**' if name == site['name'] else name for name in p['authors'])
        status_note = ' (accepted)' if p.get('status') == 'accepted' else (' (preprint)' if p['kind'] == 'preprint' else '')
        publications_md += f'- {authors}. **{p["title"]}**. {p["venue"]}, {p["year"]}' + status_note + f'. [Paper]({paper_url(p)})'
        if p.get('code'):
            publications_md += f' · [Code]({p["code"]})'
        publications_md += '\n\n'

awards_md = '# News\n\n' + '\n\n'.join(f'- {item["date"]}: {item["text"]}' for item in site['news']) + '\n'
config = f'title: "{site["name"]} | Trustworthy Recommender Systems & AI Agents"\npage-top-title: "{site["name"]}"\nhome-subtitle: "{site["name"]} | {site["chinese_name"]}"\ncopyright-text: "© {site["updated"][:4]} {site["name"]}"\n'
outputs = {'index.html': html, 'contents/home.md': home_md, 'contents/publications.md': publications_md,
           'contents/awards.md': awards_md, 'contents/config.yml': config,
           'contents/publications.bib': '\n\n'.join(bibtex(p) for p in papers) + '\n'}
stale = []
for filename, content in outputs.items():
    path = ROOT / filename
    if args.check:
        if not path.exists() or path.read_text() != content:
            stale.append(filename)
    else:
        path.write_text(content)
if stale:
    raise SystemExit('Generated files are stale: ' + ', '.join(stale) + '. Run python3 scripts/build.py.')
print(f'{"Verified" if args.check else "Built"} {len(outputs)} files with {len(papers)} publication records.')
