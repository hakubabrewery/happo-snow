// Happo One snow, the next three days: a Home Screen widget for the free Scriptable app (iPhone and iPad).
// How to install it: https://hakubabrewery.github.io/happo-snow/widget.html
//
// What it shows: new snow in cm for today and the two days after (Japan dates) at mid-mountain (1,400 m) and
// the base (800 m) of Happo One, Hakuba. (Until 1 Jan 2027 the top, 1,830 m, was shown as well. CEO, 1 Jan
// 2027: "Let's just do mid and base snow forecasts on the widget, please." The full page still has the top.)
// Each figure is the middle of nine weather
// models, worked out the same way as the full page, https://hakubabrewery.github.io/happo-snow/ : each hour's
// precipitation becomes snow or rain by that hour's temperature, the hours are added up by day for each model,
// and the middle model is shown. A tap on the widget opens the full page.
//
// Temperatures and The Day (CEO, 1 Jan 2027: "add temperatures into it ... Also, a powder the day number"):
// beside each snow figure are that height's high and low for the day (the middle of the models' highs and lows,
// as on the page's day cards; CEO, 1 Jan 2027: "high and low please, keep The Day mid-mountain"), and "The Day"
// is the page's powder rating out of 10. At the base the temperatures shown are
// corrected from the weather agency's Hakuba village station, as the page's are; the snow figures and The Day
// keep the models' own temperatures, as on the page. If the station cannot be read, nothing is corrected.
//
// The week after (CEO, 1 Jan 2027: "In the space below The Day rating please put a simple graphic showing the
// forecast for the following week with total mid mountain snow falls by day and a temp line"): on the wide
// widget, a small chart of the seven days after the three shown. Bars are mid-mountain's new snow each day,
// with the cm beside them; the line is mid-mountain's high each day, and a dashed line named "0°" marks where
// 0 degrees is (CEO, 1 Jan 2027: "on the widget's temperature line for the week ahead forecast, please mark
// where 0 degrees is"). Each day's cm is written in its own column, inside the bar where the bar is tall
// enough and above it where it is not, and under the bar is the day with its date, "Sat 2" (CEO, 1 Jan 2027:
// "the snow depths underneath the chart at the bottom, the bar chart, the snow depths should actually be
// written in the actual column that the snow depth goes up, sometimes inside the actual bar itself and
// sometimes above the top of it. And then next to the day of the week it should be the actual date of the
// month." Until then the row under the bars read "Sat 12": the day, then the cm.)
//
// The village now (CEO, 1 Jan 2027: "Add a live temperature from the village weather station to the widget,
// please. Just small." and then "and add 24-hour fresh snow fallen in the village, please."): on the top line
// of the wide widget, after "HAPPO ONE": "Village −2.7° at 13:40 · 14 cm snow in 24 h". The two figures are in
// large letters and the words between them small (CEO, 1 Jan 2027: "remove the bottom line, which says how
// much snow is falling in the next 3 days or whatever, and instead use that space to enlarge the text at the
// top line, including the new snowfall and temperature right now"). The
// temperature is the newest the weather agency's Hakuba village station (701 m) has measured, to a tenth of a
// degree as on the page, with the Japan time it was measured (the station reports every 10 minutes). The snow is
// the station's own count of snow fallen in the 24 hours to its last full hour (it counts snow once an hour).
// It stands where the words "SNOW · HIGH/LOW °C" and "updated" with the time stood: for an hour on 1 Jan 2027
// it had a line of its own, which took 13 points from the chart of the week after, and the CEO chose the chart
// ("Yes to both the question and the suggestion", to keeping the chart at its full height and to the village
// taking the place of those words). When there is no temperature under an hour old, or the forecast could not
// be read, the top line is as it was: "HAPPO ONE · SNOW · HIGH/LOW °C" and "updated" or "saved" with the time.
// The snow is left out when the station gives none, or none under two hours old.
// So that the figure is worth calling live, the widget asks the iPhone to redraw it every 15 minutes (it was
// every hour), and reads the station each time. The forecast, a far bigger answer, is still read once an hour
// at most: between times the one kept on the phone is used. The iPhone has the last word on how often.
//
// Wide (medium) widget: both heights, with The Day for mid-mountain and the chart of the week after. Small widget: one height,
// mid-mountain unless the widget's "Parameter" says base, with that height's high, low and The Day.
// The wide widget sizes its boxes to the phone: see roomy() below.
// Lock Screen (rectangular): one height, a line of text for each day.
//
// It reads two addresses: www.jma.go.jp (the village station's readings) each time the iPhone redraws it, and
// api.open-meteo.com (the forecast) once an hour at most. It keeps the last answer on the phone so it still
// shows something with no signal. It sends nothing else anywhere and reads nothing from the phone.
// Weather data by Open-Meteo.com (CC BY 4.0), free for non-commercial use; station readings from the Japan
// Meteorological Agency. A forecast, not a promise.
//
// The factory original is tools/snow-forecast/widget.js; the public copy is widget.js in the happo-snow
// repository. The rain/snow line (ratio, rainPart), the "middle of the models" rule, the avalanche estimate and
// The Day are copied from the snow page (workbench/research/hakuba-market/happo-one-snow-forecast.html), where
// the reasons for every figure in them are written down: if they change there, change them here.

const PAGE = "https://hakubabrewery.github.io/happo-snow/";
const LAT = 36.697, LON = 137.815;
const HEIGHTS = [[1400, "Mid", "mid"], [800, "Base", "base"]];
const MODELS = ["jma_seamless", "ecmwf_ifs025", "gfs_seamless", "icon_seamless", "gem_seamless",
  "meteofrance_seamless", "ukmo_seamless", "cma_grapes_global", "ecmwf_aifs025_single"];
const REFRESH_MIN = 15;   // how often the widget asks the iPhone to redraw it: the village station is read each time
const FORECAST_MIN = 60;  // the forecast is read again only when the one kept on the phone is this many minutes old

// ---- the sums, as on the snow page -----------------------------------------------------------------------------
// All snow up to +1 degree, half up to +2, none above; colder snow is lighter and deeper.
const ratio = t => t > 2 ? 0 : t > 1 ? 0.5 : t > -3 ? 1 : t > -7 ? 1.3 : 1.6;
const rainPart = t => t > 2 ? 1 : t > 1 ? 0.5 : 0;
const median = a => { const b = [...a].sort((x, y) => x - y), n = b.length; return n ? (n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2) : null; };
const DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
// Today's date in Japan plus n days, whatever time zone the phone is in.
const japanDay = n => new Date(Date.now() + 9 * 3600e3 + n * 86400e3).toISOString().slice(0, 10);
const dayLabel = s => { const [y, m, d] = s.split("-").map(Number); return DOW[new Date(Date.UTC(y, m - 1, d)).getUTCDay()] + " " + d; };

