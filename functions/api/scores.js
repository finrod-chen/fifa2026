// Cloudflare Pages Function: /api/scores
// 從 football-data.org 抓取世界盃比分，轉成前端 MATCHES 格式（台灣時間 + 中文隊名），
// 邊緣快取 60 秒，所有訪客共用同一份快取，不會超過免費方案的速率限制。

import { zhTeam } from '../_teams.js';

const API_URL = 'https://api.football-data.org/v4/competitions/WC/matches';

export async function onRequestGet(context) {
  const cache = caches.default;
  const cacheKey = new Request('https://fifa2026.calcnest.tw/api/scores');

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
  const matches = (data.matches || []).map((m) => {
    // UTC → 台灣時間（UTC+8），對齊前端 MATCHES 的 date/time 鍵
    const tw = new Date(new Date(m.utcDate).getTime() + 8 * 3600 * 1000);
    const iso = tw.toISOString();
    const out = {
      id: m.id,
      date: iso.slice(0, 10),
      time: iso.slice(11, 16),
      status: m.status,
    };
    if (m.homeTeam && m.homeTeam.name) out.home = zhTeam(m.homeTeam.name);
    if (m.awayTeam && m.awayTeam.name) out.away = zhTeam(m.awayTeam.name);

    const s = m.score || {};
    const ft = s.fullTime || {};
    const inPlay = m.status === 'IN_PLAY' || m.status === 'PAUSED';
    if ((inPlay || m.status === 'FINISHED') && ft.home !== null && ft.home !== undefined) {
      out.hs = ft.home;
      out.as = ft.away;
      if (s.duration === 'EXTRA_TIME') out.aet = true;
      if (s.duration === 'PENALTY_SHOOTOUT' && s.penalties) {
        out.pk = { h: s.penalties.home, a: s.penalties.away };
      }
      if (inPlay) out.live = true;
    }
    return out;
  });

  const res = new Response(
    JSON.stringify({ updated: new Date().toISOString(), matches }),
    {
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'public, max-age=60',
        'Access-Control-Allow-Origin': '*',
      },
    }
  );
  context.waitUntil(cache.put(cacheKey, res.clone()));
  return res;
}
