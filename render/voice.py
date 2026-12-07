"""Tạo giọng đọc cho video bảng tin bằng Vbee (mỗi cảnh một câu, khớp với cảnh trong video).

Xác thực: Network secret của môi trường Claude cho host api.vbee.vn gắn sẵn 2 header
Authorization: Bearer <token> và App-Id: <app id>. Chạy ở nơi khác thì đặt VBEE_TOKEN và VBEE_APP_ID.
Giọng: --voice hoặc biến môi trường VBEE_VOICE (mặc định giọng clone Nguyễn Hoài Anh).

Ví dụ:
  python3 render/voice.py examples/bangtin-mau.json --dry-run          # chỉ in lời đọc
  python3 render/voice.py examples/bangtin-mau.json --out /tmp/props.json
  python3 render/voice.py voices                                        # liệt kê giọng
Kết quả --out là JSON bảng tin có thêm trường "voice" để truyền cho render/video.sh.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import requests

API = "https://api.vbee.vn/v1/tts"
VOICES_API = "https://vbee.vn/api/public/v1/voices"
LEGACY_API = "https://vbee.vn/api/v1/tts"
DEFAULT_VOICE = "s_cantho_male_nghoaianhdocnhanh_zero_shot_advertise_vc"  # giọng clone Nguyễn Hoài Anh (đọc nhanh, từ 11/11/2026)
DEFAULT_SPEED = "1.0"
MAX_CHARS = 300
ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "video" / "public"
CONTACT = json.loads((ROOT / "assets" / "brand.json").read_text(encoding="utf-8"))

ABBR = [  # viết tắt trên ảnh -> cách đọc
    (r"\bNV/CV\b", "nhân viên, chuyên viên"),
    (r"\bNV\b", "nhân viên"),
    (r"\bCVC\b", "chuyên viên chính"),
    (r"\bCV\b", "chuyên viên"),
    (r"\bKH\b", "khách hàng"),
    (r"\bSX\b", "sản xuất"),
    (r"\bXD\b", "xây dựng"),
    (r"\bTP\. ?HCM\b", "Thành phố Hồ Chí Minh"),
    (r"\bTP\. ", "Thành phố "),
    (r"\bTP\b", "trưởng phòng"),
    (r"\bQHKH\b", "quan hệ khách hàng"),
    (r"\bBĐS\b", "bất động sản"),
    (r"\bTM-DV\b", "thương mại dịch vụ"),
    (r"&", "và"),
    (r"\s*\(([^)]*)\)", r", \1,"),
    (r"\bĐBSCL\b", "Đồng bằng sông Cửu Long"),
    (r"\bTNHH\b", "trách nhiệm hữu hạn"),
    (r"\bTMCP\b", "thương mại cổ phần"),
    (r"\bMTV\b", "một thành viên"),
    (r"\bCông ty CP\b", "Công ty cổ phần"),
]

DIGITS = "không một hai ba bốn năm sáu bảy tám chín".split()


def spoken(text):
    text = text.replace("24/7", "hai bốn trên bảy")
    for pat, rep in ABBR:
        text = re.sub(pat, rep, text)
    text = re.sub(r"(\d+)\s*[–-]\s*(\d+)", r"\1 đến \2", text)
    text = re.sub(r",\s*([,.])", r"\1", text)
    text = re.sub(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", r"\1 tháng \2 năm \3", text)
    text = re.sub(r"\b(\d{1,2})/(\d{1,2})\b", r"\1 tháng \2", text)
    text = re.sub(r"\b24\b", "hai mươi bốn", text)  # Vbee hay đọc "hai mươi tư"; Design24 đã có trong phat-am.json là "hai bốn"
    text = re.sub(r"\s+", " ", text).strip()
    # Viết hoa chữ đầu mỗi câu
    return re.sub(r"(^|[.!?]\s+)(\w)", lambda m: m.group(1) + m.group(2).upper(), text)


def phone(num):
    """Đọc số điện thoại theo từng nhóm chữ số."""
    groups = num.split()
    return ", ".join(" ".join(DIGITS[int(c)] for c in g if c.isdigit()) for g in groups)


def title(name):
    words = spoken(name).lower().split()
    return " ".join(w if w in ("và",) else w[:1].upper() + w[1:] for w in words)


def salary(sal):
    s = sal.strip()
    if s.lower().startswith("thỏa thuận"):
        return "lương thỏa thuận"
    return "lương " + s[0].lower() + s[1:]


def fit(parts, tail="", limit=MAX_CHARS - 5):
    """Ghép các ý cho tới khi chạm giới hạn ký tự (giữ video khoảng 45 giây)."""
    out = ""
    for p in parts:
        cand = (out + " " + p).strip()
        if out and len(spoken(cand + " " + tail)) > limit:
            break
        out = cand
    return spoken((out + " " + tail).strip())


PRON = json.loads((ROOT / "assets" / "phat-am.json").read_text(encoding="utf-8"))
VN_ENDINGS = ("c", "ch", "m", "n", "ng", "nh", "p", "t")


def _sub_words(text, table):
    for k in sorted(table, key=len, reverse=True):
        text = re.sub(r"(?<![\w.])" + re.escape(k) + r"(?![\w])", table[k], text, flags=re.I)
    return text


def is_english(word):
    """Đoán từ không đọc được theo tiếng Việt (tên riêng, viết tắt tiếng Anh...)."""
    w = word.strip(".,;:!?()'\"")
    if len(w) < 2 or not w.isalpha():
        return False
    if w.isupper():
        return True  # viết tắt như STEC, TTC
    low = w.lower()
    if re.search(r"[fjwz]", low):
        return True
    if re.match(r"(bl|br|cl|cr|dr|fl|gl|pl|pr|sc|sk|sl|sm|sn|sp|st|sw|tw|wh|wr)", low):
        return True
    plain = not re.search(r"[^a-z]", low)  # không dấu
    if plain and low[-1] not in "aeiouy" and not low.endswith(VN_ENDINGS):
        return True
    return False


def readable(text):
    """Đổi sang cách đọc tiếng Việt; trả về None nếu vẫn còn từ tiếng Anh không đọc được."""
    t = _sub_words(text, PRON["dich"])
    t = spoken(_sub_words(t, PRON["doc"]))
    return None if any(is_english(w) for w in t.split()) else t


def lower_first(s):
    return s[:1].lower() + s[1:]


def job_line(j):
    pos = readable(j["pos"])
    if not pos:
        return None
    sal = j["sal"].strip()
    pay = "lương thỏa thuận" if sal.lower().startswith("thỏa thuận") else "lương " + lower_first(sal).replace("đến", "lên đến")
    if re.match(r"\d", sal):
        pay = "lương từ " + sal
    return f"{pos}. {pay[:1].upper() + pay[1:]}."  # tên công ty đã hiện trên màn hình


def script_basic(d):
    """Lời đọc cho mẫu cũ video/src/BangTin.tsx.
    Câu ngắn, nhiều dấu chấm phẩy để giọng ngắt nhịp tự nhiên; bỏ qua tên tiếng Anh khó đọc."""
    lines = []
    regions = ", ".join(d["regionsLine"][:-1]) + ", và " + d["regionsLine"][-1]
    lines.append(f"Đì sai hai bốn xin chào! Đây là bảng tin tuyển dụng tổng hợp, ngày {d['date'][:5]}. Việc làm mới tại {regions}.")
    st = d["stats"]
    s = f"Hôm nay, có {st[0]['value']} vị trí đang tuyển"
    if len(st) > 1 and st[1]["value"].isdigit():
        s += f", ở {st[1]['value']} {st[1]['label'].splitlines()[0]}"
    if len(st) > 2:
        s += f". Hạn nộp muộn nhất, là ngày {st[2]['value']}"
    lines.append(s + ". Cùng xem ngay nhé!")
    for i, lst in enumerate(d["lists"]):
        head = f"{'Đầu tiên' if i == 0 else 'Tiếp theo'}, {title(lst['name'])}."
        jobs = [x for x in (job_line(j) for j in lst["jobs"]) if x]
        lines.append(fit([head] + jobs, f"Và còn nhiều vị trí khác, trên màn hình.", limit=200))
    if d.get("grid") and d["grid"]["cells"]:
        parts = ["Ở miền Tây."]
        for c in d["grid"]["cells"]:
            pos = next((p for p in (readable(j["pos"]) for j in c["jobs"]) if p), None)
            if pos:
                parts.append(f"{c['province']}, cần {lower_first(pos)}.")
        lines.append(fit(parts, "Cùng nhiều cơ hội khác.", limit=180))
    lines.append(
        f"Muốn ứng tuyển? Hãy nhắn tin cho trang Đì sai hai bốn, hoặc Da lô, số {phone(CONTACT['zalo'])}. "
        "Lưu ý! Nhà tuyển dụng thật, không bao giờ thu phí ứng viên."
    )
    return [_sub_words(spoken(x), PRON["doc"]) for x in lines]


INDUSTRY = [  # giống video/src/derive.ts
    ("xây dựng, kỹ thuật", r"xây dựng|thi công|chỉ huy|kỹ sư|giám sát|hiện trường|qs|mep|cơ điện|kỹ thuật|bảo trì|điện lạnh"),
    ("kế toán, tài chính", r"kế toán|tài chính|kiểm soát|thu hồi nợ|accountant"),
    ("kinh doanh, bán hàng", r"kinh doanh|sales|bán hàng|thị trường|khách hàng|merchandiser|qhkh"),
    ("sản xuất, chất lượng", r"sản xuất|đúc|luyện|quality|chất lượng|xưởng|r&d"),
    ("ngân hàng, bảo hiểm", r"giao dịch viên|ngân hàng|bảo hiểm|giám định"),
    ("vận tải, dịch vụ", r".*"),
]
# Thứ tự trong derive.ts quyết định ngành; ở đây dò theo đúng thứ tự đó
INDUSTRY_ORDER = ["kế toán, tài chính", "xây dựng, kỹ thuật", "kinh doanh, bán hàng", "sản xuất, chất lượng", "ngân hàng, bảo hiểm", "vận tải, dịch vụ"]
NUM_WORDS = "không một hai ba bốn năm sáu bảy tám chín mười".split()


def industry(pos):
    table = dict(INDUSTRY)
    return next(k for k in INDUSTRY_ORDER if re.search(table[k], pos, re.I))


def sal_max(sal):
    nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", sal)]
    return max(nums) if nums else None


def count_word(n):
    return NUM_WORDS[n] if n <= 10 else str(n)


def region_name(name):
    return title(name) if name.isupper() else name


def pay_text(sal):
    s = sal.strip()
    if s.lower().startswith("thỏa thuận"):
        return "lương thỏa thuận"
    if s.lower().startswith("đến"):
        return "lương lên " + s.lower()
    return "lương từ " + s


def hourly(sal):
    """Đọc mức lương việc làm thêm: "17.000–20.000đ/giờ + tip" -> "17 đến 20 nghìn đồng một giờ, cộng tiền tip"."""
    s = sal.strip()
    m = re.match(r"(\d+)\.000\s*(?:đ)?\s*(?:[–-]\s*(\d+)\.000\s*)?đ?\s*/\s*giờ(.*)", s)
    if m:
        out = m.group(1) + (f" đến {m.group(2)}" if m.group(2) else "") + " nghìn đồng một giờ"
        if "tip" in m.group(3):
            out += ", cộng tiền tip"
        return out
    return pay_text(s)


def freelance_lines(d):
    """Lời đọc cho các cảnh việc làm thêm của bản tin tập trung sinh viên (FreelanceScene.tsx): tổng quan, từng nhóm, làm thêm an toàn."""
    fl = d["freelance"]
    groups = fl["groups"]
    lines = []
    counts = [f"{count_word(g.get('total') or len(g['jobs']))} {g.get('say') or g['name'].lower()}" for g in groups]
    what = fl.get("say") or ("việc làm thêm" + (f" tại {fl['place']}" if fl.get("place") else ""))
    s = f"{what[:1].upper() + what[1:]} hôm nay có " + ", ".join(counts[:-1]) + (", và " if len(counts) > 1 else "") + counts[-1] + "."
    if fl.get("payNote"):
        s += " " + fl["payNote"].rstrip(".") + "."
    lines.append(fit([s], "", limit=280))
    for g in groups:
        parts = [g.get("intro") or f"{g['name']}."]
        for j in g["jobs"]:
            pos = readable(j["pos"])
            if not pos:
                continue
            co = readable(re.sub(r"\s*\(.*?\)", "", j["co"]))
            # Lương thỏa thuận thì đọc ghi chú (ca làm, yêu cầu) cho đỡ lặp
            if j["sal"].strip().lower().startswith("thỏa thuận") and j.get("note"):
                extra = readable(re.sub(r"\b(\d{1,2})h\b", r"\1 giờ", j["note"]).replace("–", " đến ")) or "lương thỏa thuận"
                extra = lower_first(extra)
            else:
                extra = hourly(j["sal"])
            parts.append(f"{pos[:1].upper() + pos[1:]}{', ở ' + co if co else ''}, {extra}.")
        lines.append(fit(parts, "", limit=285))
    return lines


SAFE_TIPS = json.loads((Path(__file__).resolve().parent.parent / "video/src/v2/safeTips.json").read_text(encoding="utf-8"))

# Từ khiến TikTok xếp video vào nhóm lừa đảo việc làm hoặc kéo người xem ra ngoài nền tảng
# (tài khoản @timviecso.vn bị cảnh cáo ngày 06/11/2026). Lời đọc có các từ này thì dừng, sửa JSON.
RISKY = re.compile(r"\bphí\b|đặt cọc|chuyển (?:tiền|khoản)|nạp tiền|nhiệm vụ|hoa hồng|lừa đảo|\binbox\b|nhắn tin|"
                   r"\bzalo\b|da lô|kiếm tiền|việc nhẹ|lương cao|tại nhà|\bonline\b|on lai|làm từ xa|\bremote\b", re.I)


def check_risky(lines):
    bad = sorted({m.group(0).lower() for x in lines for m in RISKY.finditer(x)})
    if bad:
        raise SystemExit("Lời đọc có từ dễ bị TikTok gắn vi phạm hoặc bóp tương tác: " + ", ".join(bad) +
                         ". Sửa JSON (bỏ tin hoặc viết lại) rồi chạy lại. Xem ROUTINE.md, mục Nội dung an toàn.")


def check_blocked(data):
    """Dừng nếu JSON bảng tin còn tin của công ty bị chặn (assets/chan-cong-ty.json)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from autopost.chan import blocked
    hits = []
    def walk(x):
        if isinstance(x, dict):
            if x.get("co") or x.get("pos"):
                name = blocked(x.get("co"), x.get("pos"))
                if name:
                    hits.append(f"{x.get('pos')} – {x.get('co')}")
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk({k: v for k, v in data.items() if k != "voice"})
    if hits:
        raise SystemExit("JSON còn tin của công ty bị chặn (assets/chan-cong-ty.json): " + "; ".join(hits) +
                         ". Bỏ các tin đó (thay tin khác cùng nhóm nếu có) rồi chạy lại.")