// The day before a date, as text.
const prevDay = s => { const [y, m, d] = s.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d - 1)).toISOString().slice(0, 10); };
// A temperature as the page writes it: −6°, 0°, 3°.
const deg = v => v == null ? "–" : (Math.round(v) === 0 ? "0" : (v < 0 ? "−" : "") + Math.abs(Math.round(v))) + "°";
// A day's high and low in little room: −2/−14° (the page writes −2° / −14°).
const hiLo = x => x.hi == null ? "" : x.lo == null ? deg(x.hi) : deg(x.hi).slice(0, -1) + "/" + deg(x.lo);

// One model at one height: snow and rain by day (a day counts only with 20 or more of its hours).
function sumDaily(times, P, T) {
  const snow = {}, rain = {}, n = {};
  for (let i = 0; i < times.length; i++) {
    const p = P[i], t = T[i]; if (p == null || t == null) continue;
    const d = times[i].slice(0, 10);
    snow[d] = (snow[d] || 0) + p * ratio(t); rain[d] = (rain[d] || 0) + p * rainPart(t); n[d] = (n[d] || 0) + 1;
  }
  const out = {}; for (const d in n) if (n[d] >= 20) out[d] = { snow: snow[d], rain: rain[d] };
  return out;
}

// New snow and rain in three 8-hour parts of the day, for one model: morning 4:00-12:00, afternoon 12:00-20:00,
// night 20:00-4:00 (the hours after midnight belong to the night of the day before). Each part: [snow, rain, hours].
function sumParts(times, P, T) {
  const o = {};
  for (let i = 0; i < times.length; i++) {
    const p = P[i], t = T[i]; if (p == null || t == null) continue;
    const hr = +times[i].slice(11, 13); let d = times[i].slice(0, 10), k = hr < 12 ? 0 : hr < 20 ? 1 : 2;
    if (hr < 4) { d = prevDay(d); k = 2; }
    const a = (o[d] || (o[d] = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]))[k];
    a[0] += p * ratio(t); a[1] += p * rainPart(t); a[2]++;
  }
  return o;
}

// Day high and low, strongest hourly wind, and daytime (9:00-16:00) cloud for one model.
function extras(times, T, W, C) {
  const o = {};
  for (let i = 0; i < times.length; i++) {
    const d = times[i].slice(0, 10), hr = +times[i].slice(11, 13);
    const x = o[d] || (o[d] = { tmax: null, tmin: null, wind: null, cs: 0, cn: 0, n: 0 });
    const t = T[i]; if (t != null) { x.tmax = x.tmax == null ? t : Math.max(x.tmax, t); x.tmin = x.tmin == null ? t : Math.min(x.tmin, t); x.n++; }
    const w = W && W[i]; if (w != null) x.wind = x.wind == null ? w : Math.max(x.wind, w);
    const c = C && C[i]; if (c != null && hr >= 9 && hr <= 16) { x.cs += c; x.cn++; }
  }
  const out = {}; for (const d in o) { const x = o[d]; if (x.n >= 20) out[d] = { tmax: x.tmax, tmin: x.tmin, wind: x.wind, cloud: x.cn ? x.cs / x.cn : null }; }
  return out;
}

// The day's weather from the same figures as the snow, so the symbol agrees with the number.
function weather(x) {
  if (!x || x.med == null) return "none";
  if (x.med >= 10) return "heavy";
  if (x.med >= 1 && x.rain >= 2) return "sleet";
  if (x.med >= 1) return "snow";
  if (x.rain >= 2) return "rain";
  if (x.cloud == null) return "cloud";
  return x.cloud < 30 ? "sun" : x.cloud < 70 ? "part" : "cloud";
}

// Rough avalanche estimate, 1 to 5, from the weather alone: the page's avalanche(), without its wording. The Day
// below needs it (a 4 takes a point off, a 5 holds the day to 6). A runs over every day from a week back.
const FAR_SNOW = 1.6;
function avalanche(A) {
  let prev = 1, clear = 0, weak = 0; const far = japanDay(4);
  A.forEach((x, i) => {
    const hn = k => { const y = A[i - k]; return y && y.med > 0 ? y.med * (y.d >= far ? FAR_SNOW : 1) : 0; };
    const sn = hn(0), before = hn(1) + hn(2);
    const load = sn + 0.7 * hn(1) + 0.4 * hn(2);
    const W = x.wind || 0, R = x.rain || 0, tx = x.tmax, tn = x.tmin;
    if (sn < 1 && R < 1 && x.cloud != null && x.cloud < 40 && tn != null && tn <= -3) clear++;
    else { if (sn >= 5 && clear >= 3) weak = 5; clear = 0; }
    let C = 40;
    const windy = W >= 15 && (sn >= 1 || before >= 5);
    if (windy) C -= 10;
    const cold = tx != null && tx <= -6 && load >= 5; if (cold) C -= 5;
    if (weak > 0) C -= 5;
    const r = load / C;
    let lv = r < 0.3 ? 1 : r < 1 ? 2 : r < 2 ? 3 : (load >= 120 && sn >= 40) ? 5 : 4;
    if (lv < 2 && W >= 15 && before >= 10) lv = 2;
    if (R >= 2) {
      if (R >= 10) { lv = lv >= 4 ? lv : lv + 1; if (load >= 15 || R >= 20) lv = Math.max(lv, 3); }
      lv = Math.max(lv, 2);
    }
    if (tx != null && tx >= 3 && before >= 20) lv = lv >= 4 ? lv : lv + 1;
    else if (tx != null && tx >= 8) lv = Math.max(lv, 2);
    if (lv < prev - 1) lv = prev - 1;
    x.av = { lv }; prev = lv; if (weak > 0) weak--;
  });
}

