/* ============================================================
   EarlySense — «Хэрвээ» тооцоо (what-if)
   Сурагчийн 28 хоногийн үзүүлэлтийн хуулбарыг багшийн сонгосон
   өөрчлөлтөөр шинэчилж, загварт илгээх feature-ийг гаргана.

   Яагаад ойролцоо вэ: DB-д өдөр тутмын бүрэн өгөгдөл биш, нэгтгэсэн
   үзүүлэлт л байна. Тиймээс холбоотой үзүүлэлтүүдийг (долоо хоногийн
   үйлдэл, чиг хандлага, завсар) feature_engineering.py-ийн томьёогоор
   уялдуулж, мэдэгдэхгүй хэсгийг жигд тархалтаар таамаглана.
   ============================================================ */

const WhatIf = (() => {
  const WINDOW = 28;
  const HALF = 14;
  const FALLBACK_DAILY_CLICKS = 18; // сургалтын медиан (feature_defaults.json)

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

  /** n идэвхтэй өдрийг len хоногт жигд тараахад үүсэх хамгийн урт завсар. */
  function spreadGap(n, len) {
    return n > 0 ? Math.ceil((len - n) / (n + 1)) : len;
  }

  /** Тухайн сурагчид ямар хөшүүрэг утга учиртай вэ. */
  function levers(base) {
    const n = (k) => Number(base[k] || 0);
    return {
      days: n("active_days_last14"),
      missed: n("missed_28"),
      due: n("n_due_28"),
      submitted: n("n_submitted_28"),
      score: Math.round(n("avg_score_28")),
      hasScore: n("has_score") > 0,
    };
  }

  /**
   * base: сурагчийн feature snapshot.
   * change: { days, submitAll, score } — өөрчлөөгүй бол base-ийн утгатай тэнцүү.
   */
  function scenario(base, change) {
    const n = (k) => Number(base[k] || 0);
    const f = { ...base };
    const lv = levers(base);

    // ---------- Идэвх: сүүлийн 14 хоногийн идэвхтэй өдөр ----------
    const k = clamp(Math.round(change.days ?? lv.days), 0, HALF);
    const c = lv.days;
    if (k !== c) {
      const first = Math.max(0, n("active_days") - c);   // эхний 14 хоногийн идэвхтэй өдөр
      const perDay = n("mean_daily_clicks") || FALLBACK_DAILY_CLICKS;
      const w34 = n("week_3_clicks") + n("week_4_clicks");
      const newW34 = k === 0 ? 0 : Math.max(perDay * k * 0.5, w34 + (k - c) * perDay);

      f.active_days = clamp(first + k, 0, WINDOW);
      f.inactive_days = WINDOW - f.active_days;
      f.active_days_last14 = k;
      f.inactive_last14 = HALF - k;
      // «Тогтмол нэвтэрвэл» гэсэн утгаар 3, 4 дэх долоо хоногт жигд хуваана.
      f.week_3_clicks = Math.round(newW34 / 2);
      f.week_4_clicks = Math.round(newW34) - f.week_3_clicks;

      const w1 = n("week_1_clicks");
      const w2 = n("week_2_clicks");
      const w3 = f.week_3_clicks;
      const w4 = f.week_4_clicks;
      f.total_clicks = w1 + w2 + w3 + w4;
      f.mean_daily_clicks = f.active_days ? f.total_clicks / f.active_days : 0;
      f.max_daily_clicks = f.total_clicks
        ? Math.max(Math.min(n("max_daily_clicks"), f.total_clicks), Math.round(f.mean_daily_clicks))
        : 0;
      f.click_trend_w3_w4 = w4 - w3;
      f.week34_vs_week12 = w3 + w4 - w1 - w2;
      f.activity_decline_ratio = (w3 + w4 + 1) / (w1 + w2 + 1);
      f.click_trend_slope = (-1.5 * w1 - 0.5 * w2 + 0.5 * w3 + 1.5 * w4) / 5;

      // Сүүлийн идэвхийн өдөр ба хамгийн урт завсар.
      if (k > c) {
        f.last_activity_day = WINDOW - 1;
        f.max_gap_days = Math.min(n("max_gap_days"), Math.max(spreadGap(first, HALF), spreadGap(k, HALF)));
      } else if (k > 0) {
        f.last_activity_day = n("last_activity_day");
        f.max_gap_days = Math.max(n("max_gap_days"), spreadGap(k, HALF));
      } else {
        f.last_activity_day = first > 0 ? HALF - 1 : -1;
        f.max_gap_days = first > 0 ? Math.max(n("max_gap_days"), WINDOW - 1 - f.last_activity_day) : WINDOW;
      }
      f.days_since_last_activity = f.last_activity_day < 0 ? WINDOW : WINDOW - 1 - f.last_activity_day;
    }

    // ---------- Үнэлгээ: тасалсан ажлаа илгээх, дундаж оноо ----------
    if (lv.due > 0) {
      let submitted = lv.submitted;
      const submitAll = Boolean(change.submitAll) && lv.missed > 0;
      if (submitAll) {
        f.n_submitted_28 = lv.due;
        f.missed_28 = 0;
        f.submit_rate_28 = 1;
        // Шинээр илгээсэн ажлыг хугацаандаа гэж үзнэ.
        f.late_days_mean = submitted ? (n("late_days_mean") * submitted) / lv.due : 0;
        submitted = lv.due;
      }
      const score = clamp(Math.round(change.score ?? lv.score), 0, 100);
      if (submitted > 0 && (submitAll || score !== lv.score)) {
        f.avg_score_28 = score;
        f.weighted_score_28 = score;
        f.min_score_28 = lv.hasScore
          ? clamp(n("min_score_28") + (score - n("avg_score_28")), 0, score)
          : score;
        f.has_score = 1;
      }
    }
    // Хуучин snapshot-д байхгүй шинжийг нэмэхгүй (загвар өөрөө медианаар бөглөнө).
    Object.keys(f).forEach((key) => { if (!(key in base)) delete f[key]; });
    return f;
  }

  return { levers, scenario };
})();

if (typeof module !== "undefined") module.exports = WhatIf;