def safety_line(fl):
    """Lời đọc cảnh mẹo ứng tuyển (FreelanceSafety), đặt sau các khu vực. Luôn dùng safeTips.json."""
    return fit(["Vài mẹo nhỏ khi ứng tuyển nhé!"] + [t["say"] for t in SAFE_TIPS], "", limit=290)


def script(d):
    """Lời đọc cho mẫu video/src/v2/BangTinPro.tsx, đúng thứ tự cảnh:
    mở đầu, nhà tuyển dụng, ngành nghề, top lương, Cần Thơ, miền Tây, khu vực khác, sắp hết hạn, cách ứng tuyển, kết.
    Bản tin tập trung sinh viên (JSON có freelance.groups): mở đầu, tổng quan việc làm thêm, từng nhóm, làm thêm an toàn,
    top lương, Cần Thơ, miền Tây, khu vực khác, cách ứng tuyển, kết.
    Không đọc số điện thoại, không nhắc mã QR (TikTok và các mạng xã hội hay giảm hiển thị video kéo người xem ra ngoài).
    Câu ngắn, có dấu ngắt để giọng lên xuống tự nhiên; tên tiếng Anh khó đọc thì bỏ hoặc dịch."""
    jobs = [dict(j, region=l["name"]) for l in d["lists"] for j in l["jobs"]]
    if d.get("grid"):
        jobs += [dict(j, region=c["province"]) for c in d["grid"]["cells"] for j in c["jobs"]]
    total = len(jobs)
    top = max((sal_max(j["sal"]) or 0) for j in jobs)
    dd, mm, yy = (int(x) for x in d["date"].split("/"))
    fl = d.get("freelance") or {}
    focus = bool(fl.get("groups"))
    lines = []
    # Người dẫn chương trình (Hoài Anh) tự giới thiệu ở cảnh mở đầu, rồi nói số việc toàn thời gian theo từng khu vực
    intro = ("Chào các bạn đến với kênh truyền hình Tìm Việc Số. "
             "Tôi là Hoài Anh. Là CEO và Founder của Design24. "
             f"Đây là Bản tin Tìm Việc Số. Hôm nay, ngày {dd}, tháng {mm}, năm {yy}, bản tin việc làm dành cho các bạn gồm ")
    areas = [(region_name(l["name"]), len(l["jobs"])) for l in d["lists"] if "cần thơ" in l["name"].lower()]
    if d.get("grid"):
        areas.append(("Đồng bằng sông Cửu Long", sum(len(c["jobs"]) for c in d["grid"]["cells"])))
    areas += [(region_name(l["name"]), len(l["jobs"])) for l in d["lists"] if "cần thơ" not in l["name"].lower()]
    areas = [f"{n} tại {name}" for name, n in areas if n]
    by_area = ""
    if len(areas) > 1:
        by_area = ": " + ", ".join(areas[:-1]) + ", và " + areas[-1]
    if focus:
        n = fl.get("total") or sum(g.get("total") or len(g["jobs"]) for g in fl["groups"])
        what = fl.get("say") or ("việc làm thêm" + (f" tại {fl['place']}" if fl.get("place") else ""))
        lines.append(intro + f"{n} {what}, cùng {total} việc làm toàn thời gian{by_area}.")
    elif fl.get("jobs"):
        lines.append(intro + f"{total} vị trí tuyển dụng{by_area}, cùng {count_word(len(fl['jobs'][:6]))} việc làm thêm dành cho sinh viên.")
    else:
        lines.append(intro + f"{total} vị trí tuyển dụng{by_area}. Có vị trí trả lương lên đến {int(top)} triệu đồng một tháng.")
    if focus:
        lines += freelance_lines(d)
    else:
        # Nhà tuyển dụng (tường logo) và số vị trí theo khu vực
        cos = []
        for j in jobs:
            co = readable(re.sub(r"\s*\(.*?\)", "", j["co"]))
            if co and co not in cos:
                cos.append(co)
        parts = []
        if cos:
            parts.append("Nhà tuyển dụng hôm nay có " + ", ".join(cos[:3]) + (", và nhiều đơn vị khác." if len(cos) > 3 else "."))
        ct = [l for l in d["lists"] if "cần thơ" in l["name"].lower()]
        counts = [f"{region_name(l['name'])} có {count_word(len(l['jobs']))} vị trí" for l in ct]
        if d.get("grid"):
            counts.append(f"miền Tây có {count_word(sum(len(c['jobs']) for c in d['grid']['cells']))} vị trí")
        counts += [f"{region_name(l['name'])} có {count_word(len(l['jobs']))} vị trí" for l in d["lists"] if l not in ct]
        parts.append(", ".join(counts) + ".")
        lines.append(fit(parts, "", limit=260))
        # Ngành nghề
        counts = {}
        for j in jobs:
            k = industry(j["pos"])
            counts[k] = counts.get(k, 0) + 1
        ranked = sorted(counts.items(), key=lambda x: -x[1])
        s = f"Ngành tuyển nhiều nhất hôm nay, là {ranked[0][0]}, với {count_word(ranked[0][1])} vị trí."
        if len(ranked) > 1:
            s += f" Tiếp theo là {ranked[1][0]}, với {count_word(ranked[1][1])} vị trí."
        lines.append(s)
    # Top lương (bản tin sinh viên bỏ cảnh này vì trộn nhiều khu vực)
    tops = [] if focus else sorted([j for j in jobs if sal_max(j["sal"])], key=lambda j: -sal_max(j["sal"]))
    readable_tops = [(j, readable(j["pos"])) for j in tops]
    readable_tops = [(j, p) for j, p in readable_tops if p][:3]
    if focus:
        pass
    elif readable_tops:
        j0, p0 = readable_tops[0]
        s = f"Và đây, là top lương cao nhất! Đứng đầu là {lower_first(p0)}, {pay_text(j0['sal'])}."
        rest = [f"{lower_first(p)} ở {region_name(j['region']) if j['region'].isupper() else j['region']}" for j, p in readable_tops[1:]]
        if rest:
            s += " Theo sau là " + ", và ".join(rest) + "."
        lines.append(s)
    else:
        lines.append("Và đây, là những vị trí có mức lương hấp dẫn nhất hôm nay!")
    def region_line(l):
        ranked_jobs = sorted(l["jobs"], key=lambda j: -(sal_max(j["sal"]) or 0))
        star = next((j for j in ranked_jobs if readable(j["pos"])), None)
        others = [readable(j["pos"]) for j in l["jobs"] if j is not star]
        others = [o for o in others if o]
        s = f"Tại {region_name(l['name'])}."
        if focus:
            s = (f"Việc làm toàn thời gian tại {region_name(l['name'])}." if "cần thơ" in l["name"].lower()
                 else f"Cuối cùng, {region_name(l['name'])}.")
        if star:
            co = readable(star["co"])
            s += f" Việc nổi bật là {lower_first(readable(star['pos']))}"
            s += f", ở {co}" if co else ""
            s += f". {pay_text(star['sal'])[:1].upper() + pay_text(star['sal'])[1:]}"
            s += f", hạn nộp ngày {star['dl']}." if star.get("dl") else "."
        tail = f"Ngoài ra, còn {count_word(len(l['jobs']) - 1)} vị trí khác"
        if others:
            tail += ", như " + lower_first(others[0])
        return fit([s], tail + ".", limit=280)
    # Thứ tự khu vực giống video: Cần Thơ, miền Tây, rồi TP.HCM
    can_tho = [l for l in d["lists"] if "cần thơ" in l["name"].lower()]
    for l in can_tho:
        lines.append(region_line(l))
    # Miền Tây
    if d.get("grid") and d["grid"]["cells"]:
        parts = ["Tiếp theo, Đồng bằng sông Cửu Long." if focus else "Về miền Tây."]
        for n, c in enumerate(d["grid"]["cells"]):
            j = next((j for j in c["jobs"] if readable(j["pos"])), None)
            if not j:
                continue
            m = sal_max(j["sal"])
            extra = f", lương tới {int(m)} triệu" if m and n == 0 else ""
            parts.append(f"{c['province']}, đang cần {lower_first(readable(j['pos']))}{extra}.")
        lines.append(fit(parts, "", limit=260))
    for l in d["lists"]:
        if l not in can_tho:
            lines.append(region_line(l))
    # Freelancer / việc làm thêm cho sinh viên (bản tin thường: một cảnh FreelanceScene.tsx, ngay sau các khu vực)
    fl_jobs = (fl.get("jobs") or [])[:6] if not focus else []
    if fl_jobs:
        names = [p for p in (readable(j["pos"]) for j in fl_jobs) if p]
        parts = [f"Mục mới dành cho các bạn sinh viên: Freelancer và việc làm thêm! Có {count_word(len(fl_jobs))} việc"
                 + (", như " + ", ".join(lower_first(x) for x in names[:2]) + (", và " + lower_first(names[2]) if len(names) > 2 else "") if names else "")
                 + "."]
        parts.append("Làm theo giờ hoặc làm từ xa, vừa học vừa có thu nhập, lại tích lũy kinh nghiệm sớm.")
        lines.append(fit(parts, "", limit=280))
    # Sắp hết hạn nộp (giống soonJobs trong DeadlineScene.tsx); bản tin sinh viên bỏ cảnh này cho gọn
    def dl_key(j):
        dd_, mm_ = (int(x) for x in j["dl"].split("/")[:2])
        return mm_ * 100 + dd_
    soon = sorted([j for j in jobs if j.get("dl")], key=dl_key)[:4]
    if soon and not focus:
        parts = ["Đừng bỏ lỡ những vị trí sắp hết hạn nộp!"]
        for j in soon:
            pos, co = readable(j["pos"]), readable(re.sub(r"\s*\(.*?\)", "", j["co"]))
            if pos:
                parts.append(f"Ngày {j['dl']}, {co + ' tuyển ' + lower_first(pos) if co else lower_first(pos)}.")
        lines.append(fit(parts, "", limit=280))
    if focus:
        lines.append(safety_line(fl))
    # Cách ứng tuyển: chọn việc, rồi một trong hai cách (độc lập, không phải các bước nối tiếp)
    lines.append(
        "Ứng tuyển thế nào? Trước hết, chọn việc làm phù hợp, xem kỹ yêu cầu, mức lương, hạn nộp và địa điểm. "
        "Sau đó, liên hệ trực tiếp với nhà tuyển dụng. Hoặc nhanh hơn, truy cập timviecso.vn, "
        "hoặc tải ứng dụng Tìm Việc Số."
    )
    # Kết: ứng dụng đã có trên Android và iOS (chỉ nói ở câu kết, câu hướng dẫn không lặp lại)
    lines.append("Ứng dụng Tìm Việc Số đã có trên Android và iOS. Theo dõi timviecso.vn, để không bỏ lỡ việc làm mới nhé!")
    return [_sub_words(spoken(x), PRON["doc"]) for x in lines]