// "The Day": how close a day comes to deep, perfect powder riding, out of 10. The page's theDay() for powder,
// without its wording. In short: fresh untracked snow against 30 cm (this morning's and last night's in full,
// yesterday afternoon's 0.6, yesterday morning's 0.3, the day before's 0.2), cold and sun; a sunny, cold day on
// snow that has stayed cold scores up to 7 with nothing new; heavy snow in the day adds a point below the top and
// takes one off at the top; rain, an avalanche estimate of 4 or 5 and lift-stopping wind pull it down.
function theDay(A, e) {
  const cl = v => Math.max(0, Math.min(1, v));
  A.forEach((x, i) => {
    x.day = null;
    const a = A[i - 1], b = A[i - 2];
    if (!a || !b || x.tmax == null) return;
    const part = (y, k) => { const ps = (y.parts || []).filter(Boolean), pt = ps.reduce((t, q) => t + q.snow, 0); return Math.max(0, y.med) * (y.parts && pt >= 0.5 ? (y.parts[k] ? y.parts[k].snow : 0) / pt : 1 / 3); };
    const am = part(x, 0), night = part(a, 2), yday = 0.6 * part(a, 1) + 0.3 * part(a, 0), older = 0.2 * Math.max(0, b.med);
    const fresh = am + night + yday + older;
    const sun = x.cloud == null ? 0.5 : cl((80 - x.cloud) / 50), cold = cl((1 - x.tmax) / 3);
    let since = 0, keep = 0;
    for (let k = 1; k <= i; k++) {
      const y = A[i - k + 1]; if (y.tmax == null || y.tmin == null || y.tmax > 4 || (y.tmax + y.tmin) / 2 > 0 || y.rain >= 2) break;
      if (A[i - k].med >= 5) { since = k; break; }
    }
    if (since) keep = Math.max(0, 3 - 0.5 * Math.max(0, since - 2)) * (0.5 + 0.5 * sun) * cl(-(x.tmax + x.tmin) / 4);
    const base = 2 + sun * (1 + cold) + keep, full = Math.max(base, 10 * (0.7 + 0.2 * cold + 0.1 * sun));
    let v = base + (full - base) * cl(fresh / 30);
    if (part(x, 0) + part(x, 1) >= 8) {
      if (e >= 1800) v = Math.max(0, v - 1);
      else v = Math.max(v, Math.min(9, v + 1));
    }
    const wet = y => y.rain >= 5 || (y.rain >= 2 && y.rain > Math.max(0, y.med) / 5);
    if (wet(x)) v = Math.min(v, x.med < 1 ? 1 : 2);
    else {
      if (wet(a)) {
        const rp = a.parts || []; let k = -1;
        for (let j = 2; j >= 0; j--) if (rp[j] && rp[j].rain >= 1) { k = j; break; }
        if (k < 0) { k = 1; let best = 0; rp.forEach((p, j) => { if (p && p.rain > best) { best = p.rain; k = j; } }); }
        const direct = (k < 2 ? part(a, k + 1) : part(x, 0)) >= 0.5, mild = !direct && !(x.tmin != null && x.tmin <= -2), soft = direct || mild;
        const cover = [0, 1, 2].reduce((t, j) => t + (j > k ? part(a, j) : 0), 0) + part(x, 0) + 0.5 * part(x, 1);
        const cap = soft ? (cover >= 25 ? 10 : cover >= 15 ? 8 + 2 * (cover - 15) / 10 : 2 + 6 * cover / 15)
                         : (cover >= 30 ? 10 : cover >= 25 ? 8 + 2 * (cover - 25) / 5 : cover >= 15 ? 5 + 3 * (cover - 15) / 10 : 2 + 3 * cover / 15);
        v = Math.min(v, cap);
      }
      if (x.rain >= 2 || (!wet(a) && a.rain >= 2)) v = Math.max(0, v - 1);
    }
    if (x.av && x.av.lv >= 4) v = x.av.lv >= 5 ? Math.min(v, 6) : Math.max(0, v - 1);
    const w = x.wind;
    if (w != null && w >= 18) v = Math.max(0, v - (w >= 20 ? 4 : 2));
    x.day = Math.round(v);
  });
}

// The village weather station (JMA AMeDAS 48141, 701 m), as on the page: each model's base temperatures are
// shifted by that model's gap to what the station measured. An hour already measured shows the measured
// temperature brought up to 800 m; an hour to come is shifted by the model's average gap over the last three
// measured hours, fading to about a third every 8 hours, and a gap is never taken as more than 4 degrees.
// Only the base temperatures SHOWN are corrected. Readings over three hours old are not used.
// last: the newest temperature measured, at any ten minutes, and its Japan time; snow24: the newest count of
// snow fallen in 24 hours (cm, given on the hour) and its time. Both are for the wide widget's top line.
const STN = { id: "48141", alt: 701 };
const STN_LAPSE = 0.0065 * (800 - STN.alt), STN_TAU = 8, STN_CAP = 4;
async function loadStation() {
  try {
    const ask = u => { const r = new Request(u); r.timeoutInterval = 10; return r; };
    const lt = (await ask("https://www.jma.go.jp/bosai/amedas/data/latest_time.txt").loadString()).trim();
    const t0 = Date.parse(lt); if (!(Date.now() - t0 < 3 * 3600e3)) throw new Error("station readings are old");
    const jst = ms => new Date(ms + 9 * 3600e3).toISOString();
    const blocks = new Set();  // the readings come in 3-hour files; the last nine cover 24 hours
    for (let k = 0; k < 9; k++) { const x = jst(t0 - k * 3 * 3600e3); blocks.add(x.slice(0, 10).replace(/-/g, "") + "_" + String(Math.floor(+x.slice(11, 13) / 3) * 3).padStart(2, "0")); }
    const files = await Promise.all([...blocks].map(b => ask("https://www.jma.go.jp/bosai/amedas/data/point/" + STN.id + "/" + b + ".json").loadJSON().catch(() => null)));
    const obs = {}, val = a => a && a[0] != null && a[1] === 0 ? a[0] : null;  // [value, quality flag]; 0 is a normal reading
    let last = null, snow24 = null;
    for (const f of files) if (f && typeof f === "object") for (const k in f) {
      const t = val(f[k] && f[k].temp); if (t == null) continue;
      const key = k.slice(0, 4) + "-" + k.slice(4, 6) + "-" + k.slice(6, 8) + "T" + k.slice(8, 10) + ":" + k.slice(10, 12);
      if (k.slice(10, 12) === "00") obs[key] = t;  // the correction uses the readings on the hour
      if (!last || key > last.key) last = { key, temp: t };
      const s24 = val(f[k].snow24h); if (s24 != null && (!snow24 || key > snow24.key)) snow24 = { key, cm: s24 };
    }
    const hrs = Object.keys(obs).sort(); if (hrs.length < 2) throw new Error("too few readings");
    return { t0: hrs[hrs.length - 1], recent: hrs.slice(-3), obs, last, snow24 };
  } catch (e) { return null; }
}
// One model's base temperatures corrected by its gap to the station. T: the model's hourly temperatures at 800 m.
function stnCorrect(S, times, T) {
  const own = {}; times.forEach((t, i) => { if (S.obs[t] != null && T[i] != null) own[t] = T[i] + STN_LAPSE - S.obs[t]; });
  const g = S.recent.map(t => own[t]).filter(x => x != null);
  const gap = g.length >= 2 ? g.reduce((a, x) => a + x, 0) / g.length : null;
  const cl = x => Math.max(-STN_CAP, Math.min(STN_CAP, x)), t0 = Date.parse(S.t0 + ":00+09:00");
  return { gap, T: T.map((t, i) => {
    if (t == null) return t;
    const tm = times[i];
    if (own[tm] != null) return t - cl(own[tm]);
    if (gap == null || tm <= S.t0) return t;
    return t - cl(gap) * Math.exp(-(Date.parse(tm + ":00+09:00") - t0) / 3600e3 / STN_TAU);
  }) };
}

