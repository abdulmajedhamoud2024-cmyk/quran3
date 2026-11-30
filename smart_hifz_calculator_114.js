/**
 * Full 114-Surah Smart Quran Memorization (Hifz) Page/Wajh Calculator (JavaScript)
 * Loads madani_mushaf_114_surahs.json and calculates across all 114 surahs.
 */

const fs = require("fs");
const path = require("path");

function normalizeArabicName(str) {
  return String(str)
    .replace("سورة", "")
    .trim()
    .replace(/[أإآ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/ة/g, "ه");
}

function loadSurahs(jsonPath = path.join(__dirname, "madani_mushaf_114_surahs.json")) {
  const raw = JSON.parse(fs.readFileSync(jsonPath, "utf-8"));
  const surahs = {};
  for (const [key, item] of Object.entries(raw)) {
    const num = Number(key);
    const verseToPage = {};
    for (const [v, p] of Object.entries(item.verse_to_page)) {
      verseToPage[Number(v)] = Number(p);
    }
    surahs[num] = {
      number: num,
      nameAr: item.name_ar,
      nameEn: item.name_en,
      totalVerses: Number(item.total_verses),
      startPage: Number(item.start_page),
      endPage: Number(item.end_page),
      verseToPage,
    };
  }
  return surahs;
}

const SURAHS = loadSurahs();

function resolveSurahNumber(identifier, surahs = SURAHS) {
  if (typeof identifier === "number") return identifier;
  const trimmed = String(identifier).trim();
  if (/^\d+$/.test(trimmed)) return Number(trimmed);

  const normTarget = normalizeArabicName(trimmed);
  for (const [numStr, meta] of Object.entries(surahs)) {
    if (
      normalizeArabicName(meta.nameAr) === normTarget ||
      meta.nameEn.toLowerCase() === trimmed.toLowerCase()
    ) {
      return Number(numStr);
    }
  }
  throw new Error(`لم يتم التعرف على السورة: ${identifier}`);
}

function validateSurahAyah(identifier, ayahNum, surahs = SURAHS) {
  const surahNum = resolveSurahNumber(identifier, surahs);
  const surah = surahs[surahNum];
  if (!surah) {
    throw new Error(`السورة رقم ${surahNum} غير موجودة (النطاق الصحيح 1 إلى 114).`);
  }
  if (!Number.isInteger(ayahNum) || ayahNum < 1 || ayahNum > surah.totalVerses) {
    throw new Error(
      `رقم الآية (${ayahNum}) غير صحيح لسورة ${surah.nameAr} (عدد آياتها ${surah.totalVerses}).`
    );
  }
  return surah;
}

function countPagesInclusive(p1, p2) {
  return Math.abs(p2 - p1) + 1;
}

function calculateSmartHifz({
  startSurah,
  startAyah,
  endSurah,
  endAyah,
  mode = "sequential_path",
  surahs = SURAHS,
}) {
  const sMeta = validateSurahAyah(startSurah, startAyah, surahs);
  const eMeta = validateSurahAyah(endSurah, endAyah, surahs);

  const sPage = sMeta.verseToPage[startAyah];
  const ePage = eMeta.verseToPage[endAyah];

  const breakdown = [];

  if (sMeta.number === eMeta.number) {
    const p1 = Math.min(sPage, ePage);
    const p2 = Math.max(sPage, ePage);
    breakdown.push({
      stage:
        startAyah <= endAyah
          ? `سورة ${sMeta.nameAr} (من آية ${startAyah} إلى آية ${endAyah})`
          : `سورة ${sMeta.nameAr} (من آية ${startAyah} عكسياً إلى آية ${endAyah})`,
      fromPage: p1,
      toPage: p2,
      pagesCount: countPagesInclusive(p1, p2),
    });
  } else if (mode === "mushaf_direct") {
    const forward =
      sMeta.number < eMeta.number || (sMeta.number === eMeta.number && startAyah <= endAyah);
    const first = forward
      ? { meta: sMeta, ayah: startAyah, page: sPage }
      : { meta: eMeta, ayah: endAyah, page: ePage };
    const second = forward
      ? { meta: eMeta, ayah: endAyah, page: ePage }
      : { meta: sMeta, ayah: startAyah, page: sPage };

    breakdown.push({
      stage: `من ${first.meta.nameAr} آية ${first.ayah} إلى نهاية ${first.meta.nameAr}`,
      fromPage: first.page,
      toPage: first.meta.endPage,
      pagesCount: countPagesInclusive(first.page, first.meta.endPage),
    });

    for (let num = first.meta.number + 1; num < second.meta.number; num++) {
      if (surahs[num]) {
        const m = surahs[num];
        breakdown.push({
          stage: `كامل سورة ${m.nameAr}`,
          fromPage: m.startPage,
          toPage: m.endPage,
          pagesCount: countPagesInclusive(m.startPage, m.endPage),
        });
      }
    }

    breakdown.push({
      stage: `من بداية ${second.meta.nameAr} (آية 1) إلى ${second.meta.nameAr} آية ${second.ayah}`,
      fromPage: second.meta.startPage,
      toPage: second.page,
      pagesCount: countPagesInclusive(second.meta.startPage, second.page),
    });
  } else {
    breakdown.push({
      stage: `المتبقي من سورة ${sMeta.nameAr} (من آية ${startAyah} إلى نهاية السورة آية ${sMeta.totalVerses})`,
      fromPage: sPage,
      toPage: sMeta.endPage,
      pagesCount: countPagesInclusive(sPage, sMeta.endPage),
    });

    if (sMeta.number < eMeta.number) {
      for (let num = sMeta.number + 1; num < eMeta.number; num++) {
        if (surahs[num]) {
          const m = surahs[num];
          breakdown.push({
            stage: `كامل سورة ${m.nameAr}`,
            fromPage: m.startPage,
            toPage: m.endPage,
            pagesCount: countPagesInclusive(m.startPage, m.endPage),
          });
        }
      }
    }

    breakdown.push({
      stage: `من بداية سورة ${eMeta.nameAr} (آية 1) إلى آية ${endAyah}`,
      fromPage: eMeta.startPage,
      toPage: ePage,
      pagesCount: countPagesInclusive(eMeta.startPage, ePage),
    });
  }

  const totalAwjuhOrPages = breakdown.reduce((acc, item) => acc + item.pagesCount, 0);

  return {
    from: `${sMeta.nameAr} (${sMeta.number}:${startAyah}) [صفحة ${sPage}]`,
    to: `${eMeta.nameAr} (${eMeta.number}:${endAyah}) [صفحة ${ePage}]`,
    mode,
    totalAwjuhOrPages,
    breakdown,
  };
}

const sample = calculateSmartHifz({
  startSurah: "الروم",
  startAyah: 33,
  endSurah: "العنكبوت",
  endAyah: 67,
  mode: "sequential_path",
});

console.log(JSON.stringify(sample, null, 2));