def caption(line):
    """Chữ hiện trên phụ đề: đổi cách đọc phiên âm về chữ viết gốc (Da lô -> Zalo, số điện thoại...)."""
    for word, spoken_form in sorted(PRON["doc"].items(), key=lambda x: -len(x[1])):
        if word[:1].isupper() or "." in word:
            line = re.sub(re.escape(spoken_form), word, line, flags=re.I)
    line = line.replace(phone(CONTACT["zalo"]), CONTACT["zalo"])
    return line.replace("phan pết", "Fanpage")


def _headers():
    h = {"Content-Type": "application/json"}
    if os.environ.get("VBEE_APP_ID"):
        h["App-Id"] = os.environ["VBEE_APP_ID"]
    if os.environ.get("VBEE_TOKEN"):
        h["Authorization"] = f"Bearer {os.environ['VBEE_TOKEN']}"
    return h


def _download(url, path):
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    path.write_bytes(r.content)


def tts_batch(text, voice, path, speed=1.0):
    """Batch API (mode async): dùng cho giọng clone mà Realtime API chưa hỗ trợ. Hỏi lại kết quả mỗi 2 giây."""
    r = requests.post(API, headers=_headers(), timeout=120, json={
        "text": text, "mode": "async", "voiceCode": voice, "outputFormat": "mp3", "bitrate": 128, "speed": speed,
        "webhookUrl": "https://example.com/vbee-webhook"})
    if not r.ok:
        raise SystemExit(f"Vbee batch lỗi: {r.status_code} {r.text[:300]}")
    rid = r.json().get("requestId") or r.json().get("result", {}).get("requestId")
    for _ in range(90):
        time.sleep(2)
        g = requests.get(f"{API}/requests/{rid}", headers=_headers(), timeout=60)
        if not g.ok:
            continue
        body = g.json()
        body = body.get("result", body)
        if body.get("status") == "COMPLETED" and body.get("audioLink"):
            _download(body["audioLink"], path)
            return
        if body.get("status") == "FAILED":
            raise SystemExit(f"Vbee batch thất bại: {json.dumps(body, ensure_ascii=False)[:300]}")
    raise SystemExit(f"Vbee batch quá thời gian chờ (request {rid})")


