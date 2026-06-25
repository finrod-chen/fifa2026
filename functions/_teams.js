// 共用：football-data.org 英文隊名 → 本站中文隊名、賽事階段中文名。
// 檔名以底線開頭，Pages Functions 不會把它當成路由。

export const TEAM_ZH = {
  'Algeria': '阿爾及利亞',
  'Argentina': '阿根廷',
  'Australia': '澳大利亞',
  'Austria': '奧地利',
  'Belgium': '比利時',
  'Bosnia-Herzegovina': '波赫',
  'Brazil': '巴西',
  'Canada': '加拿大',
  'Cape Verde Islands': '維德角',
  'Colombia': '哥倫比亞',
  'Congo DR': '剛果（金）',
  'Croatia': '克羅埃西亞',
  'Curaçao': '庫拉索',
  'Czechia': '捷克',
  'Ecuador': '厄瓜多',
  'Egypt': '埃及',
  'England': '英格蘭',
  'France': '法國',
  'Germany': '德國',
  'Ghana': '迦納',
  'Haiti': '海地',
  'Iran': '伊朗',
  'Iraq': '伊拉克',
  'Ivory Coast': '象牙海岸',
  'Japan': '日本',
  'Jordan': '約旦',
  'Mexico': '墨西哥',
  'Morocco': '摩洛哥',
  'Netherlands': '荷蘭',
  'New Zealand': '紐西蘭',
  'Norway': '挪威',
  'Panama': '巴拿馬',
  'Paraguay': '巴拉圭',
  'Portugal': '葡萄牙',
  'Qatar': '卡達',
  'Saudi Arabia': '沙烏地阿拉伯',
  'Scotland': '蘇格蘭',
  'Senegal': '塞內加爾',
  'South Africa': '南非',
  'South Korea': '韓國',
  'Spain': '西班牙',
  'Sweden': '瑞典',
  'Switzerland': '瑞士',
  'Tunisia': '突尼西亞',
  'Turkey': '土耳其',
  'United States': '美國',
  'Uruguay': '烏拉圭',
  'Uzbekistan': '烏茲別克',
};

export const STAGE_ZH = {
  'GROUP_STAGE': '小組賽',
  'LAST_32': '三十二強',
  'LAST_16': '十六強',
  'QUARTER_FINALS': '四分之一決賽',
  'SEMI_FINALS': '準決賽',
  'THIRD_PLACE': '季軍賽',
  'FINAL': '決賽',
};

// 'GROUP_A' / 'Group A' → 'A組'
export function groupZh(group) {
  if (!group) return '';
  const letter = group.replace(/^GROUP[_ ]/i, '').trim();
  return letter ? `${letter}組` : '';
}

export function zhTeam(name) {
  return TEAM_ZH[name] || name;
}
