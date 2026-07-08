"""Sync index.html's hardcoded MATCHES array (schedule page) with matches.json.

Strategy:
1. Load matches.json
2. Find the MATCHES array bounds in index.html
3. For each r16 entry in matches.json, update the corresponding MATCHES line in index.html
   to use real team names. (qf/sf/final/3rd stay 待定 - those are truly unknown yet.)
4. Add the API id if known, so the score-fetch logic can update hs/as when the game ends.
"""
import json
import re
from pathlib import Path

matches = json.loads(Path('matches.json').read_text(encoding='utf-8'))

# Build lookup: (date, time) → entry from matches.json
edits = {}
for m in matches:
    if m.get('phase') not in ('r16', 'qf'):
        continue  # r32 already has names hardcoded; r16 + qf sync team names from matches.json
    key = (m['date'], m['time'])
    edits[key] = {
        'home': m['home'],
        'away': m['away'],
        'id': 537378 + 0,  # placeholder; not in json, keep what was there
    }

# Actually we don't have id in matches.json; we need to keep existing id from index.html
# so we'll just update home/away fields and not touch id

INDEX_HTML = Path('index.html')
content = INDEX_HTML.read_text(encoding='utf-8')

# Locate the MATCHES array — find lines with r16 entries (待定 ones)
# Pattern: {date:'YYYY-MM-DD',time:'HH:MM',home:'待定',away:'待定',phase:'r16'}
pattern = re.compile(
    r"\{date:'(2026-\d{2}-\d{2})',time:'(\d{2}:\d{2})',home:'待定',away:'待定',phase:'(r16|qf)'\}"
)

def replace(m):
    date, time = m.group(1), m.group(2)
    key = (date, time)
    if key in edits:
        e = edits[key]
        # keep id field if any was after phase; we'll preserve it
        # Match had no id field, so just produce a clean one
        return f"{{date:'{date}',time:'{time}',home:'{e['home']}',away:'{e['away']}',phase:'{m.group(3)}'}}"
    return m.group(0)

new_content, count = pattern.subn(replace, content)
print(f'r16 待定 replaced: {count}')

# Verify
remaining = pattern.findall(new_content)
print(f'Remaining r16 待定 in index.html: {len(remaining)}')

INDEX_HTML.write_text(new_content, encoding='utf-8')
print('Saved.')