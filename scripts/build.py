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
translations = json.loads((ROOT / 'contents/i18n.json').read_text())
assert set(translations['en']['ui']) == set(translations['zh']['ui']), 'Both languages must define the same UI labels.'
assert len({item['id'] for item in site['news']}) == len(site['news']), 'News IDs must be unique.'
assert all(item['id'] in translations['zh']['news'] for item in site['news']), 'Translate each news item in contents/i18n.json.'
assert all(p['id'] in translations['zh']['summaries'] for p in site['publications'] if p.get('summary')), 'Translate each paper summary in contents/i18n.json.'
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

def short_name(p, language='en'):
    names = {'coars': 'CoARS', 'agentcom': 'AgentCom', 'ruleagent': 'RuleAgent', 'pamas': 'PAMAS',
             'outgroup': 'Agent–human bias', 'clear': 'CLeaR', 'backfires': 'GCL Backfires', 'idfree': 'ID-Free Not Risk-Free'}
    if language == 'zh' and p['id'] in translations['zh']['short_names']:
        return translations['zh']['short_names'][p['id']]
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

def paper_links(p, ui, language):
    has_paper = any(p.get(k) for k in ['doi', 'arxiv', 'paper'])
    paper_label = 'arXiv' if p.get('status') == 'accepted' and p.get('arxiv') and not p.get('doi') else (ui['paper'] if has_paper else ui['find_paper'])
    links = [link(paper_url(p), paper_label)]
    if p.get('arxiv') and p.get('doi'):
        links.append(link('https://arxiv.org/abs/' + p['arxiv'], 'arXiv'))
    if p.get('arxiv'):
        links.append(link('https://arxiv.org/pdf/' + p['arxiv'], 'PDF'))
    for field, label in [('code', ui['code']), ('website', ui['project'])]:
        if p.get(field):
            links.append(link(p[field], label))
    if p.get('summary'):
        summary = translations['zh']['summaries'][p['id']] if language == 'zh' else p['summary']
        links.append(f'<details class="paper-summary-disclosure"><summary>{e(ui["summary"])}</summary><p class="paper-summary">{e(summary)}</p></details>')
    citation = e(bibtex(p))
    links.append(f'<details class="citation"><summary>BibTeX</summary><div class="citation-panel"><pre lang="en"><code>{citation}</code></pre><button class="copy-citation" type="button">{icon("copy")} {e(ui["copy_bibtex"])}</button></div></details>')
    return '<div class="paper-links">' + ''.join(links) + '</div>'

def render_paper(p, ui, language):
    authors = ', '.join(f'<strong>{e(a)}</strong>' if a == site['name'] else e(a) for a in p['authors'])
    role_text = translations['zh']['roles'].get(p.get('role'), p.get('role')) if language == 'zh' else p.get('role')
    role = f'<span class="author-role">{e(role_text)}</span>' if role_text else ''
    badge = 'accepted' if p.get('status') == 'accepted' else ('preprint' if p['kind'] == 'preprint' else 'published')
    type_label = ui['accepted'] if p.get('status') == 'accepted' else ui[{'preprint': 'preprint', 'conference': 'conference', 'journal': 'journal', 'tutorial': 'tutorial_type'}[p['kind']]]
    return f'''<article class="publication" id="paper-{e(p['id'])}" data-selected="{str(p['selected']).lower()}" data-topics="{e(' '.join(p['topics']))}" data-year="{p['year']}">
      <div class="publication-body"><h4 lang="en">{link(paper_url(p), e(p['title']))}</h4><p class="paper-authors" lang="en">{authors}</p>{role}<div class="paper-meta"><div class="publication-venue"><span class="venue-badge {badge}">{e(p['venue'])}</span><span class="paper-type">{type_label}</span></div>{paper_links(p, ui, language)}</div></div>
    </article>'''

MONTHS = {month: index for index, month in enumerate(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], 1)}
years = sorted({p['year'] for p in papers}, reverse=True)
asset_version = hashlib.sha256(((ROOT / 'static/css/academic.css').read_text() + (ROOT / 'static/js/academic.js').read_text()).encode()).hexdigest()[:10]


