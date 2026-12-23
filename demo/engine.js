// Browser version of the Python engine in src/claims. Agreement check: tests/claims/parity.py
const DAY = 864e5;
const toDate = s => new Date(s + 'T00:00:00Z');
const addDays = (s, n) => new Date(toDate(s).getTime() + n * DAY).toISOString().slice(0, 10);
const trDate = s => s.split('-').reverse().join('.');
const round2 = x => Math.round((x + Number.EPSILON) * 100) / 100;
const missingDocs = c => DATA.plan[c.coverage].docs.filter(d => !c.documents.includes(d));
const policyEnd = c => addDays(c.policy_start, 365);

function findReasons(c) {
  const p = DATA.plan[c.coverage], end = policyEnd(c), out = [];
  const add = (code, text, fixable, action) => out.push({ code, text, fixable, action });
  if (!(c.policy_start <= c.service_date && c.service_date < end))
    add('police', 'Hizmet tarihinde poliçe yürürlükte değil.', false, 'Tarih veya poliçe bilgisi hatalıysa düzeltme istenebilir.');
  if (c.excluded)
    add('genel_istisna', 'İşlem, planın genel istisnaları arasında.', false, 'Belgeyle giderilemez; itiraz varsa uzman değerlendirir.');
  if (c.personal === 'kapsam dışı')
    add('kisisel_istisna', 'Bu rahatsızlık kişisel istisnayla kapsam dışında.', false, 'Belgeyle giderilemez; itiraz varsa uzman değerlendirir.');
  const wait = addDays(c.policy_start, p.wait);
  if (c.first_year && c.service_date < wait)
    add('bekleme', `Bekleme süresi ${trDate(wait)} tarihinde doluyor.`, true,
      `${trDate(wait)} ve sonrasındaki hizmetler için${wait >= end ? ' poliçe yenilenirse' : ''} engel kalkar.`);
  if (c.used >= p.limit)
    add('limit', 'Teminatın yıllık limiti dolmuş.', true, `Limit, poliçe yenilenirse ${trDate(end)} tarihinde yenilenir.`);
  if (c.duplicate)
    add('mukerrer', 'Aynı fatura daha önce işleme alınmış.', true, 'Farklı bir hizmete aitse doğru fatura gönderilmeli.');
  const miss = missingDocs(c);
  if (miss.length)
    add('belge', `Eksik belge: ${miss.join(', ')}.`, true, `Şu belgeler tamamlanmalı: ${miss.join(', ')}.`);
  return out;
}

function decide(c, unusual = false) {
  const p = DATA.plan[c.coverage], reasons = findReasons(c);
  const afterLimit = Math.min(c.amount, Math.max(p.limit - c.used, 0));
  const eligible = c.personal === 'limitli' ? Math.min(afterLimit, c.personal_limit) : afterLimit;
  const rate = Math.min((c.in_network ? p.rin : p.rout) + (c.personal === 'ek katılım' ? c.personal_rate : 0), 1);
  const copay = round2(eligible * rate), payable = reasons.length ? 0 : round2(eligible - copay);
  const outcome = reasons.length ? (reasons.every(r => r.code === 'belge') ? 'Belge bekleniyor' : 'Ret önerisi')
    : unusual ? 'Uzman incelemesi' : eligible < c.amount ? 'Kısmi onay önerisi' : 'Onay önerisi';
  return { outcome, reasons, afterLimit, eligible: round2(eligible), overLimit: round2(c.amount - eligible), rate, copay, payable };
}

function applyFix(c, code) {
  const p = DATA.plan[c.coverage], later = (a, b) => a > b ? a : b, end = policyEnd(c);
  if (code === 'belge') return { ...c, documents: [...p.docs] };
  if (code === 'mukerrer') return { ...c, duplicate: false };
  if (code === 'bekleme') {
    const wait = addDays(c.policy_start, p.wait);
    if (wait < end) return { ...c, service_date: later(c.service_date, wait) };
  }
  if (code === 'bekleme' || code === 'limit')
    return { ...c, policy_start: end, service_date: later(c.service_date, end), used: 0, first_year: false };
  return null;
}

const FIX_ORDER = ['belge', 'mukerrer', 'bekleme', 'limit'];
function follow(c, reasons) {
  if (reasons.some(r => !r.fixable)) return null;
  for (const code of reasons.map(r => r.code).sort((a, b) => FIX_ORDER.indexOf(a) - FIX_ORDER.indexOf(b))) c = applyFix(c, code);
  return decide(c);
}
function explainPath(c, d) {
  if (!d.reasons.length) return { path: 'gerekmiyor', after: null };
  const after = follow(c, d.reasons);
  return after ? { path: after.reasons.length ? 'yetersiz' : 'doğrulandı', after } : { path: 'yok', after: null };
}

function expectedAmount(c) {
  const m = DATA.model, f = [['İşlem', c.procedure, m.procedure[c.procedure]], ['Şehir', c.city, m.city[c.city]],
    ['Hastane', c.hospital, m.hospital[c.hospital]]];
  const day = (toDate(c.service_date) - toDate('2026-01-01')) / DAY;
  const log = m.mean + f.reduce((a, x) => a + x[2], 0) + m.day * day / 365;
  return { expected: Math.exp(log), upper: Math.exp(log + m.threshold), unusual: Math.log(c.amount) - log > m.threshold, factors: f };
}
if (typeof module !== 'undefined') module.exports = { decide, explainPath, follow, expectedAmount };
