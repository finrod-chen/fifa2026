// Cloudflare Pages Function: /api/standings
// 12 個小組的積分榜（中文隊名），邊緣快取 5 分鐘。
// 詳情彈窗開啟時與 /api/match/:id 並行抓取，全站共用同一份快取。

import { zhTeam } from '../_teams.js';

const API_URL = 'https://api.football-data.org/v4/competitions/WC/standings';

export async function onRequestGet(context) {
  const cache = caches.default;
  const cacheKey = new Request('https://fifa2026.calcnest.tw/api/standings');
  const cached = await cache.match(cacheKey);
  if (cached) return cached;

  const apiRes = await fetch(API_URL, {
    headers: { 'X-Auth-Token': context.env.FOOTBALL_DATA_TOKEN },
  });
  if (!apiRes.ok) {
    return new Response(JSON.stringify({ error: 'upstream', status: apiRes.status }), {
      status: 502,
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
    });
  }

  const data = await apiRes.json();
  const groups = {};
  (data.standings || []).forEach((s) => {
    if (s.type !== 'TOTAL' || !s.group) return;
    // 'Group A' → 'GROUP_A'，和 match 資料的 group 鍵一致
    const key = s.group.toUpperCase().replace(/\s+/g, '_');
    groups[key] = s.table.map((row) => ({
      pos: row.position,
      team: zhTeam(row.team.name),
      played: row.playedGames,
      won: row.won,
      draw: row.draw,
      lost: row.lost,
      gd: row.goalDifference,
      pts: row.points,
    }));
  });

  const res = new Response(
    JSON.stringify({ updated: new Date().toISOString(), groups }),
    {
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'public, max-age=300',
        'Access-Control-Allow-Origin': '*',
      },
    }
  );
  context.waitUntil(cache.put(cacheKey, res.clone()));
  return res;
}
