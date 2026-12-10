"""Đăng tin từ vieclamcantho.com.vn lên timviecso.vn (bổ sung cho CareerViet, nhất là Cần Thơ).

vieclamcantho.com.vn là trang tuyển dụng địa phương có nhiều tin Thực tập, Bán thời gian ở Cần Thơ
mà CareerViet ít có. Danh sách lấy theo loại hình (type=1 toàn thời gian, 2 bán thời gian, 3 thực tập),
mỗi tin được mở trang chi tiết để lấy mô tả, yêu cầu, quyền lợi, địa chỉ, hạn nộp.

Lọc như autopost.careerviet: còn hạn, có tên công ty, không thu phí, không phải việc online, tại nhà,
bảo hiểm, tài chính, bất động sản, đa cấp, cộng tác viên ăn hoa hồng, xuất khẩu lao động, du học;
nơi làm việc đầu tiên ở Cần Thơ, ĐBSCL hoặc TP.HCM; chưa có trên trang (so công ty + tiêu đề).

Ví dụ:
  python3 -m autopost.vieclamcantho --dry-run
  python3 -m autopost.vieclamcantho --region "TP Cần Thơ" --type "Thực tập" --max 10
  python3 -m autopost.vieclamcantho --region "TP Cần Thơ" --type "Toàn thời gian" --max 15 --pages 5
"""

import argparse
import html
import json
import re
import sys
from datetime import date

import requests

from autopost import timviecso
from autopost.careerviet import FULL_TIME, INTERN, PART_TIME, RISKY, SCAM, BIASED, kind_of
from autopost.chan import blocked

SITE = "https://vieclamcantho.com.vn"
LIST = SITE + "/viec-lam?ts=1&type={type}&page={page}"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
TIMEOUT = 40
TYPES = {FULL_TIME: 1, PART_TIME: 2, INTERN: 3}
MEKONG = ["An Giang", "Bạc Liêu", "Bến Tre", "Cà Mau", "Đồng Tháp", "Hậu Giang", "Kiên Giang", "Sóc Trăng",
          "Tiền Giang", "Trà Vinh", "Vĩnh Long", "Long An", "Đồng Bằng Sông Cửu Long"]
# Ngoài bộ lọc của CareerViet: cộng tác viên ăn hoa hồng, xuất khẩu lao động, du học.
EXTRA = re.compile(r"cộng tác viên|\bctv\b|xklđ|xuất khẩu lao động|du học|nhật bản|hàn quốc|đài loan|"
                   r"tài chính|thu hồi nợ|tín chấp|\bbhnt\b|prudential|telesale|qua điện thoại", re.I)
# Tin gắn nhãn thực tập, bán thời gian nhưng thật ra là vị trí quản lý thì bỏ.
MANAGER = re.compile(r"trưởng phòng|giám đốc|quản lý|trưởng bộ phận|\bmanager\b", re.I)
STUDENT_HINT = re.compile(r"thực tập|sinh viên|intern|trainee|mới tốt nghiệp|mới ra trường", re.I)


def _get(url):
    r = requests.get(url, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    return r.text


def listing(kind, pages):
    """[(link, khu vực)] của các tin trong mục loại hình."""
    out = []
    for page in range(1, pages + 1):
        t = re.sub(r"\s+", " ", _get(LIST.format(type=TYPES[kind], page=page)))
        found = 0
        for blk in t.split('class="list-group-item')[1:]:
            m = re.search(r'href="(https://vieclamcantho.com.vn/[^"]+)" class="fw-600', blk)
            if not m:
                continue
            found += 1
            area = re.search(r'Khu vực: ([^"]+)"', blk)
            out.append((m[1], html.unescape(area[1]) if area else ""))
        if not found:
            break
    return out


def region_of(area):
    first = (area.split(",")[0] if area else "").strip()
    if first == "Cần Thơ":
        return "TP Cần Thơ"
    if first in MEKONG:
        return "Đồng bằng sông Cửu Long"
    if first == "Hồ Chí Minh":
        return "TP HCM"
    return None


def _text(raw):
    raw = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S)
    raw = re.sub(r"<br\s*/?>|</p>|</li>|</div>", "\n", raw)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", raw))
    return [ln.strip() for ln in t.splitlines() if ln.strip()]


def _after(lines, label, stop):
    """Các dòng sau nhãn label cho tới nhãn kết thúc đầu tiên trong stop."""
    try:
        i = lines.index(label)
    except ValueError:
        return []
    out = []
    for ln in lines[i + 1:]:
        if ln in stop:
            break
        out.append(ln)
    return out


def _one(lines, label):
    v = _after(lines, label, set())
    return v[0] if v else ""


SECTIONS = {"Mô tả công việc", "Yêu cầu ứng viên", "Quyền lợi", "Quyền lợi bổ sung", "Cách thức ứng tuyển",
            "Hạn ứng tuyển:", "Thông tin chung", "Việc làm liên quan"}