// api: Open-Meteo's answer, one entry per height in the order of HEIGHTS. days: the three dates to show.
// stn: the village station's readings, or null. Each day's hi and lo are the temperatures to show.
// weekDays: the dates of the week after, for the chart (mid-mountain only); out.week holds those the models reach.
// For each height the days run from a week back to the last day shown, as on the page, because the avalanche
// estimate and The Day look back at the snow and weather already past.
function compute(api, days, stn, weekDays) {
  const out = { days, heights: {}, week: [] };
  const last = weekDays && weekDays.length ? weekDays[weekDays.length - 1] : days[days.length - 1];
  // the page leaves the Japanese model out of the middle from three days ahead: that is every day of the week after
  const jmaOut = (m, d) => m === "jma_seamless" && d >= japanDay(3);
  HEIGHTS.forEach(([e], i) => {
    const h = api[i] && api[i].hourly, per = {}, ext = {}, extS = {}, prt = {}, parts = {};
    if (h) for (const m of MODELS) {
      const P = h["precipitation_" + m], T = h["temperature_2m_" + m];
      if (P && T) { per[m] = sumDaily(h.time, P, T); ext[m] = extras(h.time, T, h["wind_speed_10m_" + m], h["cloud_cover_" + m]); prt[m] = sumParts(h.time, P, T); }
    }
    // the base only: day high and low from the temperatures corrected from the village station, for showing
    if (h && e === 800 && stn) for (const m of MODELS) {
      const T = h["temperature_2m_" + m]; if (!T) continue;
      const c = stnCorrect(stn, h.time, T); if (c.gap == null) continue;
      extS[m] = extras(h.time, c.T, null, null);
    }
    // each part of the day: the middle of the models that cover at least 7 of its 8 hours
    for (const d of new Set(Object.values(prt).flatMap(o => Object.keys(o)))) parts[d] = [0, 1, 2].map(k => {
      const v = MODELS.filter(m => !jmaOut(m, d) && prt[m] && prt[m][d] && prt[m][d][k][2] >= 7).map(m => prt[m][d][k]);
      return v.length >= 3 ? { snow: median(v.map(a => a[0])), rain: median(v.map(a => a[1])) } : null;
    });
    const all = [...new Set(Object.values(per).flatMap(o => Object.keys(o)))].sort().filter(d => d <= last).map(d => {
      const cv = MODELS.filter(m => !jmaOut(m, d) && per[m] && per[m][d]).map(m => per[m][d]);
      const xs = MODELS.filter(m => ext[m] && ext[m][d]).map(m => ext[m][d]);
      const mx = k => { const a = xs.map(o => o[k]).filter(v => v != null); return a.length >= 2 ? median(a) : null; };
      const xsS = MODELS.filter(m => extS[m] && extS[m][d]).map(m => extS[m][d]);
      const mxS = k => { const a = xsS.map(o => o[k]).filter(v => v != null); return a.length >= 3 ? median(a) : null; };
      const tmax = mx("tmax"), tmin = mx("tmin"), tmaxS = mxS("tmax"), tminS = mxS("tmin");
      return { d, n: cv.length, parts: parts[d] || null, tmax, tmin, hi: tmaxS != null ? tmaxS : tmax, lo: tminS != null ? tminS : tmin, wind: mx("wind"), cloud: mx("cloud"),
        med: cv.length >= 3 ? median(cv.map(v => v.snow)) : null, rain: cv.length >= 3 ? median(cv.map(v => v.rain)) : null };
    }).filter(x => x.med != null);
    avalanche(all);
    theDay(all, e);
    const daily = days.map(d => {
      const x = all.find(y => y.d === d) || { d, n: 0, med: null, rain: null, cloud: null, tmax: null, tmin: null, hi: null, lo: null, wind: null, day: null };
      x.wx = weather(x);
      return x;
    });
    // the three-day total: each model's own three days added up, then the middle model (the page's "Next 3 days")
    const t = MODELS.filter(m => per[m] && days.every(d => per[m][d])).map(m => days.reduce((s, d) => s + per[m][d].snow, 0));
    out.heights[e] = { daily, total: t.length >= 3 ? median(t) : null };
    // the week after: the day's new snow, rain and high, and how many models the snow rests on (the page shows a day pale under five)
    if (e === 1400 && weekDays) out.week = weekDays.map(d => all.find(y => y.d === d)).filter(Boolean).map(x => ({ d: x.d, med: x.med, rain: x.rain, hi: x.tmax, n: x.n }));
  });
  return out;
}

// ---- reading the forecast --------------------------------------------------------------------------------------
async function loadForecast() {
  const fm = FileManager.local();
  const file = fm.joinPath(fm.cacheDirectory(), "happo-snow-widget-3.json");  // -3: the answers kept by earlier versions have three heights, the top first
  const url = "https://api.open-meteo.com/v1/forecast?latitude=" + HEIGHTS.map(() => LAT).join(",") +
    "&longitude=" + HEIGHTS.map(() => LON).join(",") + "&elevation=" + HEIGHTS.map(h => h[0]).join(",") +
    "&hourly=precipitation,temperature_2m,cloud_cover,wind_speed_10m&timezone=Asia%2FTokyo&models=" + MODELS.join(",") +
    // a week back, for the avalanche estimate and The Day; ten days ahead: the three shown and the week after
    "&past_days=7&forecast_days=10";
  let kept = null;  // the last answer kept on the phone: { at: when the forecast was read, api, stn }
  if (fm.fileExists(file)) {
    try { const c = JSON.parse(fm.readString(file)); if (c && Array.isArray(c.api) && c.api.length === HEIGHTS.length && c.api[0].hourly) kept = c; } catch (e) { }
  }
  // the kept forecast is under an hour old: only the village station is read again. If it cannot be read, the
  // kept readings still correct the base (they are at most an hour old), and village() decides what the top line says.
  const age = kept ? Date.now() - kept.at : -1;
  if (kept && age >= 0 && age < FORECAST_MIN * 60e3) {
    const stn = await loadStation();
    if (stn) { try { fm.writeString(file, JSON.stringify({ at: kept.at, api: kept.api, stn })); } catch (e) { } }
    return { at: kept.at, api: kept.api, stn: stn || kept.stn || null, stale: false };
  }
  try {
    const req = new Request(url);
    req.timeoutInterval = 20;
    const [api, stn] = await Promise.all([req.loadJSON(), loadStation()]);  // the station never stops the forecast: unread, it is null
    if (!Array.isArray(api) || api.length !== HEIGHTS.length || !api[0].hourly) throw new Error((api && api.reason) || "unexpected answer");
    fm.writeString(file, JSON.stringify({ at: Date.now(), api, stn }));
    return { at: Date.now(), api, stn, stale: false };
  } catch (e) {
    // no signal or the service is down: show the last answer kept on the phone, and say how old it is
    return kept ? { at: kept.at, api: kept.api, stn: kept.stn || null, stale: true } : null;
  }
}

