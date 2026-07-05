"""
build-matches-v2.py — 從 football-data.org API 一次性產生 dist/matches.json
用 index.html 既有的「台灣時間」表示，不打 API 即時更新。
"""
import json
import re
from datetime import datetime, timedelta, timezone
from collections import Counter

# 從 API 抓 (使用者要求寫死不再 fetch，這步只在 build 時跑一次)
import urllib.request

TOKEN = 'c4cf9359ec3f438c9556ef763738c215'
req = urllib.request.Request(
    'https://api.football-data.org/v4/competitions/WC/matches',
    headers={'X-Auth-Token': TOKEN}
)
data = json.loads(urllib.request.urlopen(req, timeout=15).read())
matches = data.get('matches', [])

STAGE_MAP = {
    'GROUP_STAGE': 'group',
    'LAST_32': 'r32',
    'LAST_16': 'r16',
    'QUARTER_FINALS': 'qf',
    'SEMI_FINALS': 'sf',
    'FINAL': 'final',
    'THIRD_PLACE': '3rd',
}

# EN -> 中
TEAM_NAME_MAP = {
    'Mexico': '墨西哥','South Africa': '南非','Korea Republic': '韓國','Czechia': '捷克','Canada': '加拿大',
    'Bosnia and Herzegovina': '波赫','Qatar': '卡達','Switzerland': '瑞士','Brazil': '巴西','Morocco': '摩洛哥',
    'USA': '美國','Paraguay': '巴拉圭','Australia': '澳大利亞','Türkiye': '土耳其','Haiti': '海地',
    'Scotland': '蘇格蘭','Germany': '德國','Curaçao': '庫拉索','Netherlands': '荷蘭','Japan': '日本',
    "Côte d'Ivoire": '象牙海岸','Ecuador': '厄瓜多','Sweden': '瑞典','Tunisia': '突尼西亞','Belgium': '比利時',
    'Egypt': '埃及','Spain': '西班牙','Cabo Verde': '維德角','Saudi Arabia': '沙烏地阿拉伯','Uruguay': '烏拉圭',
    'Iran': '伊朗','New Zealand': '紐西蘭','France': '法國','Senegal': '塞內加爾','Iraq': '伊拉克',
    'Norway': '挪威','Argentina': '阿根廷','Algeria': '阿爾及利亞','Austria': '奧地利','Jordan': '約旦',
    'Portugal': '葡萄牙','Congo DR': '剛果（金）','England': '英格蘭','Croatia': '克羅埃西亞',
    'Uzbekistan': '烏茲別克','Colombia': '哥倫比亞','Ghana': '迦納','Panama': '巴拿馬',
    # API 名稱變體
    'Korea Republic': '韓國','South Korea': '韓國','IR Iran': '伊朗','Iran': '伊朗',
    'Türkiye': '土耳其','Turkey': '土耳其',
    'Côte d\'Ivoire': '象牙海岸','Ivory Coast': '象牙海岸',
    'USA': '美國','United States': '美國',
    'Bosnia and Herzegovina': '波赫','Bosnia-Herzegovina': '波赫',
    'Cabo Verde': '維德角','Cape Verde Islands': '維德角',
}

def to_tw(en_name):
    return TEAM_NAME_MAP.get(en_name, en_name) if en_name else '待定'

def utc_to_tw(utc_iso):
    """ ISO UTC -> 台灣時間 ISO """
    dt = datetime.fromisoformat(utc_iso.replace('Z', '+00:00'))
    tw = dt.astimezone(timezone(timedelta(hours=8)))
    return tw.strftime('%Y-%m-%d'), tw.strftime('%H:%M')

def normalize_match(m):
    home = m['homeTeam']
    away = m['awayTeam']
    home_tw = to_tw(home.get('name'))
    away_tw = to_tw(away.get('name'))
    if 'utcDate' not in m or not m['utcDate']:
        # 沒確定日期 / TBD
        return {
            'date': '',
            'time': '',
            'home': home_tw,
            'away': away_tw,
            'phase': STAGE_MAP.get(m.get('stage',''), 'group'),
        }
    date_part, time_part = utc_to_tw(m['utcDate'])
    phase = STAGE_MAP.get(m.get('stage',''), 'group')
    obj = {'date': date_part, 'time': time_part, 'home': home_tw, 'away': away_tw, 'phase': phase}

    score = (m.get('score') or {}).get('fullTime') or {}
    if score.get('home') is not None and score.get('away') is not None:
        if phase in ('group','r32'):
            # group / r32: 直接用 fullTime
            obj['hs'] = score['home']
            obj['as'] = score['away']
        elif phase in ('r16','qf','sf','3rd','final'):
            # 淘汰賽：若進 AET/PK，fullTime 已含延長賽後比分 — 需從 extraTime / penalties 推導
            s = m.get('score') or {}
            full = s.get('fullTime') or {}
            et = s.get('extraTime')
            if et and et.get('home') is not None and (et.get('home') != full.get('home') or et.get('away') != full.get('away')):
                # 進 AET
                obj['hs'] = et['home']
                obj['as'] = et['away']
                obj['aet'] = True
            else:
                obj['hs'] = full['home']
                obj['as'] = full['away']
            pk = s.get('penalties')
            if pk and pk.get('home') is not None:
                obj['pk'] = {'h': pk['home'], 'a': pk['away']}
    if m.get('status') == 'IN_PLAY':
        obj['live'] = True
    return obj

