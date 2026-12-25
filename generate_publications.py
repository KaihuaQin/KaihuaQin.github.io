import re
from pathlib import Path

BIB_PATH = Path('publications.bib')

# Minimal BibTeX parser
def parse_bibtex(bib_content):
    entries = []
    entry = None
    for line in bib_content.splitlines():
        line = line.strip()
        if line.startswith('@'):
            if entry:
                entries.append(entry)
            entry = {'_type': line[1:line.index('{')], '_id': line[line.index('{')+1:line.index(',')].strip()}
        elif entry is not None and '=' in line:
            key, value = line.split('=', 1)
            value = value.strip().strip(',').strip('{}').strip('"')
            entry[key.strip()] = value
        elif entry is not None and line == '}':
            entries.append(entry)
            entry = None
    if entry:
        entries.append(entry)
    return entries

def convert_latex_chars(text):
    """Convert LaTeX special characters to Unicode"""
    latex_to_unicode = {
        # Umlaut/diaeresis
        '{\"a}': 'ä',
        '{\"o}': 'ö', 
        '{\"u}': 'ü',
        '{\"A}': 'Ä',
        '{\"O}': 'Ö',
        '{\"U}': 'Ü',
        '{\"e}': 'ë',
        '{\"i}': 'ï',
        '{\"E}': 'Ë',
        '{\"I}': 'Ï',
        # Alternative umlaut syntax
        r'{\\"a}': 'ä',
        r'{\\"o}': 'ö',
        r'{\\"u}': 'ü',
        r'{\\"A}': 'Ä',
        r'{\\"O}': 'Ö',
        r'{\\"U}': 'Ü',
        # Special characters
        r'{\ss}': 'ß',
        r'{\ae}': 'æ',
        r'{\AE}': 'Æ',
        r'{\oe}': 'œ',
        r'{\OE}': 'Œ',
        r'{\c c}': 'ç',
        r'{\c C}': 'Ç',
        # Acute accent
        r"{\\'a}": 'á',
        r"{\\'e}": 'é',
        r"{\\'i}": 'í',
        r"{\\'o}": 'ó',
        r"{\\'u}": 'ú',
        r"{\\'A}": 'Á',
        r"{\\'E}": 'É',
        r"{\\'I}": 'Í',
        r"{\\'O}": 'Ó',
        r"{\\'U}": 'Ú',
        # Grave accent
        r'{\`a}': 'à',
        r'{\`e}': 'è',
        r'{\`i}': 'ì',
        r'{\`o}': 'ò',
        r'{\`u}': 'ù',
        r'{\`A}': 'À',
        r'{\`E}': 'È',
        r'{\`I}': 'Ì',
        r'{\`O}': 'Ò',
        r'{\`U}': 'Ù',
        # Circumflex
        r'{\^a}': 'â',
        r'{\^e}': 'ê',
        r'{\^i}': 'î',
        r'{\^o}': 'ô',
        r'{\^u}': 'û',
        r'{\^A}': 'Â',
        r'{\^E}': 'Ê',
        r'{\^I}': 'Î',
        r'{\^O}': 'Ô',
        r'{\^U}': 'Û',
        # Tilde
        r'{\~a}': 'ã',
        r'{\~n}': 'ñ',
        r'{\~o}': 'õ',
        r'{\~A}': 'Ã',
        r'{\~N}': 'Ñ',
        r'{\~O}': 'Õ',
    }
    
    result = text
    for latex, unicode_char in latex_to_unicode.items():
        result = result.replace(latex, unicode_char)
    
    return result

def html_escape(text):
    # First convert LaTeX characters, then HTML escape
    text = convert_latex_chars(text)
    return (text.replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
                .replace('"', '&quot;'))

def format_authors(authors):
    # Split on ' and ', then split each name on ',' and reformat as 'First Last'
    names = [a.strip() for a in authors.split(' and ')]
    formatted = []
    for name in names:
        # Convert LaTeX characters first
        name = convert_latex_chars(name)
        
        if ',' in name:
            last, first = [x.strip() for x in name.split(',', 1)]
            full_name = f"{first} {last}".strip()
        else:
            full_name = name
        
        # Highlight Kaihua Qin's name
        if 'Kaihua Qin' in full_name:
            full_name = full_name.replace('Kaihua Qin', '<strong class="author-highlight">Kaihua Qin</strong>')
        
        formatted.append(full_name)
    return ', '.join(formatted)


# Years start open, newest first, until at least this many papers are showing.
# Older years start closed and open on click.
MIN_OPEN_PAPERS = 8

# Research areas a paper can list in publications.bib, e.g. areas={systems, ai}.
# Same names, order and colours as the map in index.html.
AREAS = {
    'systems': 'Decentralized systems',
    'agents': 'Secure agentic systems',
    'ai': 'AI for security',
    'economics': 'Cryptoeconomics',
}

