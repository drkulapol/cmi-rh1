#!/usr/bin/env python3
"""แปลงไฟล์ HTML ดิบที่เครื่องในไทยดึงจาก cmi.moph.go.th (cmi_raw_html_<ปีงบ>.json.gz)
ให้เป็น cmi_raw_<ปีงบ>.json โครงสร้างเดียวกับที่ fetch_cmi.py สร้าง

ใช้เพราะเว็บ CMI ไม่รับการเชื่อมต่อจากเซิร์ฟเวอร์ GitHub (ต่างประเทศ) ตั้งแต่ 30 พ.ย. 2569
เครื่องในโรงพยาบาลจึงดึง HTML (cmi-updater/update.ps1) แล้วอัปโหลดเป็นไฟล์แนบของ release "cmi-raw"

ใช้: python scripts/html_to_raw.py cmi_raw_html_2570.json.gz /tmp/cmi/cmi_raw_2570.json --min-ok 1
"""
import argparse, gzip, json, os, sys

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_cmi import CODES, SPCL_EPS, parse_tables  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--min-ok", type=int, default=95)
    a = ap.parse_args()
    with gzip.open(a.src, "rt", encoding="utf-8-sig") as f:
        R = json.load(f)

    C = {"year": str(R["year"]), "hosp": {}, "codes": CODES, "macro": {}, "spcl": {}, "region": {}, "err": [],
         "fetched_at": R.get("fetched_at")}
    for chw, h in (R.get("hosplist") or {}).items():
        for o in BeautifulSoup(f"<select>{h or ''}</select>", "lxml").find_all("option"):
            if o.get("value"):
                C["hosp"][o["value"]] = {"name": o.get_text(strip=True), "chw": chw}
    for k, h in (R.get("macro") or {}).items():
        C["macro"][k] = parse_tables(h)
    for ep, h in (R.get("region") or {}).items():
        C["region"][ep] = parse_tables(h)
    spcl = R.get("spcl") or {}
    for hc in CODES:
        o = {}
        for ep in SPCL_EPS:
            o[ep] = parse_tables((spcl.get(hc) or {}).get(ep))
            if o[ep] is None:
                C["err"].append(f"{hc}:{ep}")
        C["spcl"][hc] = o

    ok = [h for h, v in C["spcl"].items() if v.get("ipd_percentage")]
    print(f"ปีงบ {int(C['year']) + 543}: ได้ข้อมูล {len(ok)}/{len(CODES)} รพ. (ดึงเมื่อ {C['fetched_at']}); error: {C['err']}")
    if len(ok) < a.min_ok:
        print("ข้อมูลไม่ครบตามเกณฑ์ — ไม่เขียนไฟล์", file=sys.stderr)
        sys.exit(2)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(C, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