// ---- drawing ---------------------------------------------------------------------------------------------------
const WHITE = Color.white();
const DIM = new Color("#ffffff", 0.45);
const SOFT = new Color("#ffffff", 0.72);
const BRIGHT = new Color("#8fd8ff");
const ORANGE = new Color("#ffb347");
const HOT = new Color("#ffd24a");
const TEMP_LINE = new Color("#ff8a70");
const SYMBOL = { heavy: "snowflake", snow: "cloud.snow.fill", sleet: "cloud.sleet.fill", rain: "cloud.rain.fill", sun: "sun.max.fill", part: "cloud.sun.fill", cloud: "cloud.fill" };
const SYMBOL_COLOUR = { heavy: BRIGHT, snow: WHITE, sleet: WHITE, rain: ORANGE, sun: HOT, part: WHITE, cloud: SOFT };
const WORD = { heavy: "heavy snow", snow: "snow", sleet: "snow and rain", rain: "rain", sun: "sunny", part: "sunny spells", cloud: "cloudy" };

// What a day's box says: the snow in cm from 1 cm up, "rain" for 2 mm or more of rain and no snow, otherwise a dash.
function amount(x) {
  if (!x || x.med == null) return ["?", DIM];
  if (x.med >= 1) return [Math.round(x.med) + " cm", x.med >= 10 ? BRIGHT : WHITE];
  if (x.rain >= 2) return ["rain", ORANGE];
  return ["–", DIM];
}
const clock = ms => { const d = new Date(ms); return String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0"); };
const stamp = f => f.stale ? "saved " + clock(f.at) + ", no signal" : "updated " + clock(f.at);
// The village station's newest reading, if it is worth calling live: measured under an hour ago, and not shown
// beside a forecast that could not be read. Otherwise null, and the top line is the title and "updated".
// snow: the snow fallen in 24 hours, in cm, if the station gave a count under two hours old; otherwise null.
function village(f) {
  const L = !f.stale && f.stn && f.stn.last;
  if (!L || typeof L.temp !== "number") return null;
  const ago = key => Date.now() - Date.parse(key + ":00+09:00");
  if (!(ago(L.key) >= -10 * 60e3 && ago(L.key) < 60 * 60e3)) return null;
  const S = f.stn.snow24, snow = S && typeof S.cm === "number" && ago(S.key) >= -10 * 60e3 && ago(S.key) < 120 * 60e3 ? S.cm : null;
  return { key: L.key, temp: L.temp, snow };
}
// A measured temperature to a tenth of a degree: −1.0°, 0.3°.
const deg1 = v => { const r = Math.round(v * 10) / 10; return (r < 0 ? "−" : "") + Math.abs(r).toFixed(1) + "°"; };

function text(stack, s, font, colour) {
  const t = stack.addText(s);
  t.font = font; t.textColor = colour; t.lineLimit = 1; t.minimumScaleFactor = 0.6;
  return t;
}
// A box of fixed width with its content in the middle, so the columns line up.
// A spacer with no length (addSpacer()) is never thinner than about 10 points on the iPhone (measured on the
// CEO's, 1 Jan 2027: text in a 47-point box beside one was squeezed to 37). Every box that holds one must have
// those 10 points to give, or its text is squeezed or the row runs off the widget.
const FLEX = 10;
function cell(row, width) {
  const c = row.addStack();
  c.layoutHorizontally(); c.centerAlignContent();
  c.size = new Size(width, 0);
  return c;
}
// A box of fixed width holding one thing against its left edge and another against its right.
function pair(row, width, left, right) {
  const c = cell(row, width);
  left(c); c.addSpacer(); right(c);
  return c;
}
// A box of fixed width with its content in the middle.
function middle(row, width, fill) {
  const c = cell(row, width);
  c.addSpacer(); fill(c); c.addSpacer();
  return c;
}
function symbol(stack, kind, size) {
  if (!SYMBOL[kind]) return;
  try {
    const s = SFSymbol.named(SYMBOL[kind]);
    s.applyFont(Font.systemFont(size));
    const img = stack.addImage(s.image);
    img.imageSize = new Size(size + 2, size + 2);
    img.tintColor = SYMBOL_COLOUR[kind];
  } catch (e) { }  // an older iPhone without this symbol: the number still shows
}
// The Day as "9/10": the number in gold from 8 up (the page marks the same days), a dash when it cannot be worked out.
function dayScore(stack, x, size) {
  if (!x || x.day == null) { text(stack, "–", Font.semiboldRoundedSystemFont(size), DIM); return; }
  text(stack, String(x.day), Font.semiboldRoundedSystemFont(size), x.day >= 8 ? HOT : WHITE);
  text(stack, "/10", Font.systemFont(Math.max(9, size - 5)), DIM);
}
function frame() {
  const w = new ListWidget();
  const g = new LinearGradient();
  g.colors = [new Color("#12355b"), new Color("#0a1c33")];
  g.locations = [0, 1];
  w.backgroundGradient = g;
  w.url = PAGE;
  w.refreshAfterDate = new Date(Date.now() + REFRESH_MIN * 60e3);
  return w;
}

// The wide widget is 338 points across or more on an iPhone whose screen is 390 points across or more, and 321
// to 329 on the narrower iPhones still sold (screens 375 across). Its boxes have fixed widths so the columns line
// up, so there are two sets: a roomy one, and a narrow one that is also used on an iPad or when the screen
// cannot be read. Text that is still too long for its box shrinks (minimumScaleFactor in text()).
// phone(): 2 for an iPhone with a tall screen (896 points or more, where the wide widget is 169 high or more),
// 1 for the other iPhones 390 across or more (338 by 158), 0 for a narrow iPhone, an iPad or a screen not read.
function phone() {
  try {
    const z = Device.screenSize(), across = Math.min(z.width, z.height), tall = Math.max(z.width, z.height);
    if (Device.isPad() || across < 390) return 0;
    return tall >= 896 ? 2 : 1;
  } catch (e) { return 0; }
}
const roomy = () => phone() > 0;
// How wide the wide widget is, at least, by the screen.
function wideWidth() {
  try { const z = Device.screenSize(), across = Math.min(z.width, z.height); if (Device.isPad()) return 321; return across >= 428 ? 364 : across >= 414 ? 360 : across >= 390 ? 338 : 321; } catch (e) { return 321; }
}

// The chart of the week after, as a picture W by H points. On the left, what it shows. Then a slot for each day:
// a bar for the new snow at mid-mountain (blue from 10 cm, pale when it rests on fewer than five models, as the
// page's pale cards do), with its cm in the column ("rain" for 2 mm or more of rain and no snow, a dash under
// 1 cm), and under it the day and its date. The cm is inside the bar, at its top, in dark letters, when the bar
// is 11 points high or more, and otherwise just above it in the bar's colour. If the line of highs or the 0
// degrees line would run through it there, it moves: above the bar, to the foot of a tall bar, or just over the
// line, whichever is clear; if none is, it is written on a small patch the colour of what is behind it. The
// line across the bars joins each day's high. Its scale runs from the coldest high of the week
// to the warmest, both named on the left, and always takes in 0 degrees: a dashed line across the chart marks
// 0, with "0°" at its right-hand end, in the gap after the last day's bar. So in a week that stays below
// freezing the dashed line is at the top and the highs run under it.
let chartProblem = null;  // why the chart could not be drawn, for the test page
const weekFigures = [];   // where each day's cm was written on the chart, for the test page
function drawWeek(week, W, H) {
  const c = new DrawContext();
  c.size = new Size(W, H); c.opaque = false; c.respectScreenScale = true;
  const LEFT = 52, ROW = 10, top = 1, bot = H - ROW, P = bot - top, slot = (W - LEFT) / week.length;
  const temps = week.map(x => x.hi).filter(v => v != null);
  const tHi = temps.length ? Math.max(...temps) : null, tLo = temps.length ? Math.min(...temps) : null;
  // what it shows
  c.setTextAlignedLeft();
  c.setFont(Font.mediumSystemFont(8.5)); c.setTextColor(SOFT);
  c.drawTextInRect("Mid, cm", new Rect(0, H / 2 - 11, LEFT, 11));
  if (temps.length) {
    c.setFont(Font.systemFont(8)); c.setTextColor(TEMP_LINE);
    c.drawTextInRect("high " + (Math.round(tLo) === Math.round(tHi) ? deg(tHi) : deg(tLo).slice(0, -1) + "…" + deg(tHi)), new Rect(0, H / 2, LEFT, 11));
  }
  // the ground line
  c.setFillColor(new Color("#ffffff", 0.25));
  c.fillRect(new Rect(LEFT, bot - 0.5, W - LEFT, 0.5));
  // the bars, and under each its day and date
  const scale = Math.max(20, ...week.map(x => x.med || 0)), BAR = 16, FIG = 10, INSIDE = new Color("#0a1c33");
  const cols = week.map((x, i) => {
    const x0 = LEFT + i * slot, thin = x.n < 5, snow = x.med >= 1, rain = !snow && x.rain >= 2;
    const colour = rain ? ORANGE : !snow ? DIM : new Color(x.med >= 10 ? "#8fd8ff" : "#ffffff", thin ? 0.55 : 1);
    const h = snow ? Math.max(1.5, x.med / scale * (P - 1)) : rain ? 1.5 : 0;
    if (h) { c.setFillColor(colour); c.fillRect(new Rect(x0 + slot / 2 - BAR / 2, bot - h, BAR, h)); }
    c.setTextAlignedCenter(); c.setFont(Font.systemFont(8)); c.setTextColor(SOFT);
    c.drawTextInRect(dayLabel(x.d), new Rect(x0, bot + 0.5, slot, ROW));
    return { x0, h, snow, colour, word: snow ? String(Math.round(x.med)) : rain ? "rain" : "–" };
  });
  // the highs: where 0 degrees is, then the line and a dot for each day
  const lo0 = temps.length ? Math.min(tLo, 0) : 0, hi0 = temps.length ? Math.max(tHi, 0) : 0;
  const span = Math.max(3, hi0 - lo0), mid = (hi0 + lo0) / 2;
  const ty = t => top + 2 + (mid + span / 2 - t) / span * (P - 4);
  const y0 = temps.length ? ty(0) : null, LAB = 11;  // "0°" takes the last 11 points
  if (temps.length) {
    c.setFillColor(new Color("#ffffff", 0.6));
    for (let x = LEFT; x < W - LAB - 2; x += 5) c.fillRect(new Rect(x, y0 - 0.4, 2.5, 0.8));
    c.setTextAlignedRight(); c.setFont(Font.mediumSystemFont(8)); c.setTextColor(WHITE);
    c.drawTextInRect("0°", new Rect(W - LAB, Math.max(0, Math.min(bot - 10, y0 - 5)), LAB, 10));
  }
  const pts = week.map((x, i) => x.hi == null ? null : new Point(LEFT + (i + 0.5) * slot, ty(x.hi))).filter(Boolean);
  if (pts.length > 1) {
    const p = new Path();
    p.move(pts[0]); pts.slice(1).forEach(q => p.addLine(q));
    c.addPath(p); c.setStrokeColor(TEMP_LINE); c.setLineWidth(1.25); c.strokePath();
  }
  c.setFillColor(TEMP_LINE);
  pts.forEach(q => c.fillEllipse(new Rect(q.x - 1.5, q.y - 1.5, 3, 3)));
  // each day's cm, in its column. A figure's box is FIG high and its letters fill the box from 1.5 to 9 down.
  const lineAt = x => {  // how far down the line of highs is at x, or null where there is none
    for (let k = 0; k + 1 < pts.length; k++) {
      const a = pts[k], b = pts[k + 1];
      if (x >= a.x && x <= b.x) return a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x);
    }
    const near = pts.find(q => Math.abs(q.x - x) <= 3);
    return near ? near.y : null;
  };
  c.setTextAlignedCenter(); c.setFont(Font.semiboldRoundedSystemFont(8.5));
  cols.forEach((col, i) => {
    const cx = col.x0 + slot / 2, half = col.word.length * 2.75 + 1;
    const ys = [cx - half, cx, cx + half].map(lineAt).filter(v => v != null);
    const zero = i === cols.length - 1 ? 6 : 1.5;  // the last column's figure also keeps clear of "0°" itself
    const inWay = y => (ys.length && y + 1.5 < Math.max(...ys) + 2.5 && y + 9 > Math.min(...ys) - 2.5 ? 2 : 0) +
      (y0 != null && y + 1.5 < y0 + zero && y + 9 > y0 - zero ? 1 : 0);
    const spots = [];  // [how far down the box starts, is it inside the bar], the first choice first
    if (col.snow && col.h >= 11) spots.push([bot - col.h + 0.5, true]);
    if (bot - col.h - FIG >= 0) spots.push([bot - col.h - FIG, false]);
    if (col.snow && col.h >= 22) spots.push([bot - FIG - 0.5, true]);
    if (ys.length) {  // just over the line, if that is still close above the bar
      const y = Math.min(...ys) - 2.5 - 9.5;
      if (y >= 0 && y + FIG <= bot - col.h && y + FIG >= bot - col.h - 14) spots.push([y, false]);
    }
    if (!spots.length) spots.push([Math.max(0, bot - col.h - FIG), false]);
    const best = spots.reduce((a, b) => inWay(b[0]) < inWay(a[0]) ? b : a);
    if (inWay(best[0])) {  // nowhere clear: the figure is written on a patch, so no line runs through its letters
      const wide = Math.min(col.word.length * 5.5 + 3, best[1] ? BAR : slot), patch = new Rect(cx - wide / 2, best[0] + 1.5, wide, 8);
      c.setFillColor(new Color("#0c2240", best[1] ? 1 : 0.9)); c.fillRect(patch);
      if (best[1]) { c.setFillColor(col.colour); c.fillRect(patch); }
    }
    c.setTextColor(best[1] ? INSIDE : col.colour);
    c.drawTextInRect(col.word, new Rect(col.x0, best[0], slot, FIG));
    weekFigures.push({ word: col.word, inside: best[1], y: Math.round(best[0] * 10) / 10, bar: Math.round(col.h * 10) / 10, inWay: inWay(best[0]) });
  });
  return c.getImage();
}

