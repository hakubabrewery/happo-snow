// Happo One snow, the next three days: a Home Screen widget for the free Scriptable app (iPhone and iPad).
// How to install it: https://hakubabrewery.github.io/happo-snow/widget.html
//
// What it shows: new snow in cm for today and the two days after (Japan dates) at the top (1,830 m),
// mid-mountain (1,400 m) and the base (800 m) of Happo One, Hakuba. Each figure is the middle of nine weather
// models, worked out the same way as the full page, https://hakubabrewery.github.io/happo-snow/ : each hour's
// precipitation becomes snow or rain by that hour's temperature, the hours are added up by day for each model,
// and the middle model is shown. A tap on the widget opens the full page.
//
// Wide (medium) widget: all three heights. Small widget: one height, mid-mountain unless the widget's
// "Parameter" says top or base. Lock Screen (rectangular): mid-mountain as one line of text.
//
// It reads one address, api.open-meteo.com, about once an hour, and keeps the last answer on the phone so it
// still shows something with no signal. It sends nothing else anywhere and reads nothing from the phone.
// Weather data by Open-Meteo.com (CC BY 4.0), free for non-commercial use. A forecast, not a promise.
//
// The factory original is tools/snow-forecast/widget.js; the public copy is widget.js in the happo-snow
// repository. The rain/snow line (ratio, rainPart) and the "middle of the models" rule are copied from the snow
// page (workbench/research/hakuba-market/happo-one-snow-forecast.html): if they change there, change them here.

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