def tts_legacy(text, voice, path, speed=1.0):
    """API cũ trên vbee.vn (cần Network secret cho host vbee.vn và biến VBEE_APP_ID hoặc header App-Id)."""
    body = {"app_id": os.environ.get("VBEE_APP_ID", ""), "response_type": "indirect", "callback_url": "https://example.com/vbee-webhook",
            "input_text": text, "voice_code": voice, "audio_type": "mp3", "bitrate": 128, "speed_rate": round(speed, 1)}
    r = requests.post(LEGACY_API, headers=_headers(), timeout=120, json=body)
    if not r.ok or r.json().get("status") != 1:
        raise SystemExit(f"Vbee (API cũ) lỗi: {r.status_code} {r.text[:300]}")
    rid = r.json()["result"]["request_id"]
    for _ in range(90):
        time.sleep(2)
        g = requests.get(f"{LEGACY_API}/{rid}", headers=_headers(), timeout=60)
        if not g.ok:
            continue
        res = g.json().get("result", {})
        if res.get("status") == "SUCCESS" and res.get("audio_link"):
            _download(res["audio_link"], path)
            return
        if res.get("status") == "FAILURE":
            raise SystemExit(f"Vbee (API cũ) thất bại: {json.dumps(res, ensure_ascii=False)[:300]}")
    raise SystemExit(f"Vbee (API cũ) quá thời gian chờ (request {rid})")


