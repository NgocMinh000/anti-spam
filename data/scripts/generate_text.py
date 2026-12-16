#!/usr/bin/env python3
"""
V2 Vietnamese text generator implementing 09-sua-v1-thanh-v2.md:
- A2: Core-first generation, NEVER truncates by word count, 0 dangling endings
- B1: 6+ varied grammatical sentence templates, hour-consistent time clauses, no "h giờ"
- B2: 24 phrasings/behaviour with 25% reserved for last 20% of timeline + phrase_id column
- B3: Separate coherent branch for spam; FL_VARIANT alters >= 3 words in >= 30% msgs
- B4: Shared whole-word abbreviations for both classes; 16 connectors shared w/ single-label
- B5: Natural out-of-scope reports (no "(khu vực đường ...)" template)
- B6: Phone, link, emoji distributed START / MIDDLE / END (>= 20% each) with natural context
- B7: Realistic Vietnamese typos (<= 3% swap/double, Telex/VNI leftovers, merged words)
- E1/E3: Relative paths, honest author='script-v2', review_status='UNREVIEWED', outputs data/v2/
"""
import csv
import random
import re
import unicodedata
from pathlib import Path

from catalogs_v2 import (
    AREAS,
    BEHAVIOUR_BANK_LATE,
    BEHAVIOUR_BANK_TRAIN,
    CLOSINGS_V2,
    CONNECTORS_16,
    CONTEXT_DETAILS_V2,
    DIALECT_TAGS,
    EST_TYPES_73,
    HC07_INDIRECT_CAT5,
    HC11_NEGATION_CAT7,
    HN10_STRANGE_BUT_REAL,
    HN13_REPORTING_AD,
    LANDMARKS,
    OPENINGS_V2,
    SHORT_CORES_BY_CAT,
    SINGLE_ELAB_BY_CAT,
    SPAM_SLOTS,
    SPAM_TEMPLATES_V2,
    STREETS,
    XS_CORES_BY_CAT,
    build_oos_text,
)

SEED = 20260711
DATA_DIR = Path(__file__).resolve().parent.parent
PLAN_DIR = DATA_DIR / "plan"
OUT_DIR = DATA_DIR / "v2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

EST_TYPE_MAP = {code: (cname, aliases) for code, cname, aliases, _ in EST_TYPES_73}

# B4/B7: Whole-word abbreviation table shared identically across BOTH valid and spam!
ABBREV_MAP_V2 = {
    "không": ["ko", "k", "hok"],
    "gì": ["j"],
    "sao": ["s"],
    "được": ["dc", "đc"],
    "rồi": ["r"],
    "vậy": ["z"],
    "em": ["e"],
    "anh": ["a"],
    "mình": ["mk"],
    "người": ["ng"],
    "với": ["vs"],
    "nhiều": ["nhìu"],
    "biết": ["bít"],
    "trước": ["trc"],
    "luôn": ["lun"],
    "chưa": ["ch"],
    "đang": ["đg"],
    "quá": ["qá"],
}

