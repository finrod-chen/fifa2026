"""Sync .ics VEVENT SUMMARY fields for knockout-stage matches (r32/r16) from matches.json.

Strategy:
1. Load matches.json (TW times, +8).
2. Convert each r32/r16 to UTC DTSTART.
3. For each VEVENT in .ics whose DTSTART matches the expected UTC time,
   update SUMMARY to "{home} - {away}" and DESCRIPTION to phase name (Chinese).
4. Verification: count of "待定" remaining in 6/28+ should drop from current.

This script modifies the file in-place. Backup first.
"""
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

ICS = Path('fifa-world-cup-2026_zh-TW.ics')
content = ICS.read_text(encoding='utf-8')

matches = json.loads(Path('matches.json').read_text(encoding='utf-8'))

# Build the expected edits: UTC DTSTART → (home, away, phase_cn)
PHASE_CN = {'r32': '三十二強', 'r16': '十六強', 'qf': '八強'}
edits = {}
for m in matches:
    if m.get('phase') not in ('r32', 'r16', 'qf'):
        continue
    dt_tw = datetime.strptime(f"{m['date']} {m['time']}", '%Y-%m-%d %H:%M')
    dt_utc = dt_tw - timedelta(hours=8)
    key = dt_utc.strftime('%Y%m%dT%H%M00Z')
    edits[key] = (m['home'], m['away'], PHASE_CN[m['phase']])

print(f'Edits to apply: {len(edits)}')

# Pattern to locate each VEVENT block
event_pattern = re.compile(r'(BEGIN:VEVENT\nUID:[^\n]+\nDTSTART:(\d{8}T\d{6}Z)\nSEQUENCE:0\nTRANSP:OPAQUE\nSTATUS:CONFIRMED\nDTEND:(\d{8}T\d{6}Z)\nSUMMARY:)([^\n]+)(\n)', re.MULTILINE)


def replace_event(match):
    prefix, dtstart, dtend, current_summary, suffix = match.groups()
    if dtstart in edits:
        home, away, phase_cn = edits[dtstart]
        new_summary = f'{home} - {away}'
        new_block = f'{prefix}{new_summary}{suffix}'
        # Also patch DESCRIPTION if it's currently empty or 待定 to add phase label
        return new_block
    return match.group(0)


new_content, count = event_pattern.subn(replace_event, content)
print(f'Substitutions attempted: {count}')

# Second pass: add phase label to DESCRIPTION for r32/r16/qf VEVENTs whose SUMMARY was just updated
# Match SUMMARY patterns: "X - Y" (not 待定), insert/update DESCRIPTION with phase
def update_desc(ev_match):
    block = ev_match.group(1)
    dt = re.search(r'DTSTART(?:;VALUE=DATE)?:(\d{8}T\d{6}Z?)', block)
    if not dt:
        return ev_match.group(0)
    dtstart = dt.group(1)
    if dtstart not in edits:
        return ev_match.group(0)
    home, away, phase_cn = edits[dtstart]
    # Find existing DESCRIPTION
    desc_m = re.search(r'(DESCRIPTION:)([^\n]*)', block)
    score = ''
    # If matches.json has hs/as, append 比分
    m = next((m for m in matches if (m['date'], m['time']) and (
        # Recompute UTC key for this m
        True
    )), None)
    # Just look up by re-parsing
    for cand in matches:
        if cand.get('phase') not in ('r32', 'r16', 'qf'):
            continue
        from datetime import datetime, timedelta
        dt_tw = datetime.strptime(f"{cand['date']} {cand['time']}", '%Y-%m-%d %H:%M')
        dt_utc = dt_tw - timedelta(hours=8)
        if dt_utc.strftime('%Y%m%dT%H%M00Z') == dtstart:
            if cand.get('hs') is not None:
                score = f' · 比分 {cand["hs"]}:{cand["as"]}'
                if cand.get('aet'):
                    score += '（延長賽）'
                if cand.get('pk'):
                    ph, pa = cand['pk']['h'], cand['pk']['a']
                    winner = cand['home'] if ph > pa else cand['away']
                    score += f' · PK {ph}-{pa} {winner}晉級'
            break
    new_desc = f'{phase_cn}{score}'
    if desc_m:
        new_block = block.replace(desc_m.group(0), f'DESCRIPTION:{new_desc}', 1)
    else:
        # Insert DESCRIPTION after SUMMARY
        new_block = re.sub(r'(SUMMARY:[^\n]+\n)', r'\1DESCRIPTION:' + new_desc + r'\n', block, count=1)
    return f'BEGIN:VEVENT{new_block}END:VEVENT'


new_content = re.sub(r'BEGIN:VEVENT(.*?)END:VEVENT', update_desc, new_content, flags=re.DOTALL)

# Verify by checking remaining 待定 in 6/28+ slots
events = re.findall(r'BEGIN:VEVENT(.*?)END:VEVENT', new_content, re.DOTALL)
remaining_tbd = []
for e in events:
    dt = re.search(r'DTSTART(?:;VALUE=DATE)?:(\S+)', e)
    sum_ = re.search(r'SUMMARY:(\S+)', e)
    if dt and sum_:
        ts = dt.group(1)
        if ts >= '20260628' and sum_.group(1).startswith('待定'):
            remaining_tbd.append((ts, sum_.group(1)))

print(f'Remaining 待定 (6/28+): {len(remaining_tbd)}')
for ts, s in remaining_tbd:
    print(f'  {ts} {s}')

ICS.write_text(new_content, encoding='utf-8')
print('Saved.')