def tts(text, voice, path, speed=1.0):
    """Câu dài quá giới hạn của Vbee (câu mở đầu có người dẫn tự giới thiệu): tách theo dấu chấm thành nhiều đoạn
    dưới MAX_CHARS, đọc từng đoạn rồi nối lại thành một file."""
    if len(text) <= MAX_CHARS - 5:
        return tts_one(text, voice, path, speed)
    chunks, cur = [], ""
    for sent in re.split(r"(?<=[.!?])\s+", text):
        if cur and len(cur) + 1 + len(sent) > MAX_CHARS - 5:
            chunks.append(cur)
            cur = sent
        else:
            cur = f"{cur} {sent}".strip()
    chunks.append(cur)
    parts = []
    for i, c in enumerate(chunks):
        part = path.with_name(f"{path.stem}.part{i}{path.suffix}")
        tts_one(c, voice, part, speed)
        parts.append(part)
    inputs = sum((["-i", str(p)] for p in parts), [])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex",
                    "".join(f"[{i}:a]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1",
                    "-c:a", "libmp3lame", "-b:a", "128k", str(path)], check=True)
    for p in parts:
        p.unlink()


def tts_one(text, voice, path, speed=1.0):
    """Thử Realtime API; giọng nào Realtime báo không có (thường là giọng clone) thì chuyển sang Batch, rồi API cũ."""
    last = None
    for attempt in range(1, 4):
        try:
            r = requests.post(API, headers=_headers(), timeout=120, json={
                "text": text, "mode": "sync", "voiceCode": voice, "outputFormat": "mp3", "bitrate": 128, "speed": speed})
        except requests.RequestException as exc:
            last = str(exc)
        else:
            if r.ok and not r.headers.get("content-type", "").startswith("application/json"):
                path.write_bytes(r.content)
                return
            last = f"{r.status_code} {r.text[:300]}"
            if r.status_code == 400 and "voice" in r.text.lower():
                break
            if r.status_code < 500 and r.status_code != 429:
                raise SystemExit(f"Vbee lỗi: {last}")
        time.sleep(2 ** attempt)
    errors = [f"realtime: {last}"]
    for fn in (tts_batch, tts_legacy):
        try:
            fn(text, voice, path, speed)
            return
        except (SystemExit, requests.RequestException) as exc:
            errors.append(f"{fn.__name__}: {exc}")
    raise SystemExit("Vbee lỗi với mọi API: " + " | ".join(errors))


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def list_voices(ownership=None):
    out, cursor = [], None
    while True:
        params = {"limit": 100}
        if ownership:
            params["voice_ownership"] = ownership
        if cursor:
            params["cursor"] = cursor
        r = requests.get(VOICES_API, headers=_headers(), params=params, timeout=60)
        r.raise_for_status()
        res = r.json()["result"]
        out += res["voices"]
        cursor = res.get("pagination", {}).get("next_cursor")
        if not res.get("pagination", {}).get("has_next_page") or not cursor:
            return out