// One model at one height: snow and rain by day (a day counts only with 20 or more of its hours),
// and the cloud between 9:00 and 16:00.
function sumDaily(times, P, T, C) {
  const o = {};
  for (let i = 0; i < times.length; i++) {
    const p = P[i], t = T[i]; if (p == null || t == null) continue;
    const d = times[i].slice(0, 10), hr = +times[i].slice(11, 13);
    const x = o[d] || (o[d] = { snow: 0, rain: 0, n: 0, cs: 0, cn: 0 });
    x.snow += p * ratio(t); x.rain += p * rainPart(t); x.n++;
    const c = C && C[i]; if (c != null && hr >= 9 && hr <= 16) { x.cs += c; x.cn++; }
  }
  const out = {};
  for (const d in o) if (o[d].n >= 20) out[d] = { snow: o[d].snow, rain: o[d].rain, cloud: o[d].cn ? o[d].cs / o[d].cn : null };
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

// api: Open-Meteo's answer, one entry per height in the order of HEIGHTS. days: the three dates to show.
function compute(api, days) {
  const out = { days, heights: {} };
  HEIGHTS.forEach(([e], i) => {
    const h = api[i] && api[i].hourly, per = {};
    if (h) for (const m of MODELS) {
      const P = h["precipitation_" + m], T = h["temperature_2m_" + m];
      if (P && T) per[m] = sumDaily(h.time, P, T, h["cloud_cover_" + m]);
    }
    const daily = days.map(d => {
      const v = MODELS.filter(m => per[m] && per[m][d]).map(m => per[m][d]);
      const cl = v.map(o => o.cloud).filter(c => c != null);
      const x = { d, n: v.length, med: v.length >= 3 ? median(v.map(o => o.snow)) : null, rain: v.length >= 3 ? median(v.map(o => o.rain)) : null, cloud: cl.length >= 2 ? median(cl) : null };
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
  const file = fm.joinPath(fm.cacheDirectory(), "happo-snow-widget.json");
  const url = "https://api.open-meteo.com/v1/forecast?latitude=" + HEIGHTS.map(() => LAT).join(",") +
    "&longitude=" + HEIGHTS.map(() => LON).join(",") + "&elevation=" + HEIGHTS.map(h => h[0]).join(",") +
    "&hourly=precipitation,temperature_2m,cloud_cover&timezone=Asia%2FTokyo&models=" + MODELS.join(",") + "&forecast_days=3";
  try {
    const req = new Request(url);
    req.timeoutInterval = 20;
    const api = await req.loadJSON();
    if (!Array.isArray(api) || api.length !== HEIGHTS.length || !api[0].hourly) throw new Error((api && api.reason) || "unexpected answer");
    fm.writeString(file, JSON.stringify({ at: Date.now(), api }));
    return { at: Date.now(), api, stale: false };
  } catch (e) {
    // no signal or the service is down: show the last answer kept on the phone, and say how old it is
    if (fm.fileExists(file)) {
      try { const c = JSON.parse(fm.readString(file)); if (c && c.api) return { at: c.at, api: c.api, stale: true }; } catch (e2) { }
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
const SYMBOL = { heavy: "snowflake", snow: "cloud.snow.fill", sleet: "cloud.sleet.fill", rain: "cloud.rain.fill", sun: "sun.max.fill", part: "cloud.sun.fill", cloud: "cloud.fill" };
const SYMBOL_COLOUR = { heavy: BRIGHT, snow: WHITE, sleet: WHITE, rain: ORANGE, sun: new Color("#ffd24a"), part: WHITE, cloud: SOFT };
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

// Wide widget: three heights down, three days across. The weather symbol is mid-mountain's.
function drawMedium(D, f) {
  const w = frame();
  w.setPadding(12, 14, 10, 14);
  const LABEL = 36, COL = 72;
  const head = w.addStack(); head.layoutHorizontally(); head.centerAlignContent();
  text(head, "HAPPO ONE · NEW SNOW", Font.semiboldSystemFont(11), SOFT);
  head.addSpacer();
  text(head, stamp(f), Font.systemFont(10), DIM);
  w.addSpacer(6);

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
  w.addSpacer(5);

  for (const [e, name] of HEIGHTS) {
    const row = w.addStack(); row.layoutHorizontally(); row.centerAlignContent();
    const l = cell(row, LABEL);
    text(l, name, Font.mediumSystemFont(12), SOFT);
    l.addSpacer();
    D.heights[e].daily.forEach(x => {
      row.addSpacer();
      const c = cell(row, COL);
      const [s, colour] = amount(x);
      c.addSpacer();
      text(c, s, Font.semiboldRoundedSystemFont(16), colour);
      c.addSpacer();
    });
    w.addSpacer(3);
  }
  w.addSpacer();
  const tot = HEIGHTS.map(([e, name]) => { const t = D.heights[e].total; return name.toLowerCase() + " " + (t == null ? "?" : Math.round(t)); }).join(" · ");
  text(w, "3 days, cm: " + tot, Font.systemFont(10), SOFT);
  return w;
}

// Small widget: one height, a line for each day.
function drawSmall(D, f, e) {
  const w = frame();
  w.setPadding(12, 12, 10, 12);
  const H = HEIGHTS.find(h => h[0] === e), X = D.heights[e];
  text(w, "HAPPO ONE", Font.semiboldSystemFont(11), SOFT);
  text(w, H[1] + ", " + e.toLocaleString("en-GB") + " m · new snow", Font.systemFont(10), DIM);
  w.addSpacer(6);
  X.daily.forEach(x => {
    const row = w.addStack(); row.layoutHorizontally(); row.centerAlignContent();
    const l = cell(row, 46);
    text(l, dayLabel(x.d), Font.semiboldSystemFont(13), WHITE);
    l.addSpacer();
    row.addSpacer(2);
    const ic = cell(row, 18);
    symbol(ic, x.wx, 13);
    row.addSpacer();
    const [s, colour] = amount(x);
    text(row, s, Font.semiboldRoundedSystemFont(16), colour);
    w.addSpacer(4);
  });
  w.addSpacer();
  text(w, "3 days: " + (X.total == null ? "?" : Math.round(X.total) + " cm"), Font.mediumSystemFont(11), SOFT);
  text(w, stamp(f), Font.systemFont(9), DIM);
  return w;
}

// Lock Screen (rectangular): mid-mountain or the chosen height as text.
function drawLock(D, e) {
  const w = new ListWidget();
  w.url = PAGE;
  w.refreshAfterDate = new Date(Date.now() + REFRESH_MIN * 60e3);
  const H = HEIGHTS.find(h => h[0] === e);
  const a = w.addText("Happo " + H[1].toLowerCase() + " · snow cm");
  a.font = Font.semiboldSystemFont(12);
  const b = w.addText(D.heights[e].daily.map(x => dayLabel(x.d).slice(0, 3) + " " + amount(x)[0].replace(" cm", "")).join(" · "));
  b.font = Font.systemFont(13); b.minimumScaleFactor = 0.7; b.lineLimit = 1;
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
  const D = compute(forecast.api, [0, 1, 2].map(japanDay));
  widget = family === "small" ? drawSmall(D, forecast, height)
    : family && family.startsWith("accessory") ? drawLock(D, height)
    : drawMedium(D, forecast);
}
if (config.runsInWidget) Script.setWidget(widget);
else await widget.presentMedium();  // run in the app: show a preview of the wide widget
Script.complete();