def local_period(value, language):
    if language == 'en':
        return value
    match = re.fullmatch(r'(\d{4}) – present', value)
    if match:
        return match[1] + '年至今'
    match = re.fullmatch(r'(\d{4}) – (\d{4})', value)
    if match:
        return match[1] + '—' + match[2] + '年'
    match = re.fullmatch(r'(\d{4}) & (\d{4})', value)
    if match:
        return match[1] + '年、' + match[2] + '年'
    value = re.sub(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4})', lambda m: m[2] + '年' + str(MONTHS[m[1]]) + '月', value)
    return value.replace(' – ', '—')


def render_page(language):
    ui = translations[language]['ui']
    zh = translations['zh']
    profile = {**site, **(zh['profile'] if language == 'zh' else {})}
    prefix = '../' if language == 'zh' else ''
    page_url = 'https://coderwzw.github.io/' + ('zh/' if language == 'zh' else '')
    display_name = site['chinese_name'] if language == 'zh' else site['name']
    alternate_name = site['name'] if language == 'zh' else site['chinese_name']
    socials = ''.join(link(item['url'], e(zh['link_labels'].get(item['label'], item['label']) if language == 'zh' else item['label']), 'social-link') for item in site['links'])
    bio = []
    for paragraph in profile['bio']:
        text = e(paragraph)
        names = [('高旻教授' if language == 'zh' else 'Prof. Min Gao', 'https://www.cse.cqu.edu.cn/info/2095/7111.htm'), ('尹宏志教授' if language == 'zh' else 'Prof. Hongzhi Yin', 'https://sites.google.com/view/hongzhi-yin/home')]
        for name, url in names:
            text = text.replace(e(name), link(url, e(name)))
        bio.append(f'<p>{text}</p>')

    directions = []
    research_overview = []
    research_anchors = ['research-security', 'research-agents', 'research-trust']
    for index, original in enumerate(site['research']):
        anchor = research_anchors[index]
        direction = {**original, **(zh['research'][anchor] if language == 'zh' else {})}
        works = ''.join(link(paper_url(by_id[key]), e(short_name(by_id[key], language))) for key in direction['works'])
        research_overview.append(link('#' + anchor, e(direction['title'])))
        directions.append(f'<article class="direction" id="{anchor}"><h3>{e(direction["title"])}</h3><div><p>{e(direction["description"])}</p><div class="direction-works">{works}</div></div></article>')

    news = []
    for item in site['news']:
        text = e(zh['news'][item['id']] if language == 'zh' else item['text'])
        if item.get('paper'):
            p = by_id[item['paper']]
            if 'has been accepted by' in item['text'] and p['kind'] == 'journal':
                text = ui['accepted_news'].format(venue='<strong>' + e(p['venue']) + '</strong>', paper=link(paper_url(p), e(short_name(p, language)), 'news-link', p['title']))
            elif language == 'en' and item['text'].startswith(short_name(p) + ':'):
                text = link(paper_url(p), e(short_name(p)), 'news-link', p['title']) + ':' + e(item['text'].split(':', 1)[1])
            else:
                text += ' ' + link(paper_url(p), e(ui['read_paper']), 'news-link')
        news_date = item['date']
        if language == 'zh':
            parts = item['datetime'].split('-')
            news_date = parts[0] + '年' + (str(int(parts[1])) + '月' if len(parts) > 1 else '')
        news.append(f'<li><time datetime="{e(item["datetime"])}">{e(news_date)}</time><p>{text}</p></li>')

    publications = []
    for year in years:
        rows = ''.join(render_paper(p, ui, language) for p in papers if p['year'] == year)
        publications.append(f'<section class="publication-year" aria-labelledby="year-{year}" data-year="{year}"><h3 id="year-{year}" class="year-heading">{year}</h3><div>{rows}</div></section>')

    projects = []
    for item in site['projects']:
        description = zh['projects'][item['name']] if language == 'zh' else item['description']
        projects.append(f'<article class="project"><div class="project-heading"><h3>{link(item["url"], e(item["name"]))}</h3><div class="project-links">{link(item["url"], e(ui["code"]))}{link(paper_url(by_id[item["paper"]]), e(ui["paper"]))}</div></div><p>{e(description)}</p></article>')

    education = []
    for original in site['education']:
        item = {**original, **(zh['education'][original['title']] if language == 'zh' else {})}
        education.append(f'<li><time>{e(local_period(item["date"], language))}</time><div><h3>{e(item["title"])}</h3><p>{e(item["detail"])}</p></div></li>')
    service_conferences = ''.join(f'<span>{e(name)}</span>' for name in site['service']['conferences'])
    service_journals = ''.join(f'<li>{e(name)}</li>' for name in site['service']['journals'])
    update_date = date.fromisoformat(site['updated'])
    updated = f'{update_date.year}年{update_date.month}月' if language == 'zh' else update_date.strftime('%B %Y')
    profile_description = ui['description'].format(name=display_name, alternate_name=alternate_name, position=profile['position'], affiliation=profile['affiliation'])
    jsonld = json.dumps({'@context': 'https://schema.org', '@type': 'Person', 'name': display_name, 'alternateName': alternate_name,
                        'url': page_url, 'image': 'https://coderwzw.github.io/' + site['photo'],
                        'email': site['email'], 'jobTitle': profile['position'],
                        'affiliation': {'@type': 'CollegeOrUniversity', 'name': profile['affiliation']},
                        'worksFor': {'@type': 'CollegeOrUniversity', 'name': profile['affiliation']},
                        'sameAs': [item['url'] for item in site['links']],
                        'knowsAbout': ['Recommender systems', 'AI agents', 'Adversarial machine learning', 'Recommendation denoising', 'Multi-agent systems']}, ensure_ascii=False).replace('<', '\\u003c')
    client_keys = ['switch_dark', 'switch_light', 'status_selected', 'status_all', 'publication_singular', 'publication_plural', 'copied', 'copy_status', 'copy_fallback']
    client_strings = json.dumps({**{key: ui[key] for key in client_keys}, 'author_alias': site['chinese_name']}, ensure_ascii=False).replace('<', '\\u003c')
    template = Template((ROOT / 'scripts/page.html').read_text())
    return template.substitute(
        **{'t_' + key: e(value) for key, value in ui.items()},
        name=e(site['name']), display_name=e(display_name), alternate_name=e(alternate_name),
        alternate_lang='en' if language == 'zh' else 'zh-Hans', language='zh-Hans' if language == 'zh' else 'en',
        locale='zh_CN' if language == 'zh' else 'en_US', page_url=page_url, prefix=prefix,
        english_href='../' if language == 'zh' else './', chinese_href='./' if language == 'zh' else 'zh/',
        english_current=' aria-current="page"' if language == 'en' else '', chinese_current=' aria-current="page"' if language == 'zh' else '',
        email=e(site['email']), affiliation=e(profile['affiliation']), school=e(profile['school']), position=e(profile['position']), photo=e(site['photo']),
        profile_description=e(profile_description), socials=socials, bio=''.join(bio), research=''.join(directions), research_overview=''.join(research_overview),
        news_recent=''.join(news[:3]), news_archive=''.join(news[3:]), news_archive_count=max(0, len(news) - 3), publications=''.join(publications),
        year_options=''.join(f'<option value="{y}">{y}</option>' for y in years), count=len(papers), selected_count=sum(p['selected'] for p in papers),
        publication_intro=e(ui['publication_intro']).replace('{name}', '<strong>' + e(site['name']) + '</strong>'),
        publication_count=e(ui['publication_count'].format(count=len(papers))), projects=''.join(projects), education=''.join(education),
        service_conferences=service_conferences, service_journals=service_journals, icon_sun=icon('sun'), icon_mail=icon('mail'), icon_search=icon('search'),
        updated=e(ui['updated'].format(date=updated)), year=site['updated'][:4], asset_version=asset_version, jsonld=jsonld, client_strings=client_strings,
    )


html = render_page('en')
chinese_html = render_page('zh')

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
outputs = {'index.html': html, 'zh/index.html': chinese_html, 'contents/home.md': home_md, 'contents/publications.md': publications_md,
           'contents/awards.md': awards_md, 'contents/config.yml': config,
           'contents/publications.bib': '\n\n'.join(bibtex(p) for p in papers) + '\n'}
stale = []
for filename, content in outputs.items():
    path = ROOT / filename
    if args.check:
        if not path.exists() or path.read_text() != content:
            stale.append(filename)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
if stale:
    raise SystemExit('Generated files are stale: ' + ', '.join(stale) + '. Run python3 scripts/build.py.')
print(f'{"Verified" if args.check else "Built"} {len(outputs)} files with {len(papers)} publication records.')