// Wide widget: two heights down, three days across, each day's new snow and then the high and low at that
// height. The weather symbol and The Day are mid-mountain's. Under The Day, the chart of the week after.
// The top line: "HAPPO ONE", and at its right the village station's newest temperature and its snow in 24 hours (village()).
//
// Across: each row is the name, then for each day the snow (ending at a fixed place) and the temperatures
// (starting 3 points after it). The name and the first snow share one box, each day's temperatures share a box
// with the next day's snow, and the one spacer in each box is the gap between the columns. Sizes, roomy set:
// name 24, snow 43 ("77 cm" at 15 points), temperatures 40 ("−10/−14°" at 10 points), so the row is
// (24+10+43) + 3 + (40+10+43) + 3 + (40+10+43) + 3 + 40 = 312 points, inside a 338-point widget less 10 each
// side. Narrow set: 40 and 38 at 14 and 9.5 points, 297 inside 321 less 8 each side. Width to spare widens the gaps.
//
// Down: without the chart the rows are as they were. With it they are set closer, and the chart is 46 points
// high on the tallest iPhones, 44 on the others 390 across or more and 39 on a narrow iPhone.
// (With three heights the chart was 28, 26 and 22 high: the row the top had, 18 or 19 points, went to the chart.)
// There is no "3 days, cm" line at the foot any more (CEO, 1 Jan 2027, quoted at the top). Only the tallest
// iPhones had room for it, and there its 14 points went to the top line, which is 8 points higher: the title
// at 14 points and the village's two figures at 18. The other iPhones never had the line, so they have little
// to give: there the top line is 4 or 5 points higher (title 13, figures 15; on a narrow iPhone 12 and 14) and
// the chart gives up 2 points while the village reading is shown.
// If the chart cannot be drawn, or the kept answer has no week after, the widget is as it was without it.
function drawMedium(D, f) {
  const w = frame(), size = phone(), big = size > 0;
  const PAD = big ? 10 : 8, NUM = big ? 15 : 14, TF = big ? 10 : 9.5;
  const NAME = 24, SNOW = big ? 43 : 40, TEMP = big ? 40 : 38, GAP = 3;
  const inner = wideWidth() - 2 * PAD, fixed = (NAME + FLEX + SNOW) + 3 * GAP + 2 * (TEMP + FLEX + SNOW) + TEMP;
  const more = Math.max(0, Math.floor((inner - fixed) / 3));  // width to spare, shared between the three gaps
  const W0 = NAME + FLEX + SNOW + more, W1 = TEMP + FLEX + SNOW + more;
  const MID = [W0 - 2, W0 - 2 + GAP + W1, W0 - 2 + 2 * (GAP + W1)];  // the middle of each day's column: just left of where its snow ends
  let chart = null;
  const now = village(f);
  try { if (D.week && D.week.length >= 3) chart = drawWeek(D.week, inner, size === 2 ? 46 : (size === 1 ? 44 : 39) - (now ? 2 : 0)); } catch (e) { chart = null; chartProblem = String(e); }
  const close = !big || !!chart;  // rows set closer: always on a narrow iPhone, and wherever the chart is shown
  w.setPadding(chart ? 8 : close ? 9 : 11, PAD, chart ? 7 : close ? 8 : 9, PAD);
  const head = w.addStack(); head.layoutHorizontally(); head.centerAlignContent();
  if (now) {  // "HAPPO ONE" and at the right "Village −2.7° at 13:40 · 14 cm snow in 24 h": the two figures large and white (snow blue from 10 cm), the words small and dim
    const TITLE = size === 2 ? 14 : size === 1 ? 13 : 12, WORD = size === 2 ? 11 : size === 1 ? 10 : 9.5, FIG = size === 2 ? 18 : size === 1 ? 15 : 14;
    text(head, "HAPPO ONE", Font.semiboldSystemFont(TITLE), SOFT);
    head.addSpacer();
    const word = s => text(head, s, Font.systemFont(WORD), DIM);
    const fig = (s, colour) => text(head, s, Font.semiboldRoundedSystemFont(FIG), colour);
    word("Village"); head.addSpacer(4);
    fig(deg1(now.temp), WHITE); head.addSpacer(3);
    word("at " + now.key.slice(11, 16));
    if (now.snow != null) {
      head.addSpacer(4); word("·"); head.addSpacer(4);
      if (now.snow >= 1) { fig(Math.round(now.snow) + " cm", now.snow >= 10 ? BRIGHT : WHITE); head.addSpacer(3); word("snow in 24 h"); }
      else word("no snow in 24 h");
    }
  } else {
    text(head, "HAPPO ONE · SNOW · HIGH/LOW °C", Font.semiboldSystemFont(11), SOFT);
    head.addSpacer();
    text(head, stamp(f), Font.systemFont(10), DIM);
  }
  w.addSpacer(chart ? 2 : close ? 3 : 4);

  // a row of three boxes, each BOX wide with its middle at a column's middle
  const across = (row, BOX, first, fill) => {
    first(MID[0] - BOX / 2);
    [0, 1, 2].forEach(i => { if (i) row.addSpacer(GAP + W1 - BOX); middle(row, BOX, c => fill(c, i)); });
  };
  const mid = D.heights[1400].daily;
  const dayRow = w.addStack(); dayRow.layoutHorizontally(); dayRow.centerAlignContent();
  across(dayRow, 76, lead => dayRow.addSpacer(lead), (c, i) => {
    text(c, dayLabel(D.days[i]), Font.semiboldSystemFont(12), WHITE);
    c.addSpacer(4);
    symbol(c, mid[i].wx, 13);
  });
  w.addSpacer(chart ? 2 : 3);

  for (const [e, name] of HEIGHTS) {
    const X = D.heights[e].daily;
    const snow = i => c => { const [s, colour] = amount(X[i]); text(c, s, Font.semiboldRoundedSystemFont(NUM), colour); };
    const temp = i => c => text(c, hiLo(X[i]), Font.systemFont(TF), SOFT);
    const row = w.addStack(); row.layoutHorizontally(); row.centerAlignContent();
    pair(row, W0, c => text(c, name, Font.mediumSystemFont(12), SOFT), snow(0));
    row.addSpacer(GAP);
    pair(row, W1, temp(0), snow(1));
    row.addSpacer(GAP);
    pair(row, W1, temp(1), snow(2));
    row.addSpacer(GAP);
    temp(2)(row);
    w.addSpacer(close ? 1 : 2);
  }
  w.addSpacer(close && chart ? 1 : 2);
  const dr = w.addStack(); dr.layoutHorizontally(); dr.centerAlignContent();
  across(dr, 52, lead => pair(dr, lead, c => text(c, "The Day", Font.mediumSystemFont(12), SOFT), c => { }), (c, i) => dayScore(c, mid[i], NUM));
  if (chart) {
    w.addSpacer(3);
    const im = w.addImage(chart);  // no size given: it takes the width and what height is left, keeping its shape
    im.centerAlignImage();
  } else w.addSpacer();
  return w;
}

