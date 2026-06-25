// Cloudflare Pages Function: /api/match/:id
// 單場比賽詳情（半場比分、主審、場地等），餵給前端的詳情彈窗。
// 依比賽 ID 各自邊緣快取 60 秒。

import { zhTeam, STAGE_ZH, groupZh } from '../../_teams.js';

export async function onRequestGet(context) {
  const id = context.params.id;
  if (!/^\d+$/.test(id)) {
    return new Response(JSON.stringify({ error: 'bad id' }), {
      status: 400,
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
    });
  }

  const cache = caches.default;
  const cacheKey = new Request(`https://fifa2026.calcnest.tw/api/match/${id}`);
  const cached = await cache.match(cacheKey);
  if (cached) return cached;

  const apiRes = await fetch(`https://api.football-data.org/v4/matches/${id}`, {
    headers: { 'X-Auth-Token': context.env.FOOTBALL_DATA_TOKEN },
  });
  if (!apiRes.ok) {
    return new Response(JSON.stringify({ error: 'upstream', status: apiRes.status }), {
      status: apiRes.status === 404 ? 404 : 502,
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
    });
  }

  const m = await apiRes.json();
  const s = m.score || {};
  const referee = (m.referees || []).find((r) => r.type === 'REFEREE');

  const out = {
    id: m.id,
    status: m.status,
    stage: STAGE_ZH[m.stage] || m.stage,
    group: groupZh(m.group),
    groupKey: m.group || null,          // 例：GROUP_A，前端用來撈小組排名
    matchday: m.matchday,
    venue: m.venue || null,
    home: m.homeTeam && m.homeTeam.name ? zhTeam(m.homeTeam.name) : null,
    away: m.awayTeam && m.awayTeam.name ? zhTeam(m.awayTeam.name) : null,
    homeCrest: m.homeTeam ? m.homeTeam.crest : null,
    awayCrest: m.awayTeam ? m.awayTeam.crest : null,
    fullTime: s.fullTime || null,
    halfTime: s.halfTime || null,
    duration: s.duration || null,
    penalties: s.penalties || null,
    referee: referee ? { name: referee.name, nationality: referee.nationality } : null,
    lastUpdated: m.lastUpdated,
  };

  const res = new Response(JSON.stringify(out), {
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'public, max-age=60',
      'Access-Control-Allow-Origin': '*',
    },
  });
  context.waitUntil(cache.put(cacheKey, res.clone()));
  return res;
}