def parse(link):
    """Đọc trang chi tiết; trả về (tin dạng timviecso, lý do loại)."""
    raw = _get(link)
    lines = _text(raw)
    start = next((i for i, ln in enumerate(lines) if ln == "Chi tiết tin tuyển dụng"), None)
    if start is None:
        return None, "không đọc được trang tin"
    title_m = re.search(r'<h1[^>]*class="job-title"[^>]*>(.*?)</h1>', raw, re.S)
    title = html.unescape(re.sub(r"<[^>]+>|\s+", " ", title_m[1])).strip() if title_m else ""
    head = lines[:start]
    salary = _one(head, "Mức lương") or "Thỏa thuận"
    dl = re.search(r"(\d{2})/(\d{2})/(\d{4})", " ".join(_after(head, "Hạn ứng tuyển:", {"Cập nhật:"})))
    deadline = f"{dl[3]}-{dl[2]}-{dl[1]}" if dl else ""
    body = lines[start:]
    desc = _after(body, "Mô tả công việc", SECTIONS)
    req = _after(body, "Yêu cầu ứng viên", SECTIONS)
    ben = _after(body, "Quyền lợi", SECTIONS) + _after(body, "Quyền lợi bổ sung", SECTIONS)
    addr = next((ln.split(":", 1)[1].strip() for ln in body if ln.startswith("Địa chỉ nộp:")), "")
    rel = _after(body, "Việc làm liên quan", {"Qui mô:"})
    company = rel[0] if rel else ""
    industry = _one(body, "Lĩnh vực:")
    info = _after(body, "Thông tin chung", {"Danh mục Nghề liên quan"})
    def field(name):
        return info[info.index(name) + 1] if name in info and info.index(name) + 1 < len(info) else ""
    loai = field("Loại hình làm việc")
    qty = re.search(r"\d+", field("Số lượng tuyển"))
    area = ", ".join(_after(info, "Địa điểm làm việc", {"Danh mục Nghề liên quan"}))
    logo = re.search(r'property="og:image"[^>]*content="([^"]+)"', raw)

    if not title or not company or re.fullmatch(r"ẩn danh|bảo mật|giấu tên", company, re.I):
        return None, "không có tên công ty"
    if blocked(company, title):
        return None, "công ty trong danh sách chặn"
    if not deadline or deadline < date.today().isoformat():
        return None, f"hết hạn ({deadline})"
    if SCAM.search(" ".join(desc + req + ben)):
        return None, "có dấu hiệu thu phí"
    if RISKY.search(title) or RISKY.search(company) or EXTRA.search(title) or EXTRA.search(company):
        return None, "việc online, tài chính, bảo hiểm, CTV, XKLĐ hoặc du học"
    region = region_of(area)
    if not region:
        return None, f"ngoài khu vực ({area})"
    lt = timviecso._key(loai)
    if "thuc tap" in lt or re.search(r"thực tập|intern|trainee", title, re.I):
        kind = INTERN
    elif "ban thoi gian" in lt or "thoi vu" in lt or "part" in lt:
        kind = PART_TIME
    else:
        kind = FULL_TIME
    if kind != FULL_TIME and MANAGER.search(title):
        return None, f"vị trí quản lý gắn nhãn {kind}"
    if kind == INTERN and not STUDENT_HINT.search(" ".join([title] + req + desc)):
        return None, "gắn nhãn thực tập nhưng tin không dành cho sinh viên"
    clean = lambda xs: [x for x in xs if not BIASED.search(x)]  # noqa: E731
    return {
        "title": title[:150],
        "originalTitle": title,
        "location": region,
        "employer": {"name": company, "logo": logo[1] if logo else "", "industry": industry},
        "salary": salary,
        "deadline": deadline,
        "workType": kind,
        "workingTime": "Chưa cập nhật",
        "experience": _one(head, "Kinh nghiệm chuyên môn") or "Chưa cập nhật",
        "education": field("Bằng cấp") or "Chưa cập nhật",
        "quantity": int(qty[0]) if qty else 1,
        "address": addr or area,
        "description": (clean(desc) or ["Trao đổi khi phỏng vấn"])
                       + ["Ứng tuyển: nộp đơn trực tiếp tại link tin gốc. Không mất phí."],
        "requirements": clean(req) or ["Chưa cập nhật"],
        "benefits": clean(ben),
        "source": link,
    }, None


def run(region=None, kind=None, max_posts=10, pages=3, dry_run=False):
    posted = timviecso.list_jobs()
    on_site = {ln.split("Nguồn:", 1)[1].strip() for j in posted for ln in j.get("description") or []
               if ln.startswith("Nguồn:")}
    results, skipped = [], []
    for k in ([kind] if kind else [INTERN, PART_TIME, FULL_TIME]):
        n = 0
        for link, area in listing(k, pages):
            if n >= max_posts:
                break
            if link in on_site or (region and region_of(area) != region):
                continue
            on_site.add(link)
            try:
                job, why = parse(link)
            except requests.RequestException as exc:
                job, why = None, f"lỗi đọc tin: {exc}"
            if job and kind and job["workType"] != kind:
                job, why = None, f"loại hình thật là {job['workType']}"
            if not job:
                skipped.append({"link": link, "ly_do": why})
                continue
            res = timviecso.post_jobs([job], dry_run=dry_run)[0]
            res.pop("payload", None)
            results.append({**res, "khu_vuc": job["location"], "loai_hinh": job["workType"],
                            "cong_ty": job["employer"]["name"], "han": job["deadline"], "nguon": link})
            if res["status"] in ("da_dang", "thu"):
                n += 1
    after = timviecso.list_jobs() if not dry_run else posted
    cols = {}
    for j in after:
        key = f"{j.get('location')} | {kind_of(j)}"
        cols[key] = cols.get(key, 0) + 1
    return {"ket_qua": results, "bo_qua": skipped, "tren_trang": dict(sorted(cols.items()))}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--region", choices=["TP Cần Thơ", "Đồng bằng sông Cửu Long", "TP HCM"])
    p.add_argument("--type", choices=[INTERN, PART_TIME, FULL_TIME], dest="kind")
    p.add_argument("--max", type=int, default=10, help="Số tin đăng tối đa mỗi loại hình")
    p.add_argument("--pages", type=int, default=3, help="Số trang danh sách đọc mỗi loại hình")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    out = run(a.region, a.kind, a.max, a.pages, a.dry_run)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
