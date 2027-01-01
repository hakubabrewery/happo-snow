// Happo One snow, the next three days: a Home Screen widget for the free Scriptable app (iPhone and iPad).
// How to install it: https://hakubabrewery.github.io/happo-snow/widget.html
//
// What it shows: new snow in cm for today and the two days after (Japan dates) at the top (1,830 m),
// mid-mountain (1,400 m) and the base (800 m) of Happo One, Hakuba. Each figure is the middle of nine weather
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
// Wide (medium) widget: all three heights, with The Day for mid-mountain. Small widget: one height,
// mid-mountain unless the widget's "Parameter" says top or base, with that height's high, low and The Day.
// The wide widget sizes its boxes to the phone: see roomy() below.
// Lock Screen (rectangular): one height, a line of text for each day.
//
// It reads two addresses about once an hour, api.open-meteo.com (the forecast) and www.jma.go.jp (the village
// station's readings), and keeps the last answer on the phone so it still shows something with no signal. It
// sends nothing else anywhere and reads nothing from the phone.
// Weather data by Open-Meteo.com (CC BY 4.0), free for non-commercial use; station readings from the Japan
// Meteorological Agency. A forecast, not a promise.
//
// The factory original is tools/snow-forecast/widget.js; the public copy is widget.js in the happo-snow
// repository. The rain/snow line (ratio, rainPart), the "middle of the models" rule, the avalanche estimate and
// The Day are copied from the snow page (workbench/research/hakuba-market/happo-one-snow-forecast.html), where
// the reasons for every figure in them are written down: if they change there, change them here.

const PAGE = "https://hakubabrewery.github.io/happo-snow/";
const LAT = 36.697, LON = 137.815;
const HEIGHTS = [[1830, "Top", "top"], [1400, "Mid", "mid"], [800, "Base", "base"]];
const MODELS = ["jma_seamless", "ecmwf_ifs025", "gfs_seamless", "icon_seamless", "gem_seamless",
  "meteofrance_seamless", "ukmo_seamless", "cma_grapes_global", "ecmwf_aifs025_single"];
const REFRESH_MIN = 60;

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
    for (const f of files) if (f && typeof f === "object") for (const k in f) {
      const t = val(f[k] && f[k].temp); if (t == null || k.slice(10, 12) !== "00") continue;  // the readings on the hour
      obs[k.slice(0, 4) + "-" + k.slice(4, 6) + "-" + k.slice(6, 8) + "T" + k.slice(8, 10) + ":" + k.slice(10, 12)] = t;
    }
    const hrs = Object.keys(obs).sort(); if (hrs.length < 2) throw new Error("too few readings");
    return { t0: hrs[hrs.length - 1], recent: hrs.slice(-3), obs };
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
// For each height the days run from a week back to the last day shown, as on the page, because the avalanche
// estimate and The Day look back at the snow and weather already past.
function compute(api, days, stn) {
  const out = { days, heights: {} };
  const last = days[days.length - 1];
  // the page leaves the Japanese model out of the middle from three days ahead; the widget's days stop short of that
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
  });
  return out;
}

// ---- reading the forecast --------------------------------------------------------------------------------------
async function loadForecast() {
  const fm = FileManager.local();
  const file = fm.joinPath(fm.cacheDirectory(), "happo-snow-widget-2.json");  // -2: the answer kept by the first version lacks the week back
  const url = "https://api.open-meteo.com/v1/forecast?latitude=" + HEIGHTS.map(() => LAT).join(",") +
    "&longitude=" + HEIGHTS.map(() => LON).join(",") + "&elevation=" + HEIGHTS.map(h => h[0]).join(",") +
    "&hourly=precipitation,temperature_2m,cloud_cover,wind_speed_10m&timezone=Asia%2FTokyo&models=" + MODELS.join(",") +
    // a week back, for the avalanche estimate and The Day; a fourth day ahead, so the third day's night (to 4:00) is whole
    "&past_days=7&forecast_days=4";
  try {
    const req = new Request(url);
    req.timeoutInterval = 20;
    const [api, stn] = await Promise.all([req.loadJSON(), loadStation()]);  // the station never stops the forecast: unread, it is null
    if (!Array.isArray(api) || api.length !== HEIGHTS.length || !api[0].hourly) throw new Error((api && api.reason) || "unexpected answer");
    fm.writeString(file, JSON.stringify({ at: Date.now(), api, stn }));
    return { at: Date.now(), api, stn, stale: false };
  } catch (e) {
    // no signal or the service is down: show the last answer kept on the phone, and say how old it is
    if (fm.fileExists(file)) {
      try { const c = JSON.parse(fm.readString(file)); if (c && c.api) return { at: c.at, api: c.api, stn: c.stn || null, stale: true }; } catch (e2) { }
    }
    return null;
  }
}

