"""
Full 114-Surah Smart Quran Memorization (Hifz) Page/Wajh Calculator
-------------------------------------------------------------------
Uses the complete 114-surah / 6,236-ayah Madani Mushaf (604 pages) dataset.
Supports:
1. Any start surah/ayah and end surah/ayah across all 114 surahs (by number or Arabic name).
2. Sequential path across surahs (including reverse surah order such as starting at
   Surah Ar-Rum [30] ayah 33, finishing Ar-Rum, and continuing from Surah Al-Ankabut [29]
   ayah 1 up to ayah 67).
3. Direct Mushaf range mode ("mushaf_direct").
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple, Union


@dataclass
class SurahMeta:
    number: int
    name_ar: str
    name_en: str
    total_verses: int
    start_page: int
    end_page: int
    verse_to_page: Dict[int, int]


def load_surahs(json_path: Union[str, Path] = None) -> Dict[int, SurahMeta]:
    if json_path is None:
        json_path = Path(__file__).with_name("madani_mushaf_114_surahs.json")
    with open(json_path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    surahs: Dict[int, SurahMeta] = {}
    for k, item in raw.items():
        num = int(k)
        v2p = {int(v): int(p) for v, p in item["verse_to_page"].items()}
        surahs[num] = SurahMeta(
            number=num,
            name_ar=item["name_ar"],
            name_en=item["name_en"],
            total_verses=int(item["total_verses"]),
            start_page=int(item["start_page"]),
            end_page=int(item["end_page"]),
            verse_to_page=v2p,
        )
    return surahs


SURAHS: Dict[int, SurahMeta] = load_surahs()


def resolve_surah_number(surah_identifier: Union[int, str], surahs: Dict[int, SurahMeta] = SURAHS) -> int:
    if isinstance(surah_identifier, int):
        return surah_identifier
    s_clean = surah_identifier.strip()
    if s_clean.isdigit():
        return int(s_clean)
    # Match Arabic name with or without "سورة" and normalized alef/taa marbuta
    def norm(txt: str) -> str:
        txt = txt.replace("سورة", "").strip()
        txt = txt.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
        txt = txt.replace("ى", "ي").replace("ة", "ه")
        return txt

    target = norm(s_clean)
    for num, meta in surahs.items():
        if norm(meta.name_ar) == target or meta.name_en.lower() == s_clean.lower():
            return num
    raise ValueError(f"لم يتم التعرف على السورة: {surah_identifier}")


def validate_surah_ayah(
    surah_identifier: Union[int, str],
    ayah_num: int,
    surahs: Dict[int, SurahMeta] = SURAHS,
) -> SurahMeta:
    surah_num = resolve_surah_number(surah_identifier, surahs)
    if surah_num not in surahs:
        raise ValueError(f"السورة رقم {surah_num} غير موجودة (النطاق الصحيح 1 إلى 114).")
    meta = surahs[surah_num]
    if not (1 <= ayah_num <= meta.total_verses):
        raise ValueError(
            f"رقم الآية ({ayah_num}) غير صحيح لسورة {meta.name_ar} (عدد آياتها {meta.total_verses})."
        )
    return meta


def count_pages_inclusive(start_page: int, end_page: int) -> int:
    return abs(end_page - start_page) + 1


def calculate_smart_hifz(
    start_surah: Union[int, str],
    start_ayah: int,
    end_surah: Union[int, str],
    end_ayah: int,
    mode: str = "sequential_path",
    surahs: Dict[int, SurahMeta] = SURAHS,
) -> dict:
    s_meta = validate_surah_ayah(start_surah, start_ayah, surahs)
    e_meta = validate_surah_ayah(end_surah, end_ayah, surahs)

    s_page = s_meta.verse_to_page[start_ayah]
    e_page = e_meta.verse_to_page[end_ayah]

    segments: List[Tuple[str, int, int, int]] = []

    if s_meta.number == e_meta.number:
        p1, p2 = min(s_page, e_page), max(s_page, e_page)
        seg_pages = count_pages_inclusive(p1, p2)
        desc = (
            f"سورة {s_meta.name_ar} (من آية {start_ayah} إلى آية {end_ayah})"
            if start_ayah <= end_ayah
            else f"سورة {s_meta.name_ar} (من آية {start_ayah} عكسياً إلى آية {end_ayah})"
        )
        segments.append((desc, p1, p2, seg_pages))

    elif mode == "mushaf_direct":
        if (s_meta.number, start_ayah) <= (e_meta.number, end_ayah):
            first_meta, first_ayah, first_page = s_meta, start_ayah, s_page
            second_meta, second_ayah, second_page = e_meta, end_ayah, e_page
        else:
            first_meta, first_ayah, first_page = e_meta, end_ayah, e_page
            second_meta, second_ayah, second_page = s_meta, start_ayah, s_page

        seg1_pages = count_pages_inclusive(first_page, first_meta.end_page)
        segments.append((
            f"من {first_meta.name_ar} آية {first_ayah} إلى نهاية {first_meta.name_ar}",
            first_page,
            first_meta.end_page,
            seg1_pages,
        ))

        for num in range(first_meta.number + 1, second_meta.number):
            if num in surahs:
                m = surahs[num]
                mid_pages = count_pages_inclusive(m.start_page, m.end_page)
                segments.append((f"كامل سورة {m.name_ar}", m.start_page, m.end_page, mid_pages))

        seg2_pages = count_pages_inclusive(second_meta.start_page, second_page)
        segments.append((
            f"من بداية {second_meta.name_ar} (آية 1) إلى {second_meta.name_ar} آية {second_ayah}",
            second_meta.start_page,
            second_page,
            seg2_pages,
        ))

    else:
        # sequential_path:
        # 1) Remaining of start surah from start_ayah to end of start_surah
        seg1_pages = count_pages_inclusive(s_page, s_meta.end_page)
        segments.append((
            f"المتبقي من سورة {s_meta.name_ar} (من آية {start_ayah} إلى نهاية السورة آية {s_meta.total_verses})",
            s_page,
            s_meta.end_page,
            seg1_pages,
        ))

        # 2) Any full surahs strictly between s_meta.number and e_meta.number along the chosen direction
        if s_meta.number < e_meta.number:
            for num in range(s_meta.number + 1, e_meta.number):
                if num in surahs:
                    m = surahs[num]
                    mid_pages = count_pages_inclusive(m.start_page, m.end_page)
                    segments.append((f"كامل سورة {m.name_ar}", m.start_page, m.end_page, mid_pages))

        # 3) From beginning of end_surah (ayah 1) up to end_ayah
        seg2_pages = count_pages_inclusive(e_meta.start_page, e_page)
        segments.append((
            f"من بداية سورة {e_meta.name_ar} (آية 1) إلى آية {end_ayah}",
            e_meta.start_page,
            e_page,
            seg2_pages,
        ))

    total_pages = sum(x[3] for x in segments)

    return {
        "from": f"{s_meta.name_ar} ({s_meta.number}:{start_ayah}) [صفحة {s_page}]",
        "to": f"{e_meta.name_ar} ({e_meta.number}:{end_ayah}) [صفحة {e_page}]",
        "mode": mode,
        "total_awjuh_or_pages": total_pages,
        "breakdown": [
            {
                "stage": label,
                "from_page": p_from,
                "to_page": p_to,
                "pages_count": cnt,
            }
            for label, p_from, p_to, cnt in segments
        ],
    }


if __name__ == "__main__":
    res = calculate_smart_hifz("الروم", 33, "العنكبوت", 67, mode="sequential_path")
    print(json.dumps(res, ensure_ascii=False, indent=2))