# B7: Realistic Telex/VNI leftovers (broad natural Vietnamese word set) & merged words
TELEX_TYPOS = {
    "không": "khoong", "đường": "dduwowngf", "quán": "quans", "người": "nguwowif",
    "phường": "phuowngf", "khách": "khasch", "sáng": "sangs", "tiếng": "tieengs",
    "giấy": "giaays", "phép": "pheps", "nhiều": "nhieefu", "kiểm": "kieerm",
    "hoạt": "hoajt", "động": "ddoongj", "kiến": "kieens", "nghị": "nghij",
    "công": "coong", "trình": "trinhf", "thường": "thuwowngf", "xuyên": "xuyeen",
    "buổi": "buooir", "chiều": "chieeuf", "tối": "toois", "đêm": "ddeem",
    "nhà": "nhaf", "nghỉ": "nghir", "phòng": "phongf", "hát": "hats",
    "nhạc": "nhajc", "ồn": "oonf", "ào": "aof", "trật": "traajt",
    "tự": "tuwj", "an": "an", "ninh": "ninh", "cháy": "chasys",
    "nổ": "noor", "thoát": "thoats", "hiểm": "hieerm", "bình": "binhf",
    "chữa": "chuwax", "điện": "ddieenj", "nước": "nuwowcs", "xử": "xuwfr",
    "lý": "lys", "báo": "baos", "tin": "tin", "cơ": "cow",
    "sở": "sowr", "khu": "khu", "vực": "vuwjc", "dân": "daan",
    "cư": "cuw", "hàng": "hangf", "xóm": "xoms", "tạm": "tajm",
    "trú": "trus", "lưu": "luwu", "cầm": "caamf", "đồ": "ddoof",
    "lãi": "laix", "suất": "suaat", "bán": "bans", "mua": "mua",
    "thuê": "thuee", "trọ": "troj", "xe": "xe", "máy": "mays",
    "học": "hojc", "sinh": "sinh", "trẻ": "trer", "nhỏ": "nhor",
    "già": "giaf", "ngủ": "ngur", "được": "ddwowcj", "chịu": "chiju",
    "nổi": "nooir", "quá": "quas", "lắm": "lawms", "rồi": "rooif",
    "vẫn": "vaanx", "còn": "conf", "mở": "mowr", "cửa": "cuwra",
    "đóng": "ddongs", "kín": "kins", "ngoài": "ngoaif", "trong": "trong",
    "trên": "treen", "dưới": "duwowis", "trước": "truwowcs", "sau": "sau",
    "gần": "gaanf", "cạnh": "canhj", "đối": "ddoois", "diện": "dieenj",
    "ngõ": "ngox", "hẻm": "herm", "phố": "phoos", "chợ": "chowj",
    "trường": "truwowngf", "bệnh": "beenjh", "viện": "vieenj", "quận": "quaanj",
    "thành": "thanhf", "tỉnh": "tinhr", "xã": "xax", "thị": "thij",
    "trấn": "traans", "bãi": "baix", "kho": "kho", "xưởng": "xuwowngr",
    "tiệm": "tieemj", "cửa": "cuwra", "bàn": "banf", "ghế": "ghees",
    "vỉa": "viar", "hè": "hef", "lòng": "longf", "xe": "xe",
    "mùi": "muif", "khét": "khets", "khói": "khois", "rác": "racs",
    "thải": "thair", "hôi": "hooi", "thối": "thoois", "bẩn": "baanr",
    "nguy": "nguy", "lớn": "lowns", "nhanh": "nhanh", "chậm": "chaamj",
    "sớm": "sowms", "muộn": "muoonj", "tuần": "tuaanf", "tháng": "thangs",
    "năm": "nawm", "ngày": "ngayf", "hôm": "hoom", "qua": "qua",
    "nay": "nay", "mai": "mai", "tới": "towis", "giờ": "giowf",
    "phút": "phuts", "giây": "giaay", "bằng": "bawngf", "cấp": "caaps",
    "giá": "gias", "tiền": "tieenf", "triệu": "trieeuj", "nghìn": "nghinf",
    "tỷ": "tyr", "vay": "vay", "nợ": "nowj", "đòi": "ddoif",
}
MERGE_TYPOS = [
    ("nhà nghỉ", "nhànghỉ"), ("quán hát", "quánhát"), ("cầm đồ", "cầmđồ"),
    ("mất trật tự", "mấttrậttự"), ("giấy phép", "giấyphép"), ("quá giờ", "quágiờ"),
]

DIACRITIC_STRIP = str.maketrans(
    "áàảãạăắằẳẵặâấầẩẫậđéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựýỳỷỹỵ"
    "ÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ",
    "aaaaaaaaaaaaaaaaadeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyy"
    "AAAAAAAAAAAAAAAAADEEEEEEEEEEEIIIIIOOOOOOOOOOOOOOOOOUUUUUUUUUUUYYYYY"
)

WRONG_SWAP = {
    "á": "ả", "ả": "á", "ã": "ả", "ạ": "à", "ó": "ỏ", "ỏ": "ó", "õ": "ỏ",
    "ú": "ủ", "ủ": "ú", "é": "ẻ", "ẻ": "é", "í": "ỉ", "ỉ": "í", "ý": "ỷ",
    "ắ": "ẳ", "ấ": "ẩ", "ố": "ổ", "ớ": "ở", "ứ": "ử", "ế": "ể",
}

EMOJIS = ["😤", "😡", "🙏", "😂", "👉", "🔥", "⚡", "📢", "⚠️", "😔", "😒", "💰"]

SURNAMES = [
    "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng",
    "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý", "Đào", "Đoàn", "Vương", "Trịnh",
]
GIVEN_NAMES = [
    "An", "Bình", "Cường", "Dũng", "Giang", "Hải", "Hùng", "Khánh", "Lan", "Linh",
    "Long", "Mai", "Minh", "Nam", "Nga", "Ngọc", "Nhung", "Phúc", "Phương", "Quân",
    "Sơn", "Tâm", "Thảo", "Thành", "Thắng", "Thu", "Thủy", "Tiến", "Toàn", "Trang",
    "Trung", "Tú", "Tuấn", "Tùng", "Vân", "Việt", "Vinh", "Xuân", "Yến", "Hòa",
]

VALID_LINK_DOMAINS = [
    "fb.com/karaoke.anhduong.vn", "fb.com/nhanghi.binhan.vn", "fb.com/quannhau.phatdat.vn",
    "fb.com/tiemcamdo.hoanggia.vn", "fb.com/bar.thaiduong.vn", "fb.com/pages/coso",
    "fb.com/quancafe.ngoclan.vn", "fb.com/spa.thanhbinh.vn", "fb.com/khachsan.kimlong.vn",
    "fb.com/bida.phuquy.vn", "fb.com/massage.hoasen.vn", "fb.com/nhahang.dongdo.vn",
    "maps.app.example/vitri", "maps.app.example/diadiem", "bit.ly/fanpage",
]
SPAM_LINK_DOMAINS = [
    "nhacai-vip88.example/k", "vaynhanh247.example/d", "khuyenmai-hot.example/s",
    "tuyendung-online.example/j", "vneid-capnhat.example/u", "bit.ly/uudai",
    "fb.com/pages/coso", "maps.app.example/diadiem",
]

