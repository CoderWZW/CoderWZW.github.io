# Zongwei Wang · Academic homepage

Personal academic website for **Zongwei Wang (王宗威)**, Assistant Professor at the School of Computing and Artificial Intelligence, Southwest Jiaotong University.

Live website: **https://coderwzw.github.io/**

The homepage is plain HTML, CSS, and JavaScript. It works on GitHub Pages without a package manager, a build service, an API key, or a third-party CDN. All biography and publication content is included directly in the HTML, so it remains readable without JavaScript.

## Update the content

1. Edit `contents/site.json`. It contains the biography, research directions, publications, updates, and experience. Project records are retained for future use; a separate project section is not displayed.
2. Update the corresponding Chinese text in `contents/i18n.json`. News items use stable `id` values; paper summaries use publication IDs. Keep titles, author lists, acceptance status, and links in `site.json`.
3. Run `python3 scripts/build.py` using Python 3.9 or later; only the standard library is required.
4. Commit the updated JSON and generated files, including `index.html` and `zh/index.html`.

To check generated files without changing them:

```sh
python3 scripts/build.py --check
node --check static/js/academic.js
```

No build command is required for deployment: GitHub Pages serves the committed files from the existing publishing branch.

## Files

| File | Purpose |
| --- | --- |
| `contents/site.json` | Source of truth for personal and academic content |
| `contents/i18n.json` | English and Chinese interface labels, plus Chinese content translations |
| `scripts/page.html` | HTML page template |
| `scripts/build.py` | Generates HTML, Markdown mirrors, and BibTeX |
| `index.html` | Generated, deployable homepage |
| `zh/index.html` | Generated Chinese homepage |
| `static/css/academic.css` | Responsive layout, themes, and print styles |
| `static/js/academic.js` | Publication filters, navigation, theme switch, and citation copying |
| `contents/publications.bib` | Downloadable bibliography |
| `contents/home.md`, `contents/publications.md`, `contents/awards.md` | Generated Markdown content for reuse |
| `static/assets/img/photo.jpg` | Existing homepage photograph |

The earlier theme files remain in the repository to preserve existing asset URLs and history; the new page uses `academic.css` and `academic.js`.

## Languages

The root URL **https://coderwzw.github.io/** always opens in English. Visitors can choose **中文** in the header to open **https://coderwzw.github.io/zh/**, or choose **EN** to return. Browser language and previous language selections do not change the English default.

Both pages are generated as complete HTML and can be switched without JavaScript. With JavaScript enabled, switching also preserves the current section or publication permalink. Search, filters, citation copying, theme controls, metadata, and accessibility labels use the current page language. Paper titles, author lists, venue names, and BibTeX remain in their original form for accurate retrieval and citation.

## Layout and browsing

The desktop layout keeps the profile in a sticky sidebar and puts the biography, recent news, and publications at the start of the main column. Research interests appear as a compact list within the biography, without a separate research section or navigation item. The top navigation remains visible on phones, with horizontal scrolling when needed.

The first three news items are shown initially; the remaining items are available under **Earlier updates**. Publication rows show the title, authors, venue, and links. Their **Summary** and **BibTeX** disclosures work without JavaScript. The complete publication list, research directions, and academic experience remain in the HTML. Code links are available on individual publication rows and through the GitHub profile.

## Publication records

Each record has a unique `id`, a title, an ordered `authors` array, a year, a venue, a `kind`, and topic tags. Supported kinds are `conference`, `journal`, `tutorial`, and `preprint`. Preprints require an `arxiv` identifier and are displayed with an explicit **Preprint** label.

For an accepted journal manuscript, set `kind` to `journal`, use the journal as `venue`, and add `status: "accepted"` with `accepted_date` in `YYYY-MM-DD` format. It displays **Accepted** and adds an acceptance note to BibTeX. Keep the public arXiv and code links until publisher metadata becomes available.

Set `selected` to `true` for a paper to appear in the initial Selected work view. The All work view includes every record. Optional fields include `doi`, `arxiv`, `paper`, `code`, `website`, `summary`, and `role`. Link only to public repositories. For records without a direct paper URL, the website shows **Find paper** and searches the title in Google Scholar.

A direct URL such as `https://coderwzw.github.io/#paper-coars` reveals and scrolls to that paper, even when it is outside the selected view.

## Content provenance

The November 2026 update retains the biography, education, academic service, and existing publication list from the previous homepage. It adds publicly available research from arXiv, publisher records, author publication pages, and the author's public GitHub repositories. Unpublished work is labeled as a preprint; a manuscript under review is not labeled as accepted.

Useful public records:

- [DBLP author record](https://dblp.org/pid/125/8211-2.html)
- [CoARS manuscript](https://arxiv.org/abs/2604.10029)
- [AgentCom preprint](https://arxiv.org/abs/2608.08417)
- [RuleAgent preprint](https://arxiv.org/abs/2503.23374) and [TOIS DOI](https://doi.org/10.1145/3841469)
- [Agent–human bias preprint](https://arxiv.org/abs/2601.00240)
- [Secure Recommender Systems survey DOI](https://doi.org/10.1145/3849811)
- [UQ publication records](https://about.uq.edu.au/experts-publication/10854/4748)

Professional roles and degree information are maintained from details confirmed by the author.
