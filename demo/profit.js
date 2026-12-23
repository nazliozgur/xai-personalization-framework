// Müşteri kârlılığı modülü (taslak). Birim maliyetler ve oranlar kurgusaldır.
const UNIT = { branch: 95, call: 40, digital: 1.5, service: 1200, lgd: 0.45, capital: 0.016 };
const PROFIT_ORDER = ['ucret', 'sube', 'marj'];

function profitLines(c) {
  return {
    loan: c.loan * c.margin, deposit: c.deposit * c.depositMargin, fees: c.fees - c.waived,
    channel: -(c.branch * UNIT.branch + c.call * UNIT.call + c.digital * UNIT.digital), service: -UNIT.service,
    risk: -c.loan * c.pd * UNIT.lgd, capital: -c.loan * UNIT.capital,
  };
}
const marginFloor = c => c.pd * UNIT.lgd + UNIT.capital + 0.005;

function decideProfit(c) {
  const lines = profitLines(c), net = Math.round(Object.values(lines).reduce((a, b) => a + b, 0));
  const income = lines.loan + lines.deposit + lines.fees, reasons = [];
  const add = (code, text, fixable, action) => reasons.push({ code, text, fixable, action });
  if (net < 0) {
    if (c.pd >= 0.12) add('risk', 'Beklenen kredi zararı yüksek.', false, 'Fiyatla çözülmez, risk birimi değerlendirir.');
    if (c.waived > 0) add('ucret', 'Ücret muafiyeti geliri düşürüyor.', true, 'Muafiyet, dönem sonunda yenilenmeyebilir.');
    if (c.branch * UNIT.branch > 0.3 * Math.max(income, 1)) add('sube', 'Şube işlemleri gelire göre pahalı.', true, 'Şube işlemlerinin %70’i mobile kayarsa maliyet düşer.');
    if (c.loan > 0 && c.margin < marginFloor(c)) add('marj', 'Kredi marjı riski ve sermayeyi karşılamıyor.', true, 'Kredi yenilenirken marj alt sınıra çekilebilir.');
    if (!reasons.length) add('hacim', 'Gelir, sabit hizmet giderini karşılamıyor.', false, 'Tek bir düzeltme yok, ilişki bütün olarak ele alınmalı.');
  }
  return { outcome: net < 0 ? 'Zarar ediyor' : net < 2000 ? 'Başa baş' : 'Kârlı', blocked: net < 0, net, lines, reasons };
}

function fixProfit(c, code) {
  if (code === 'ucret') return { ...c, waived: 0 };
  if (code === 'sube') { const move = Math.round(c.branch * 0.7); return { ...c, branch: c.branch - move, digital: c.digital + move }; }
  if (code === 'marj') return { ...c, margin: Math.max(c.margin, marginFloor(c)) };
  return null;
}
function followProfit(c, codes) {
  for (const k of [...codes].sort((a, b) => PROFIT_ORDER.indexOf(a) - PROFIT_ORDER.indexOf(b))) { c = fixProfit(c, k); if (!c) return null; }
  return decideProfit(c);
}

// Tekrarlanabilir sentetik müşteriler
function profitSample(n, seed = 7) {
  let s = seed; const r = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  return Array.from({ length: n }, () => {
    const fees = Math.round(400 + r() * 3600);
    return { loan: r() < 0.65 ? Math.round(20 + r() * 380) * 1000 : 0, margin: 0.01 + r() * 0.06, deposit: Math.round(r() * r() * 400) * 1000, depositMargin: 0.012 + r() * 0.015,
      fees, waived: r() < 0.3 ? Math.round(fees * (0.5 + r() * 0.5)) : 0, branch: Math.round(r() * r() * 60), call: Math.round(r() * 14), digital: Math.round(r() * 400), pd: 0.004 + r() * r() * r() * 0.16 };
  });
}
function measureProfit(n = 10000) {
  const loss = profitSample(n).map(c => [c, decideProfit(c)]).filter(x => x[1].blocked);
  const fixable = loss.filter(x => x[1].reasons.every(r => r.fixable));
  const all = fixable.filter(([c, d]) => !followProfit(c, d.reasons.map(r => r.code)).blocked);
  const first = all.filter(([c, d]) => followProfit(c, [d.reasons[0].code]).blocked);
  return { n, loss: loss.length, unfixable: loss.length - fixable.length, solved: all.length, notEnough: fixable.length - all.length, firstFails: first.length };
}
if (typeof module !== 'undefined') module.exports = { decideProfit, fixProfit, followProfit, profitSample, measureProfit, profitLines };