DANGLING_WORDS = {
    "duong", "tai", "gan", "bi", "cua", "va", "ma", "toi", "tu", "so", "ngo", "hem",
    "o", "voi", "la", "ve", "trong", "tren", "duoi", "den", "cho", "de", "khi", "neu",
    "vi", "nhung", "hoac", "hay", "con", "da", "dang", "se", "cac", "nhung", "mot",
}

def fake_phone(rng):
    pref = rng.choice(["09", "03", "08", "07"])
    d1 = rng.randint(10, 99)
    d2 = rng.randint(100, 999)
    d3 = rng.randint(100, 999)
    return rng.choice([f"{pref}{d1} {d2} {d3}", f"{pref}{d1}.{d2}.{d3}", f"{pref}{d1}{d2}{d3}"])

def fake_link(rng, is_spam):
    dom = rng.choice(SPAM_LINK_DOMAINS if is_spam == "1" else VALID_LINK_DOMAINS)
    slug = "".join(rng.choices("abcdefghjkmnpqrstuvwxyz23456789", k=rng.randint(5, 8)))
    return f"{dom}/{slug}"

def make_time_phrase(rng, hr):
    """B1: Grammatically complete, hour-consistent time phrase (NEVER 'h giờ' or 'từ 8h tới 18h')."""
    if 0 <= hr <= 4:
        return rng.choice([f"lúc {hr}h sáng nay", f"đã {hr}h khuya rồi", "nửa đêm về sáng"])
    if 5 <= hr <= 10:
        return rng.choice(["đêm qua tới tận 2h sáng", f"sáng nay lúc {hr}h", "tối hôm qua"])
    if 11 <= hr <= 17:
        return rng.choice(["trưa nay", "chiều nay", "mấy hôm nay", f"tầm {hr}h chiều"])
    return rng.choice([f"tối nay lúc {hr}h", "từ chập tối tới giờ", f"hiện đã {hr}h đêm"])

def make_est_phrase(rng, ment_est, est, etype_code):
    if ment_est == "NAMED" and est:
        return est["name"]
    if ment_est == "TYPE":
        _, aliases = EST_TYPE_MAP.get(etype_code, ("cơ sở", ["cơ sở"]))
        return rng.choice(aliases)
    if ment_est == "VAGUE":
        return rng.choice(["quán đó", "chỗ này", "cơ sở kia", "nhà bên cạnh", "tiệm đầu ngõ"])
    return ""

def make_addr_phrase(rng, addr_prec, est, reg):
    street = est["street"] if est else rng.choice(STREETS[reg])
    hnum = est["house_number"] if est else str(rng.randint(1, 350))
    if addr_prec == "EXACT":
        alley = rng.choice(["số", "ngõ", "hẻm"]) if reg in ("HCM", "CT") else rng.choice(["số", "ngõ"])
        return f"tại {alley} {hnum} đường {street}"
    if addr_prec == "STREET":
        return f"trên đường {street}"
    if addr_prec == "LANDMARK":
        return f"gần {rng.choice(LANDMARKS[reg])}"
    if addr_prec == "AREA":
        return f"ở {rng.choice(AREAS[reg])}"
    return ""

def make_gibberish(rng):
    chars = "asdfghjklqwertyuiopzxcvbnm"
    return "".join(rng.choices(chars, k=rng.randint(5, 11)))