// Small widget: one height. For each day a line with the new snow, and under it the high and low and The Day.
function drawSmall(D, f, e) {
  const w = frame(), big = roomy();  // the small widget is 158 points square or more on a roomy iPhone, 148 on a narrow one
  w.setPadding(big ? 10 : 9, 12, 8, 12);
  const H = HEIGHTS.find(h => h[0] === e), X = D.heights[e];
  text(w, "HAPPO ONE · " + H[1].toUpperCase(), Font.semiboldSystemFont(11), SOFT);
  w.addSpacer(big ? 3 : 1);
  X.daily.forEach(x => {
    const row = w.addStack(); row.layoutHorizontally(); row.centerAlignContent();
    text(row, dayLabel(x.d), Font.semiboldSystemFont(big ? 13 : 12), WHITE);
    row.addSpacer(4);
    symbol(row, x.wx, 13);
    row.addSpacer();
    const [s, colour] = amount(x);
    text(row, s, Font.semiboldRoundedSystemFont(big ? 15 : 14), colour);
    const sub = w.addStack(); sub.layoutHorizontally(); sub.centerAlignContent();
    text(sub, x.hi == null ? "–" : deg(x.hi) + " / " + deg(x.lo), Font.systemFont(10), SOFT);
    sub.addSpacer();
    text(sub, "The Day", Font.systemFont(10), DIM);
    sub.addSpacer(3);
    dayScore(sub, x, 11);
    w.addSpacer(big ? 2 : 1);
  });
  w.addSpacer();
  const foot = w.addStack(); foot.layoutHorizontally(); foot.centerAlignContent();
  text(foot, "3 days: " + (X.total == null ? "?" : Math.round(X.total) + " cm"), Font.mediumSystemFont(10), SOFT);
  foot.addSpacer();
  text(foot, f.stale ? "saved " + clock(f.at) : clock(f.at), Font.systemFont(9), DIM);
  return w;
}