// ---- drawing ---------------------------------------------------------------------------------------------------
const WHITE = Color.white();
const DIM = new Color("#ffffff", 0.45);
const SOFT = new Color("#ffffff", 0.72);
const BRIGHT = new Color("#8fd8ff");
const ORANGE = new Color("#ffb347");
const HOT = new Color("#ffd24a");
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

function text(stack, s, font, colour) {
  const t = stack.addText(s);
  t.font = font; t.textColor = colour; t.lineLimit = 1; t.minimumScaleFactor = 0.6;
  return t;
}
// A box of fixed width with its content in the middle, so the columns line up.
function cell(row, width) {
  const c = row.addStack();
  c.layoutHorizontally(); c.centerAlignContent();
  c.size = new Size(width, 0);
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
function roomy() {
  try { const z = Device.screenSize(); return !Device.isPad() && Math.min(z.width, z.height) >= 390; } catch (e) { return false; }
}

// Wide widget: three heights down, three days across, each day's box the new snow and then the high and low at
// that height. The weather symbol and The Day are mid-mountain's.
function drawMedium(D, f) {
  const w = frame(), big = roomy();
  w.setPadding(big ? 11 : 9, 10, big ? 9 : 8, 10);
  // the fixed boxes add up to 316 points (roomy) or 301 (narrow), inside a widget of 338 or 321 less its padding
  const LABEL = 34, SNOW = big ? 47 : 43, GAP = 3, TEMP = big ? 44 : 43, COL = SNOW + GAP + TEMP, NUM = big ? 15 : 14;
  const head = w.addStack(); head.layoutHorizontally(); head.centerAlignContent();
  text(head, "HAPPO ONE · SNOW · HIGH/LOW °C", Font.semiboldSystemFont(11), SOFT);
  head.addSpacer();
  text(head, stamp(f), Font.systemFont(10), DIM);
  w.addSpacer(big ? 4 : 3);

  const mid = D.heights[1400].daily;
  const dayRow = w.addStack(); dayRow.layoutHorizontally(); dayRow.centerAlignContent();
  cell(dayRow, LABEL);
  D.days.forEach((d, i) => {
    dayRow.addSpacer();
    const c = cell(dayRow, COL);
    c.addSpacer();
    text(c, dayLabel(d), Font.semiboldSystemFont(12), WHITE);
    c.addSpacer(4);
    symbol(c, mid[i].wx, 13);
    c.addSpacer();
  });
  w.addSpacer(3);

  for (const [e, name] of HEIGHTS) {
    const row = w.addStack(); row.layoutHorizontally(); row.centerAlignContent();
    const l = cell(row, LABEL);
    text(l, name, Font.mediumSystemFont(12), SOFT);
    l.addSpacer();
    D.heights[e].daily.forEach(x => {
      row.addSpacer();
      const [s, colour] = amount(x);
      const sn = cell(row, SNOW);  // the snow, against the right edge of its box
      sn.addSpacer();
      text(sn, s, Font.semiboldRoundedSystemFont(NUM), colour);
      row.addSpacer(GAP);
      const tp = cell(row, TEMP);  // the high and low, against the left edge of its box
      text(tp, hiLo(x), Font.systemFont(10), SOFT);
      tp.addSpacer();
    });
    w.addSpacer(big ? 2 : 1);
  }
  w.addSpacer(2);
  // The Day: its name is wider than Top, Mid and Base, so its box takes MORE points from the first day's box,
  // and the same again is left empty on that box's right so the figure stays in the middle of its column
  const MORE = 12;
  const dr = w.addStack(); dr.layoutHorizontally(); dr.centerAlignContent();
  const dl = cell(dr, LABEL + MORE);
  text(dl, "The Day", Font.mediumSystemFont(12), SOFT);
  dl.addSpacer();
  mid.forEach((x, i) => {
    dr.addSpacer();
    const c = cell(dr, i ? COL : COL - MORE);
    c.addSpacer();
    dayScore(c, x, NUM);
    c.addSpacer();
    if (!i) c.addSpacer(MORE);
  });
  w.addSpacer();
  const tot = HEIGHTS.map(([e, name]) => { const t = D.heights[e].total; return name.toLowerCase() + " " + (t == null ? "?" : Math.round(t)); }).join(" · ");
  text(w, "3 days, cm: " + tot, Font.systemFont(10), SOFT);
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
const height = (HEIGHTS.find(h => wanted.includes(h[2])) || HEIGHTS[1])[0];
const forecast = await loadForecast();
let widget;
if (!forecast) widget = drawError();
else {
  const D = compute(forecast.api, [0, 1, 2].map(japanDay), forecast.stn);
  widget = family === "small" ? drawSmall(D, forecast, height)
    : family && family.startsWith("accessory") ? drawLock(D, height)
    : drawMedium(D, forecast);
}
if (config.runsInWidget) Script.setWidget(widget);
else await widget.presentMedium();  // run in the app: show a preview of the wide widget
Script.complete();
