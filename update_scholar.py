"""Refresh the citation numbers in the CV from the Google Scholar profile it links to.

Called by update_cv.sh. Writes cv/scholar.tex, which cv/main.tex reads. If the profile
cannot be read or the numbers look wrong, the previous numbers and their date stay.
"""

import re
import subprocess
from datetime import date
from html import unescape
from pathlib import Path

CV = Path(__file__).resolve().parent / 'cv'
OUTPUT = CV / 'scholar.tex'
PROFILE = re.compile(r'https://scholar\.google\.com/citations\?user=[\w-]+')
MONTHS = ('January February March April May June July August September October '
          'November December').split()


def fetch(url):
    """The profile page. One request, no retries: Scholar blocks insistent visitors."""
    result = subprocess.run(
        ['curl', '-sSL', '--fail', '--max-time', '20', f'{url}&hl=en'],
        capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode:
        raise ValueError(result.stderr.strip() or 'the page did not load')
    return result.stdout


def parse(page):
    """The all-time column of the profile's table, e.g. {'citations': 4159, ...}."""
    numbers = {}
    for row in re.findall(r'<tr>(.*?)</tr>', page, re.S):
        cells = [unescape(re.sub(r'<[^>]+>', '', cell)).strip()
                 for cell in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
        if len(cells) >= 2 and cells[0].lower() in ('citations', 'h-index', 'i10-index'):
            digits = re.sub(r'\D', '', cells[1])
            if digits:
                numbers[cells[0].lower()] = int(digits)
    if len(numbers) != 3:
        raise ValueError('the numbers were not on the page (Scholar may be asking for a bot check)')
    return numbers


def previous():
    """Citations and date from the last successful update, or (None, None)."""
    text = OUTPUT.read_text(encoding='utf-8') if OUTPUT.exists() else ''
    citations = re.search(r'\\scholarcitations\}\{([\d,]+)\}', text)
    updated = re.search(r'\\scholardate\}\{([^}]*)\}', text)
    return (int(citations[1].replace(',', '')) if citations else None,
            updated[1] if updated else None)


def main():
    old, old_date = previous()
    try:
        profile = PROFILE.search((CV / 'main.tex').read_text(encoding='utf-8'))
        if not profile:
            raise ValueError('cv/main.tex has no link to a Scholar profile')
        new = parse(fetch(profile[0]))
        if old and not old * 0.9 <= new['citations'] <= old * 1.5:
            raise ValueError(f"citations went from {old:,} to {new['citations']:,}, which looks wrong; "
                             'if it is right, edit cv/scholar.tex')
    except (OSError, ValueError) as error:
        print(f'Google Scholar: {error}. Kept the numbers from {old_date or "before"}.')
        return

    today = date.today()
    text = f'''% Written by update_scholar.py in the website repository; edits here are overwritten
\\newcommand{{\\scholarcitations}}{{{new['citations']:,}}}
\\newcommand{{\\scholarhindex}}{{{new['h-index']}}}
\\newcommand{{\\scholaritenindex}}{{{new['i10-index']}}}
\\newcommand{{\\scholardate}}{{{MONTHS[today.month - 1]} {today.year}}}
'''
    if not OUTPUT.exists() or OUTPUT.read_text(encoding='utf-8') != text:
        OUTPUT.write_text(text, encoding='utf-8')
    print(f"Google Scholar: citations {new['citations']:,}, h-index {new['h-index']}, "
          f"i10-index {new['i10-index']}.")


if __name__ == '__main__':
    main()