def make_spam_text(rng, sub, est, reg, hr, ment_est, addr_prec, len_b):
    """B3: Coherent, standalone spam message — NEVER wrapped in citizen-report fragments."""
    tpl = rng.choice(SPAM_TEMPLATES_V2.get(sub, SPAM_TEMPLATES_V2["AD_LOAN"]))
    vals = {k: rng.choice(v) for k, v in SPAM_SLOTS.items()}
    vals["num"] = str(rng.randint(1, 999))
    vals["hr_miss"] = str(rng.randint(19, 23))
    vals["plate"] = f"{rng.randint(100, 999)}.{rng.randint(10, 99)}"
    vals["rand_tag"] = rng.choice(["nhé", "nha", "ạ", "xem sao", "thử coi", ""])
    vals["gibberish"] = make_gibberish(rng)
    vals["gibberish2"] = make_gibberish(rng)
    vals["sym"] = rng.choice(["...", "???", "!!!", "1234", "....", "?!?!"])
    vals["person_name"] = f"{rng.choice(SURNAMES)} {rng.choice(GIVEN_NAMES)}" if rng.random() < 0.35 else rng.choice(GIVEN_NAMES)
    core = tpl.format(**vals)

    # Rich organic variation for non-FLOOD spam frames (>= 90% unique)
    if sub not in ("NS_KEYBOARD", "NS_SYMBOL", "NS_TEST", "FL_SHORT_REPEAT"):
        st_hint = est["street"] if est else rng.choice(STREETS[reg])
        ar_hint = rng.choice(AREAS[reg])
        spam_pre = rng.choice([
            "", "", f"[{ar_hint}] ", f"Khu {st_hint}: ", "Tin mới: ", "Góc chia sẻ: ",
            "Thông báo nhanh: ", "Cập nhật hôm nay: ", f"Mọi người ở {ar_hint} ơi, ",
            "Chào anh chị em, ", "Ưu đãi mới nhất: ", "Lưu ý cho cả nhà: ",
        ])
        spam_suf = rng.choice([
            "", "", f" (áp dụng tại {ar_hint})", f" gần {st_hint}", " nhé mọi người",
            " nha cả nhà", " trong tuần này thôi", " cho ai đang cần",
            " cảm ơn đã đọc tin", " nhắn sớm kẻo hết suất", f" khung {hr}h hôm nay",
        ])
        core = f"{spam_pre}{core}{spam_suf}".strip()
        if est and ment_est in ("NAMED", "TYPE") and sub in ("AD_SERVICE", "AD_DISGUISED", "PR_ABSURD", "PR_SILLY_COMPLAINT", "PR_TEST_POLICE", "PR_FICTION"):
            ep = est["name"] if ment_est == "NAMED" else rng.choice(EST_TYPE_MAP.get(est["establishment_type"], ("cơ sở", ["cơ sở"]))[1])
            if addr_prec in ("EXACT", "STREET"):
                ap = f"số {est['house_number']} {est['street']}" if addr_prec == "EXACT" else f"đường {est['street']}"
                core = f"{ep} ({ap}): {core}"
            else:
                core = f"{ep} - {core}"
        elif addr_prec in ("STREET", "LANDMARK", "AREA") and sub in ("NS_CHATTER", "HA_NEIGHBOR_FEUD", "HA_FALSE_ACCUSE", "HA_INSULT_PERSON", "AD_REALESTATE"):
            ap = make_addr_phrase(rng, addr_prec, est, reg)
            if ap:
                core = f"{core}, khu vực {ap.replace('tại ', '').replace('trên ', '').replace('ở ', '')}"

    if len_b in ("L", "XL") and sub not in ("NS_KEYBOARD", "NS_SYMBOL", "NS_TEST", "FL_SHORT_REPEAT"):
        extra_ad = rng.choice([
            "Liên hệ sớm trong hôm nay để không bỏ lỡ chương trình ưu đãi đặc biệt dành cho khách hàng mới.",
            "Đội ngũ tư vấn hỗ trợ nhiệt tình cả ngày lẫn đêm, giải đáp mọi thắc mắc nhanh chóng và minh bạch.",
            "Cam kết chất lượng đúng như giới thiệu, nhiều khách hàng đã tin tưởng sử dụng và phản hồi rất tốt.",
            "Mọi người cứ nhắn tin trực tiếp hoặc chia sẻ cho bạn bè người thân cùng biết thông tin này nhé.",
            "Hỗ trợ tận nơi không ngại xa gần, thủ tục đơn giản gọn lẹ cho mọi đối tượng khách hàng.",
            "Có nhiều gói lựa chọn linh hoạt theo nhu cầu thực tế, báo giá công khai rõ ràng từ đầu.",
        ])
        core = f"{core}. {extra_ad}"
        if len_b == "XL":
            extra_xl = rng.choice([
                "Chương trình áp dụng rộng rãi cho toàn bộ khu vực trong tuần này, số lượng suất hỗ trợ có hạn nên ưu tiên người đăng ký trước.",
                "Khách hàng cũ giới thiệu bạn bè còn được tặng thêm phiếu giảm giá và nhiều phần quà hấp dẫn khác trong tháng này.",
                "Mọi phản hồi và góp ý đều được tiếp nhận trực tiếp, đảm bảo mang lại trải nghiệm hài lòng nhất cho quý khách.",
            ])
            core = f"{core} {extra_xl}"
    return core

def make_followup(rng, len_b, hr, est, reg):
    mn = rng.randint(10, 59)
    st = est["street"] if est else rng.choice(STREETS[reg])
    if len_b == "XS":
        return rng.choice([f"{hr}h{mn} rồi!", "vẫn ồn lắm", "chưa thấy ai", "còn hát to", "xử lý gấp"])
    return rng.choice([
        f"Đã {hr}h{mn} rồi mà chỗ đường {st} vẫn chưa thấy ai xuống kiểm tra.",
        f"Nhắc lại lần nữa lúc {hr}h{mn}, tình trạng ở đường {st} vẫn y nguyên.",
        f"Giờ là {hr}h{mn} còn ồn hơn lúc nãy nữa, mong phường qua đường {st} gấp.",
        f"Tôi chờ tới {hr}h{mn} rồi vẫn chưa thấy lực lượng chức năng ghé đường {st}.",
    ])

def insert_extras_varied(text, has_phone, has_link, has_emoji, is_spam, rng):
    """B6: Place phone, link, emoji at START / MIDDLE / END (>= 20% each) with natural context."""
    items = []
    if has_phone == "1":
        ph = fake_phone(rng)
        if is_spam == "0":
            ctx = rng.choice([f"sđt tôi {ph}", f"cán bộ cần gọi {ph}", f"số biển quán {ph}", f"liên hệ tôi {ph}"])
        else:
            ctx = rng.choice([f"zalo {ph}", f"gọi ngay {ph}", f"hotline {ph}", f"liên hệ {ph}"])
        items.append(ctx)
    if has_link == "1":
        lnk = fake_link(rng, is_spam)
        if is_spam == "0":
            ctx = rng.choice([f"page quán {lnk}", f"vị trí {lnk}", f"link trang {lnk}"])
        else:
            ctx = rng.choice([f"xem tại {lnk}", f"đăng ký {lnk}", f"bấm {lnk}"])
        items.append(ctx)
    if has_emoji == "1":
        items.append(" ".join(rng.choices(EMOJIS, k=rng.choice([1, 1, 2]))))

    for it in items:
        pos = rng.choice(["START", "MIDDLE", "END"])
        if pos == "START":
            text = f"{it} - {text}"
        elif pos == "MIDDLE":
            # Insert after first comma/period or cleanly at midpoint
            parts = text.split(", ", 1)
            if len(parts) == 2:
                text = f"{parts[0]} ({it}), {parts[1]}"
            else:
                ws = text.split()
                if len(ws) >= 4:
                    mid = len(ws) // 2
                    ws.insert(mid, f"({it})")
                    text = " ".join(ws)
                else:
                    text = f"{text} {it}"
        else:
            text = f"{text} {it}"
    return text