# Short venue names in publications.bib that need spelling out on the page
VENUE_NAMES = {'S&P': 'IEEE S&P', 'Security': 'USENIX Security'}

# Tags such as SBC'23 that are shown as "Also presented at SBC'23"
ALSO_PRESENTED_AT = {
    'SBC': 'Science of Blockchain Conference',
    'CESC': 'Crypto Economics Security Conference',
}

# Links besides the paper itself, with their icons; the field in publications.bib is the
# lowercase label, for example website={https://...}
EXTRA_LINKS = {'Website': 'web', 'Blog': 'blog'}

SKIP_BIB_FIELDS = {'_type', '_id', 'abbr', 'areas', 'tags', 'arxiv', 'eprint', 'blog', 'website', 'pdf'}
BIB_FIELD_ORDER = [
    'author', 'title', 'editor', 'booktitle', 'journal', 'series', 'volume',
    'number', 'pages', 'publisher', 'address', 'organization', 'year', 'url',
    'doi',
]


def venue_label(entry):
    venue = re.sub(r'\s+\d{2}$', '', entry.get('abbr', ''))
    return html_escape(VENUE_NAMES.get(venue, venue))


def parse_tags(entry):
    raw = entry.get('tags', '')
    if not raw:
        return []
    return [tag.strip() for tag in raw.split(',') if tag.strip()]


def make_tags_html(entry):
    """Awards and other notes, then where else the paper was presented."""
    notes, talks = [], []
    for tag in parse_tags(entry):
        talk = re.fullmatch(r"(\w+)'(\d{2})", tag)
        if talk and talk[1] in ALSO_PRESENTED_AT:
            name = f'{ALSO_PRESENTED_AT[talk[1]]} 20{talk[2]}'
            talks.append(f'<abbr title="{html_escape(name)}">{html_escape(tag)}</abbr>')
            continue
        label = html_escape(tag.replace(' -- ', ', '))
        notes.append(f'<strong>{label}</strong>' if 'Award' in tag else label)

    parts = []
    if notes:
        parts.append(f"<span>{' &middot; '.join(notes)}</span>")
    if talks:
        parts.append(f"<span>Also presented at {' and '.join(talks)}</span>")
    return ' '.join(parts)


def make_areas_html(entry):
    areas = [area.strip() for area in entry.get('areas', '').split(',') if area.strip()]
    unknown = [area for area in areas if area not in AREAS]
    if unknown:
        raise ValueError(f"{entry['_id']}: unknown area {', '.join(unknown)} (use {', '.join(AREAS)})")
    if not areas:
        return '<span class="paper-areas"></span>'
    names = {area: name for area, name in AREAS.items() if area in areas}
    boxes = ''.join(f'<i class="area-box area-{area}" title="{name}"></i>' for area, name in names.items())
    return f'<span class="paper-areas" role="img" aria-label="{", ".join(names.values())}">{boxes}</span>'


def make_bibtex(entry):
    keys = [key for key in BIB_FIELD_ORDER if key in entry]
    keys += [key for key in entry if key not in SKIP_BIB_FIELDS and key not in keys]
    lines = [f"@{entry.get('_type', 'inproceedings')}{{{entry.get('_id', 'entry')},"]
    for key in keys:
        lines.append(f"  {key} = {{{entry[key]}}},")
    lines.append('}')
    return '\n'.join(lines)


def paper_links(entry):
    links = []
    if 'arxiv' in entry:
        links.append(('arXiv', f"https://arxiv.org/abs/{entry['arxiv']}"))
    if 'eprint' in entry:
        links.append(('ePrint', f"https://eprint.iacr.org/{entry['eprint']}"))
    if 'pdf' in entry:
        links.append(('PDF', entry['pdf']))
    if not links and 'url' in entry:
        links.append(('Paper', entry['url']))
    # Few papers have these, so they go first: the links are right-aligned
    # and the ones every paper has then line up down the list
    extras = [(label, entry[label.lower()]) for label in EXTRA_LINKS if label.lower() in entry]
    return extras + links


def make_link(label, url):
    return f'<a href="{html_escape(url)}" target="_blank" rel="noopener">{label}</a>'


def with_icon(icon, label):
    # The icons themselves are defined once, at the top of <body> in index.html
    return f'<svg class="icon" aria-hidden="true"><use href="#icon-{icon}" /></svg><span>{label}</span>'


def make_icon_link(label, url):
    icon = EXTRA_LINKS.get(label, 'file')
    return (f'<a class="icon-link" href="{html_escape(url)}" target="_blank" rel="noopener">'
            f'{with_icon(icon, label)}</a>')