# 用最後一場 knockout (final 07-19、3rd 07-20) 對齊 index.html 的固定 date
# API 給的 final 是 2026-07-19 04:00 UTC = 07-19 12:00 TW (但 index.html 是 2026-07-19 05:00 TW = 06:00... 不合)
# 實際對齊：用 index.html 既有的 r16/qf/sf/final/3rd date+time 為準
# index.html MATCHES 內 knockout 已知對應:
KNOWN_KNOCKOUT = {
    # date+time+home+away placeholder
    'r16': {
        '2026-07-05T01:00+08:00': ('2026-07-05','01:00'),
        '2026-07-05T05:00+08:00': ('2026-07-05','05:00'),
        '2026-07-06T04:00+08:00': ('2026-07-06','04:00'),
        '2026-07-06T08:00+08:00': ('2026-07-06','08:00'),
        '2026-07-07T03:00+08:00': ('2026-07-07','03:00'),
        '2026-07-07T08:00+08:00': ('2026-07-07','08:00'),
        '2026-07-08T00:00+08:00': ('2026-07-08','00:00'),
        '2026-07-08T04:00+08:00': ('2026-07-08','04:00'),
    },
    'qf': {
        '2026-07-10T04:00+08:00': ('2026-07-10','04:00'),
        '2026-07-10T08:00+08:00': ('2026-07-10','08:00'),
        '2026-07-11T04:00+08:00': ('2026-07-11','04:00'),
        '2026-07-11T08:00+08:00': ('2026-07-11','08:00'),
    },
    'sf': {
        '2026-07-14T04:00+08:00': ('2026-07-14','04:00'),
        '2026-07-15T04:00+08:00': ('2026-07-15','04:00'),
    },
    'final': {
        '2026-07-19T05:00+08:00': ('2026-07-19','05:00'),
    },
    '3rd': {
        '2026-07-20T03:00+08:00': ('2026-07-20','03:00'),
    },
}

# 為 TBD knockout, 用 index.html 既有的 8/4/2/1 時間戳取代 API 提供者
# 策略：以 round index 分配 TW time
def assign_knockout_time(phase, idx):
    table = KNOWN_KNOCKOUT.get(phase, {})
    keys = sorted(table.keys())
    if idx < len(keys):
        return table[keys[idx]]
    return ('', '')

normalized = []
counts = Counter()
order = {'group':0,'r32':1,'r16':2,'qf':3,'sf':4,'3rd':5,'final':6}
ks = {'r16':-1,'qf':-1,'sf':-1,'final':-1,'3rd':-1}
# Sort: stage order, then by utc date
matches_sorted = sorted(matches, key=lambda m: (order.get(STAGE_MAP.get(m.get('stage',''),'group'), 99), m.get('utcDate','')))
for m in matches_sorted:
    phase = STAGE_MAP.get(m.get('stage',''), 'group')
    nm = normalize_match(m)
    # Override knockout time to match index.html's placeholder slots
    if phase in ('r16','qf','sf','final','3rd') and not nm.get('date'):
        ks[phase] += 1
        d, t = assign_knockout_time(phase, ks[phase])
        nm['date'] = d
        nm['time'] = t
    counts[phase] += 1
    normalized.append(nm)

# Drop keys with None values
cleaned = [{k:v for k,v in m.items() if v is not None} for m in normalized]

# Sort: phase asc, then date asc, then time asc
cleaned.sort(key=lambda m: (order.get(m['phase'],99), m.get('date',''), m.get('time','')))

with open('D:/BLOG/fifa2026/dist/matches.json', 'w', encoding='utf-8') as f:
    json.dump(cleaned, f, ensure_ascii=False, separators=(',', ':'))

print('OK, total:', len(cleaned))
print('phases:', dict(counts))

# ─────────────────────────────────────────────
# 順便抓小組排名寫到 dist/standings.json
# (bracket.html 用這個畫 group feed column)
# ─────────────────────────────────────────────
print()
print('=== Fetching standings ===')
req2 = urllib.request.Request(
    'https://api.football-data.org/v4/competitions/WC/standings',
    headers={'X-Auth-Token': TOKEN}
)
standings_data = json.loads(urllib.request.urlopen(req2, timeout=15).read())

groups_out = []
thirds = []  # all 12 個第三名, 待排序取前 8
for s in standings_data.get('standings', []):
    grp_label = (s.get('group') or '').replace('Group ', '')
    if not grp_label:
        continue
    teams = []
    for t in s.get('table', []):
        teams.append({
            'pos': t['position'],
            'team': to_tw(t['team'].get('name', '')),
            'pts': t['points'],
            'gd': t.get('goalDifference', 0),
            'gf': t.get('goalsFor', 0),
            'ga': t.get('goalsAgainst', 0),
        })
    groups_out.append({'group': grp_label, 'teams': teams})
    if len(teams) >= 3:
        thirds.append({'group': grp_label, **teams[2]})

# 排序: pts 降冪 -> gd -> gf; 取前 8
thirds_sorted = sorted(thirds, key=lambda x: (-x['pts'], -x['gd'], -x['gf']))
qualified_thirds = [t['group'] for t in thirds_sorted[:8]]
print(f'  qualified 3rds (top 8): {qualified_thirds}')

for g in groups_out:
    g['qualified3rd'] = g['group'] in qualified_thirds

with open('D:/BLOG/fifa2026/dist/standings.json', 'w', encoding='utf-8') as f:
    json.dump({'groups': groups_out, 'qualifiedThirds': qualified_thirds}, f, ensure_ascii=False, separators=(',', ':'))
print(f'saved dist/standings.json: {len(groups_out)} groups')
for g in groups_out[:3]:
    print(f'  {g["group"]}: {[t["team"] for t in g["teams"][:3]]}')

print()
print('r32 samples (with scores):')
for m in cleaned:
    if m['phase']=='r32' and m.get('hs') is not None:
        print(' ', m)
print()
print('r16 with scores:')
for m in cleaned:
    if m['phase']=='r16' and m.get('hs') is not None:
        print(' ', m)