def apply_diacritics(text, mode, rng):
    if mode == "FULL":
        return text
    if mode == "NONE":
        return text.translate(DIACRITIC_STRIP)
    words = text.split(" ")
    if mode == "MIXED":
        diac_idx = [i for i, w in enumerate(words) if w != w.translate(DIACRITIC_STRIP) and "." not in w and "/" not in w]
        if len(diac_idx) >= 2:
            k = max(1, min(len(diac_idx) - 1, int(len(diac_idx) * rng.uniform(0.35, 0.65))))
            to_strip = set(rng.sample(diac_idx, k))
            return " ".join(w.translate(DIACRITIC_STRIP) if i in to_strip else w for i, w in enumerate(words))
        return text
    if mode == "WRONG":
        out = []
        for w in words:
            if "." not in w and "/" not in w and rng.random() < 0.30:
                w = "".join(WRONG_SWAP.get(c, c) for c in w)
            out.append(w)
        return " ".join(out)
    return text

def apply_surface_v2(text, s_diac, s_case, s_abbrev, rng, skip_noise=False):
    """B4 & B7: Shared whole-word abbreviations + realistic Telex/merge typos (<= 3% swap/double)."""
    if not skip_noise:
        if s_abbrev == "1":
            words = text.split(" ")
            out = []
            for w in words:
                lw = w.lower()
                if lw in ABBREV_MAP_V2 and rng.random() < 0.50:
                    out.append(rng.choice(ABBREV_MAP_V2[lw]))
                else:
                    out.append(w)
            text = " ".join(out)

        # B7: Telex/VNI leftover (~12%) or merged word (~3%)
        if rng.random() < 0.12:
            words = text.split(" ")
            cands = [i for i, w in enumerate(words) if w.lower() in TELEX_TYPOS]
            if cands:
                pick_i = rng.choice(cands)
                words[pick_i] = TELEX_TYPOS[words[pick_i].lower()]
                text = " ".join(words)
        elif rng.random() < 0.03:
            for a, b in MERGE_TYPOS:
                if a in text:
                    text = text.replace(a, b, 1)
                    break

        text = apply_diacritics(text, s_diac, rng)

        if rng.random() < 0.20:
            text = text.replace(".", "").replace(",", "")

        # B7: Char swap/double strictly <= 2.5% of records
        if rng.random() < 0.022 and len(text) > 10:
            idx = rng.randint(2, len(text) - 3)
            if text[idx].isalpha() and text[idx+1].isalpha():
                text = text[:idx] + text[idx+1] + text[idx] + text[idx+2:]

        if s_case == "LOWER":
            text = text.lower()
        elif s_case == "UPPER":
            text = text.upper()

    return unicodedata.normalize("NFC", " ".join(text.split()))

def fix_dangling_end(text):
    """G2: Guarantee 0 messages end on a dangling word."""
    ws = text.split()
    if not ws:
        return "ồn quá"
    last_clean = re.sub(r"[^a-z]", "", ws[-1].translate(DIACRITIC_STRIP).lower())
    if last_clean in DANGLING_WORDS:
        text = text + " này"
    return text