def make_entry_html(entry):
    title = html_escape(entry.get('title', ''))
    links = paper_links(entry)
    tags = make_tags_html(entry)

    # The title opens the paper itself, so a website or blog post alone does not count
    paper_url = next((url for label, url in links if label not in EXTRA_LINKS), None)
    main = [
        f'<h4>{make_link(title, paper_url) if paper_url else title}</h4>',
        f'<p class="paper-authors">{format_authors(entry.get("author", ""))}</p>',
    ]
    if tags:
        main.append(f'<p class="paper-tags">{tags}</p>')

    actions = [make_icon_link(label, url) for label, url in links]
    actions.append(
        f'<button type="button" class="bibtex-copy icon-link" aria-label="Copy BibTeX for {title}" '
        f'data-bibtex="{html_escape(make_bibtex(entry))}">{with_icon("bibtex", "BibTeX")}</button>'
    )

    main_html = '\n              '.join(main)
    actions_html = '\n              '.join(actions)
    return f'''          <li class="paper">
            {make_areas_html(entry)}
            <div class="paper-main">
              {main_html}
            </div>
            <span class="paper-venue">{venue_label(entry)}</span>
            <div class="paper-links">
              {actions_html}
            </div>
          </li>'''


def load_entries():
    return parse_bibtex(BIB_PATH.read_text(encoding='utf-8'))


def make_year_html(year, entries, is_open):
    items = '\n'.join(make_entry_html(entry) for entry in entries)
    return f'''      <details class="year"{' open' if is_open else ''}>
        <summary><h3>{year}</h3></summary>
        <ul class="paper-list">
{items}
        </ul>
      </details>'''


def generate_publications_html():
    years = {}
    for entry in load_entries():
        years.setdefault(entry.get('year', '0'), []).append(entry)

    sections = []
    shown = 0
    for year in sorted(years, key=int, reverse=True):
        sections.append(make_year_html(year, years[year], is_open=shown < MIN_OPEN_PAPERS))
        shown += len(years[year])
    return '\n'.join(sections)


def update_index_html():
    index_path = Path('index.html')
    pub_html = generate_publications_html()
    index_content = index_path.read_text(encoding='utf-8')

    # Replace content between markers
    pattern = r'(<!-- PUBLICATIONS START -->)([\s\S]*?)(<!-- PUBLICATIONS END -->)'

    if re.search(pattern, index_content):
        new_content = re.sub(
            pattern,
            lambda m: m.group(1) + '\n' + pub_html + '\n      ' + m.group(3),
            index_content
        )
        index_path.write_text(new_content, encoding='utf-8')
        print("Updated index.html with new publications list.")
    else:
        print("Could not find markers in index.html")


def make_entry_md(entry):
    venue = re.sub(r'\s+\d{2}$', '', entry.get('abbr', ''))
    title = entry.get('title', '')
    authors = format_authors(entry.get('author', ''))
    authors = authors.replace('<strong class="author-highlight">', '**').replace('</strong>', '**')

    lines = [f"- **[{venue}]** {title}" if venue else f"- {title}"]
    lines.append(f"  - {authors}")

    tags = parse_tags(entry)
    if tags:
        lines.append(f"  - Tags: {'; '.join(tags)}")

    links = []
    if 'arxiv' in entry:
        links.append(f"[arXiv](https://arxiv.org/abs/{entry['arxiv']})")
    if 'eprint' in entry:
        links.append(f"[ePrint](https://eprint.iacr.org/{entry['eprint']})")
    if 'website' in entry:
        links.append(f"[Website]({entry['website']})")
    if 'blog' in entry:
        links.append(f"[Blog]({entry['blog']})")
    if 'pdf' in entry:
        links.append(f"[PDF]({entry['pdf']})")
    if links:
        lines.append(f"  - {' | '.join(links)}")

    return "\n".join(lines)


def generate_publications_md():
    entries = load_entries()
    years = {}
    for entry in entries:
        years.setdefault(entry.get('year', '0'), []).append(entry)

    md_sections = []
    for year in sorted(years.keys(), key=int, reverse=True):
        section = f"### {year}\n"
        for entry in years[year]:
            section += make_entry_md(entry) + "\n"
        md_sections.append(section)

    return "\n".join(md_sections)

def update_index_md():
    md_path = Path('index.md')
    if not md_path.exists():
        print("index.md not found, skipping.")
        return

    pub_md = generate_publications_md()
    md_content = md_path.read_text(encoding='utf-8')
    
    # Replace content between markers
    pattern = r'(<!-- PUBLICATIONS START -->)([\s\S]*?)(<!-- PUBLICATIONS END -->)'
    
    if re.search(pattern, md_content):
        new_content = re.sub(
            pattern, 
            lambda m: m.group(1) + '\n' + pub_md + '\n' + m.group(3),
            md_content
        )
        md_path.write_text(new_content, encoding='utf-8')
        print("Updated index.md with new publications list.")
    else:
        print("Could not find markers in index.md")

if __name__ == '__main__':
    update_index_html()
    update_index_md() 