// Lock Screen (rectangular): mid-mountain or the chosen height, a line for each day: new snow, high and low, The Day
// (out of 10, written short: "Day 8").
function drawLock(D, e) {
  const w = new ListWidget();
  w.url = PAGE;
  w.refreshAfterDate = new Date(Date.now() + REFRESH_MIN * 60e3);
  D.heights[e].daily.forEach(x => {
    const t = w.addText(dayLabel(x.d).slice(0, 3) + " " + amount(x)[0] + (x.hi == null ? "" : " · " + hiLo(x)) + (x.day == null ? "" : " · Day " + x.day));
    t.font = Font.systemFont(12); t.minimumScaleFactor = 0.7; t.lineLimit = 1;
  });
  return w;
}

function drawError() {
  const w = frame();
  text(w, "HAPPO ONE · NEW SNOW", Font.semiboldSystemFont(11), SOFT);
  w.addSpacer(6);
  const t = w.addText("The forecast could not be read. The widget tries again by itself; a tap opens the full page.");
  t.font = Font.systemFont(12); t.textColor = WHITE;
  return w;
}

// ---- run -------------------------------------------------------------------------------------------------------
const family = config.widgetFamily;  // null when the script is run inside the Scriptable app
const wanted = String(args.widgetParameter || "").toLowerCase();
const height = (HEIGHTS.find(h => wanted.includes(h[2])) || HEIGHTS[0])[0];  // "top", from before 1 Jan 2027, now shows mid-mountain
const forecast = await loadForecast();
let widget;
if (!forecast) widget = drawError();
else {
  const D = compute(forecast.api, [0, 1, 2].map(japanDay), forecast.stn, [3, 4, 5, 6, 7, 8, 9].map(japanDay));
  widget = family === "small" ? drawSmall(D, forecast, height)
    : family && family.startsWith("accessory") ? drawLock(D, height)
    : drawMedium(D, forecast);
}
if (config.runsInWidget) Script.setWidget(widget);
else await widget.presentMedium();  // run in the app: show a preview of the wide widget
Script.complete();