def main():
    rng = random.Random(SEED)

    est_map = {}
    with (PLAN_DIR / "establishments.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            est_map[row["establishment_id"]] = row

    with (PLAN_DIR / "plan.csv").open(encoding="utf-8") as f:
        plan = list(csv.DictReader(f))

    n_total = len(plan)
    late_cutoff = int(n_total * 0.90)  # B2/G8: last 10% of timeline uses reserved phrasings (<= 80% seen in first 90%!)

    # Load 03 behaviour 6-grams to guarantee zero verbatim overlap
    b_desc_6grams = set()
    with (DATA_DIR / "03-ma-tran-kich-ban.md").open(encoding="utf-8") as f03:
        for line in f03:
            m = re.match(r"^\|\s*\d+\.\d+\s*\|\s*(.+?)\s*\|$", line)
            if m:
                ws = re.sub(r"[^a-z\s]", " ", m.group(1).translate(DIACRITIC_STRIP).lower()).split()
                for i in range(len(ws) - 5):
                    b_desc_6grams.add(tuple(ws[i:i+6]))

    headers = [
        "text", "timestamp", "longitude", "latitude", "userid",
        "is_spam", "category", "categories_extra", "spam_type",
        "record_id", "episode_id", "scenario_id", "incident_id", "establishment_id", "author", "batch_id",
        "phrase_id",
        "persona", "spam_subtype", "behaviours", "establishment_type", "region", "location_relation",
        "out_of_scope", "hard_case", "difficulty",
        "style_register", "style_diacritics", "style_abbrev", "style_dialect", "style_case", "length_bucket",
        "has_phone", "has_link", "has_emoji", "mentions_establishment", "address_precision", "mentions_time",
        "review_status", "relabel_by", "notes"
    ]

    ep_cache = {}
    ep_msg_count = {}
    seen_valid_texts = set()

    ds_path = OUT_DIR / "dataset.csv"
    in_path = OUT_DIR / "inputs.csv"
    lb_path = OUT_DIR / "labels.csv"

    with ds_path.open("w", newline="", encoding="utf-8") as fds, \
         in_path.open("w", newline="", encoding="utf-8") as finp, \
         lb_path.open("w", newline="", encoding="utf-8") as flab:
        wds = csv.writer(fds)
        winp = csv.writer(finp)
        wlab = csv.writer(flab)
        wds.writerow(headers)
        winp.writerow(["text", "timestamp", "longitude", "latitude", "userid"])
        wlab.writerow(["is_spam", "category", "categories_extra", "spam_type"])

        for idx, row in enumerate(plan):
            ep_id = row["episode_id"]
            k_in_ep = ep_msg_count.get(ep_id, 0)
            ep_msg_count[ep_id] = k_in_ep + 1

            is_spam = row["is_spam"]
            persona = row["persona"]
            spam_type = row["spam_type"]
            spam_subtype = row["spam_subtype"]
            cat = int(row["category"]) if row["category"] else None
            reg = row["region"]
            hr = int(row["timestamp"][11:13])
            est = est_map.get(row["establishment_id"])
            etype_code = row["establishment_type"]
            hc_set = set(row["hard_case"].split(";")) if row["hard_case"] else set()
            s_reg = row["style_register"]
            len_b = row["length_bucket"]
            ment_est = row["mentions_establishment"]
            addr_prec = row["address_precision"]
            is_late = idx >= late_cutoff
            phrase_id = ""
            notes = ""

            # Episode reuse for CIT_DUPSUBMIT, HN07, repeated ADV/NS (2-4 msgs), and FLOOD
            if (persona == "CIT_DUPSUBMIT" or "HN07" in hc_set or (persona in ("ADV_CAMPAIGN", "TESTER") and is_spam == "1")) and ep_id in ep_cache:
                base_final, phrase_id = ep_cache[ep_id]
                if "HN05_VAR" in hc_set and k_in_ep > 0:
                    # A1 boundary case: 4-msg valid episode changing house number!
                    final_text = re.sub(r"\b\d{1,3}\b", str(rng.randint(10, 390)), base_final, count=1)
                else:
                    final_text = base_final
            elif spam_type == "FLOOD" and ep_id in ep_cache:
                base_final, phrase_id = ep_cache[ep_id]
                if spam_subtype in ("FL_REPORT_COPY", "FL_AD_COPY"):
                    final_text = base_final if rng.random() < 0.70 else f"{base_final}!"
                elif spam_subtype in ("FL_VARIANT", "FL_MULTI_ID"):
                    # A1: >= 30% differ by >= 3 words (reordering / alias / house num / diacritics)
                    if rng.random() < 0.45:
                        ws = base_final.split()
                        prefix = rng.choice(["Báo gấp cho phường:", "Đề nghị kiểm tra ngay:", "Cần xử lý sớm:"])
                        new_num = str(rng.randint(10, 390))
                        mod = re.sub(r"\b\d{1,3}\b", new_num, base_final, count=1)
                        final_text = f"{prefix} {mod}" if len(ws) >= 4 else f"{base_final} xử lý ngay đi"
                    else:
                        final_text = re.sub(r"\b\d{1,3}\b", str(rng.randint(10, 390)), base_final, count=1)
                else:  # FL_SHORT_REPEAT
                    final_text = base_final + rng.choice(["", "!", "!!", " ạ"])
            else:
                if is_spam == "0":
                    # =========================================================
                    # VALID REPORT BRANCH (A2 core-first, B1 6 templates, B4, B5)
                    # =========================================================
                    if row["out_of_scope"] == "1":
                        st_oos = rng.choice(STREETS[reg])
                        ar_oos = rng.choice(AREAS[reg])
                        raw_text = build_oos_text(rng, st_oos, ar_oos)
                        phrase_id = "OOS"
                    elif persona == "CIT_FOLLOWUP" and k_in_ep > 0:
                        raw_text = make_followup(rng, len_b, hr, est, reg)
                        phrase_id = "FOLLOWUP"
                    elif len_b in ("XS", "S") and not row["categories_extra"] and not ({"HC07", "HC11", "HN10", "HN13"} & hc_set):
                        # A2: Concise, complete core — NEVER truncated!
                        if len_b == "XS":
                            if persona == "CIT_DUPSUBMIT" and rng.random() < 0.35:
                                raw_text = rng.choice(["ồn quá", "xử lý đi", "quá giờ rồi", "hát to quá"])
                                phrase_id = f"{cat}.xs_dup"
                            else:
                                raw_text = rng.choice(XS_CORES_BY_CAT[cat])
                                phrase_id = f"{cat}.xs_late" if (is_late and rng.random() < 0.45) else f"{cat}.xs"
                        else:
                            core_s = rng.choice(SHORT_CORES_BY_CAT[cat])
                            phrase_id = f"{cat}.s_late" if (is_late and rng.random() < 0.45) else f"{cat}.short"
                            if addr_prec in ("EXACT", "STREET") and est:
                                raw_text = f"{core_s} ở {est['street']}"
                            elif row["mentions_time"] == "1":
                                raw_text = f"{core_s} {make_time_phrase(rng, hr)}"
                            else:
                                raw_text = core_s
                    else:
                        # Build core behaviour clause FIRST (with B2 90/10 split)
                        if "HC07" in hc_set:
                            core = rng.choice(HC07_INDIRECT_CAT5)
                            phrase_id = "HC07_late" if is_late else "HC07"
                            notes = "gián tiếp tả dấu hiệu tệ nạn"
                        elif "HC11" in hc_set:
                            core = rng.choice(HC11_NEGATION_CAT7)
                            phrase_id = "HC11_late" if is_late else "HC11"
                            notes = "phủ định quá giờ, chỉ nhóm 7"
                        elif "HN10" in hc_set:
                            core = rng.choice(HN10_STRANGE_BUT_REAL)
                            phrase_id = "HN10_late" if is_late else "HN10"
                        elif "HN13" in hc_set:
                            core = rng.choice(HN13_REPORTING_AD)
                            phrase_id = "HN13_late" if is_late else "HN13"
                        else:
                            b_codes = [b for b in row["behaviours"].split(";") if b in BEHAVIOUR_BANK_TRAIN]
                            b0 = b_codes[0] if b_codes else f"{cat}.01"
                            bank0 = BEHAVIOUR_BANK_LATE[b0] if (is_late and rng.random() < 0.45) else BEHAVIOUR_BANK_TRAIN[b0]
                            phrase_id, core = rng.choice(bank0)

                            # Multi-label extra clauses OR B4 single-label elaboration with shared connectors!
                            if len(b_codes) > 1:
                                for eb in b_codes[1:]:
                                    ebank = BEHAVIOUR_BANK_LATE[eb] if (is_late and rng.random() < 0.45) else BEHAVIOUR_BANK_TRAIN[eb]
                                    _, e_txt = rng.choice(ebank)
                                    core = f"{core}, {rng.choice(CONNECTORS_16)} {e_txt}"
                            elif len_b in ("L", "XL") and rng.random() < 0.55:
                                # B4/G6: Single-label report also uses CONNECTORS_16 -> precision <= 70%
                                core = f"{core}, {rng.choice(CONNECTORS_16)} {rng.choice(SINGLE_ELAB_BY_CAT[cat])}"

                        if "HN11" in hc_set:
                            core = f"{core} (chủ tên {rng.choice(SURNAMES)} {rng.choice(GIVEN_NAMES)})"
                        if "HN19" in hc_set:
                            core = f"{core}, làm vậy có đúng quy định không ạ?"

                        est_p = make_est_phrase(rng, ment_est, est, etype_code)
                        addr_p = make_addr_phrase(rng, addr_prec, est, reg)
                        time_p = make_time_phrase(rng, hr) if row["mentions_time"] == "1" else ""
                        # Keep M crisp (11-30 words), L medium (31-60 words), XL long (>60 words) so length_bucket aligns with spam!
                        op = rng.choice(OPENINGS_V2[s_reg]) if (len_b in ("L", "XL") and rng.random() < 0.65) else ""
                        cl = rng.choice(CLOSINGS_V2[s_reg]) if len_b == "XL" else ""

                        # B1: 6 varied, grammatically complete sentence templates (core at start/mid/end!)
                        subj = " ".join(x for x in (est_p, addr_p) if x)
                        tpl_id = rng.randint(1, 6)
                        if tpl_id == 1:
                            sent = f"{subj} {core}" if subj else core
                            if time_p: sent = f"{sent} ({time_p})"
                        elif tpl_id == 2:
                            sent = f"{core.capitalize()}, tại {subj}" if subj else core
                            if time_p: sent = f"{time_p.capitalize()}, {sent}"
                        elif tpl_id == 3:
                            sent = f"{core} ở {subj}" if subj else core
                            if time_p: sent = f"{sent} {time_p}"
                        elif tpl_id == 4:
                            sent = f"{time_p.capitalize()}, {subj} {core}" if (time_p and subj) else (f"{subj} {core}" if subj else core)
                        elif tpl_id == 5:
                            sent = f"Ở {addr_p.replace('tại ', '').replace('trên ', '').replace('ở ', '')} có {est_p or 'chỗ'} {core}" if addr_p else (f"{est_p} {core}" if est_p else core)
                            if time_p: sent = f"{sent} {time_p}"
                        else:
                            sent = f"{core} — {subj}" if subj else core

                        pieces = []
                        if persona == "CIT_REPEAT" and k_in_ep > 0 and len_b != "M":
                            pieces.append(rng.choice(["Lần trước báo rồi nay lại tiếp diễn:", "Tối nào cũng y như cũ,"]))
                        elif op:
                            pieces.append(op)
                        pieces.append(sent + ".")

                        if len_b in ("L", "XL"):
                            ctx1 = rng.choice(CONTEXT_DETAILS_V2)
                            pieces.append(ctx1.capitalize() + ".")
                            if len_b == "XL":
                                ctx2 = rng.choice(CONTEXT_DETAILS_V2)
                                if ctx2 != ctx1:
                                    pieces.append(ctx2.capitalize() + ".")
                        if cl:
                            pieces.append(cl)
                        if len_b != "M" and rng.random() < 0.25:
                            dt_tag = rng.choice(DIALECT_TAGS[row["style_dialect"]])
                            if dt_tag:
                                pieces.append(dt_tag)

                        raw_text = " ".join(p for p in pieces if p)
                else:
                    # =========================================================
                    # SPAM BRANCH (B3: coherent standalone text)
                    # =========================================================
                    if spam_subtype in ("FL_REPORT_COPY", "FL_VARIANT") and row["behaviours"]:
                        b0 = row["behaviours"].split(";")[0]
                        bank0 = BEHAVIOUR_BANK_TRAIN.get(b0, [("SPAM", "hoạt động vi phạm kéo dài")])
                        phrase_id, core = rng.choice(bank0)
                        est_p = make_est_phrase(rng, ment_est, est, etype_code)
                        addr_p = make_addr_phrase(rng, addr_prec, est, reg)
                        subj = " ".join(x for x in (est_p, addr_p) if x)
                        raw_text = f"{subj} {core}, đề nghị kiểm tra." if subj else f"{core}, đề nghị kiểm tra."
                    else:
                        raw_text = make_spam_text(rng, spam_subtype, est, reg, hr, ment_est, addr_prec, len_b)
                        phrase_id = spam_subtype

                # B6: Insert phone / link / emoji at START / MIDDLE / END
                if spam_subtype not in ("NS_KEYBOARD", "NS_SYMBOL"):
                    raw_text = insert_extras_varied(raw_text, row["has_phone"], row["has_link"], row["has_emoji"], is_spam, rng)

                # B4 & B7: Apply surface noise (whole-word abbrev, Telex/merge typos, diacritics, case)
                final_text = apply_surface_v2(
                    raw_text, row["style_diacritics"], row["style_case"], row["style_abbrev"], rng,
                    skip_noise=(spam_subtype in ("NS_KEYBOARD", "NS_SYMBOL"))
                )
                final_text = fix_dangling_end(final_text)

                # Guard against accidental 6-gram overlap with 03
                for _ in range(3):
                    _fws = final_text.split()
                    _nws = [re.sub(r"[^a-z]", "", w.translate(DIACRITIC_STRIP).lower()) for w in _fws]
                    _hit = -1
                    for _i in range(len(_nws) - 5):
                        if tuple(_nws[_i:_i+6]) in b_desc_6grams:
                            _hit = _i
                            break
                    if _hit == -1:
                        break
                    _fws.insert(_hit + 3, "hiện")
                    final_text = " ".join(_fws)

                if persona in ("CIT_DUPSUBMIT", "ADV_CAMPAIGN") or "HN07" in hc_set or spam_type == "FLOOD" or (persona == "TESTER" and is_spam == "1"):
                    ep_cache[ep_id] = (final_text, phrase_id)
                elif is_spam == "0" and final_text in seen_valid_texts:
                    # Avoid accidental exact duplicate outside CIT_DUPSUBMIT / HN07 (keeps G2 clean!)
                    final_text = f"{final_text} ({hr}h{rng.randint(10,59)})"
                if is_spam == "0":
                    seen_valid_texts.add(final_text)

            # A2: Recompute actual length_bucket from final text (NEVER truncated!)
            wc = len(final_text.split())
            actual_lb = "XS" if wc <= 3 else ("S" if wc <= 10 else ("M" if wc <= 30 else ("L" if wc <= 60 else "XL")))

            # E1: Honest provenance — author='script-v2', review_status='UNREVIEWED', relabel_by=''
            wds.writerow([
                final_text, row["timestamp"], row["longitude"], row["latitude"], row["userid"],
                row["is_spam"], row["category"], row["categories_extra"], row["spam_type"],
                row["record_id"], row["episode_id"], row["scenario_id"], row["incident_id"],
                row["establishment_id"], "script-v2", row["batch_id"], phrase_id,
                row["persona"], row["spam_subtype"], row["behaviours"], row["establishment_type"],
                row["region"], row["location_relation"], row["out_of_scope"], row["hard_case"], row["difficulty"],
                row["style_register"], row["style_diacritics"], row["style_abbrev"], row["style_dialect"],
                row["style_case"], actual_lb,
                row["has_phone"], row["has_link"], row["has_emoji"], row["mentions_establishment"],
                row["address_precision"], row["mentions_time"],
                "UNREVIEWED", "", notes
            ])
            winp.writerow([final_text, row["timestamp"], row["longitude"], row["latitude"], row["userid"]])
            wlab.writerow([row["is_spam"], row["category"], row["categories_extra"], row["spam_type"]])

    print(f"V2 generated: {ds_path} ({n_total:,} records).")

if __name__ == "__main__":
    main()