def voices():
    for own in ("PERSONAL", None):
        for v in list_voices(own):
            print(f"{own or 'ALL'}\t{v['code']}\t{v['name']}\t{v.get('gender')}")


def resolve_voice(voice):
    """Nhận mã giọng hoặc tên giọng (vd. giọng clone "Nguyễn Hoài Anh") và trả về mã giọng."""
    if "_" in voice or "-" in voice:
        return voice
    for own in ("PERSONAL", None):
        for v in list_voices(own):
            if v["name"].strip().lower() == voice.strip().lower() or voice.lower() in v["name"].lower():
                return v["code"]
    raise SystemExit(f"Không tìm thấy giọng '{voice}' trong Vbee")


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "voices":
        voices()
        return 0
    p = argparse.ArgumentParser(prog="render/voice.py")
    p.add_argument("json")
    p.add_argument("--out", help="ghi JSON bảng tin kèm trường voice")
    p.add_argument("--voice", default=os.environ.get("VBEE_VOICE", DEFAULT_VOICE))
    p.add_argument("--speed", type=float, default=float(os.environ.get("VBEE_SPEED", DEFAULT_SPEED)))
    p.add_argument("--style", choices=["pro", "basic"], default="pro", help="pro: mẫu BangTinPro; basic: mẫu cũ")
    p.add_argument("--dry-run", action="store_true", help="chỉ in lời đọc, không gọi Vbee")
    a = p.parse_args(argv)
    data = json.loads(Path(a.json).read_text(encoding="utf-8"))
    check_blocked(data)
    lines = script(data) if a.style == "pro" else script_basic(data)
    if a.style == "pro":
        check_risky(lines)
    if a.dry_run:
        for i, line in enumerate(lines):
            print(f"[{i}] ({len(line)} ký tự) {line}")
            print(f"     phụ đề: {caption(line)}")
        return 0
    voice = resolve_voice(a.voice)
    slug = time.strftime("%Y%m%d-%H%M%S")
    folder = PUBLIC / "voice" / slug
    folder.mkdir(parents=True, exist_ok=True)
    data["voice"] = []
    for i, line in enumerate(lines):
        f = folder / f"{i}.mp3"
        # Câu mở đầu đọc liền (dài quá thì tts tách theo câu): tách "Xin chào bạn!" ra đọc riêng thì giọng clone lên giọng
        # ở cuối câu cảm thán, chữ "chào" nghe thành "chao". Đọc liền thì "chào" xuống giọng đúng dấu huyền
        # và giọng vẫn tự nghỉ khoảng 0,27 giây sau "bạn,".
        tts(line, voice, f, a.speed)
        data["voice"].append({"src": f"voice/{slug}/{i}.mp3", "dur": round(duration(f), 2), "text": caption(line), "say": line})
    Path(a.out).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
