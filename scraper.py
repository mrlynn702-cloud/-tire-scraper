"""
ดึงข้อมูลยางมอเตอร์ไซค์จาก Shopee และ Lazada
ข้อมูลที่ได้: ชื่อสินค้า, แบรนด์, ราคา, ยอดขาย, ชื่อร้าน, platform

ติดตั้ง: pip install -r requirements.txt
รัน:     python scraper.py
"""

import time
import json
import re
import random
import requests
import pandas as pd
from datetime import datetime

# ==========================================
# ⚙️ CONFIG
# ==========================================

BRANDS = [
    "Bridgestone", "IRC", "Deestone",
    "Maxxis", "Dunlop", "Michelin",
    "FKR", "Vee Rubber",
]

SHOPEE_PAGES   = 3    # จำนวนหน้าต่อ keyword (1 หน้า = 60 สินค้า)
LAZADA_PAGES   = 3    # จำนวนหน้าต่อ keyword (1 หน้า = 40 สินค้า)
DELAY_MIN      = 1.5  # หน่วงเวลา min (วินาที)
DELAY_MAX      = 3.0  # หน่วงเวลา max (วินาที)
OUTPUT_FILE    = "tire_sales.xlsx"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "th-TH,th;q=0.9,en;q=0.8",
}

# ==========================================


def delay():
    time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))


# ── Shopee ──────────────────────────────────────────────────────────

def scrape_shopee(brand: str) -> list[dict]:
    """ดึงข้อมูลจาก Shopee Search API"""
    keyword = f"{brand} ยางมอเตอร์ไซค์"
    results = []

    print(f"  🛒 Shopee: ค้นหา '{keyword}'")

    for page in range(SHOPEE_PAGES):
        newest = page * 60
        url = (
            "https://shopee.co.th/api/v4/search/search_items"
            f"?by=relevancy&keyword={requests.utils.quote(keyword)}"
            f"&limit=60&newest={newest}&order=desc&page_type=search"
            f"&scenario=PAGE_GLOBAL_SEARCH&version=2"
        )

        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            data = resp.json()

            items = data.get("items", [])
            if not items:
                break

            for item in items:
                info = item.get("item_basic", {})
                name  = info.get("name", "")
                price = info.get("price", 0) / 100000   # Shopee หน่วยเป็น 1/100000
                sold  = info.get("historical_sold", 0)
                shop  = info.get("shop_name", "")
                item_id = info.get("itemid", "")
                shop_id = info.get("shopid", "")
                link  = f"https://shopee.co.th/product/{shop_id}/{item_id}"

                # กรองเฉพาะที่เกี่ยวกับยางมอเตอร์ไซค์
                if not any(kw in name.lower() for kw in ["ยาง", "tire", "tyre"]):
                    continue

                results.append({
                    "platform":  "Shopee",
                    "brand":     brand,
                    "name":      name,
                    "price":     round(price, 2),
                    "sold":      sold,
                    "shop":      shop,
                    "link":      link,
                })

            print(f"    หน้า {page+1}: ได้ {len(items)} รายการ")
            delay()

        except Exception as e:
            print(f"    ❌ Error หน้า {page+1}: {e}")
            delay()

    return results


# ── Lazada ──────────────────────────────────────────────────────────

def scrape_lazada(brand: str) -> list[dict]:
    """ดึงข้อมูลจาก Lazada Search"""
    keyword = f"{brand} ยางมอเตอร์ไซค์"
    results = []

    print(f"  🛍️  Lazada: ค้นหา '{keyword}'")

    for page in range(LAZADA_PAGES):
        url = (
            "https://www.lazada.co.th/tag/motorcycle-tyres/"
            f"?q={requests.utils.quote(keyword)}"
            f"&page={page+1}&sort=popularity"
        )

        # Lazada API endpoint
        api_url = (
            "https://www.lazada.co.th/catalog/"
            f"?ajax=true&isFirstRequest=true"
            f"&page={page+1}&q={requests.utils.quote(keyword)}"
            f"&sort=popularity"
        )

        try:
            resp = requests.get(api_url, headers={
                **HEADERS,
                "Referer": "https://www.lazada.co.th/",
                "X-Requested-With": "XMLHttpRequest",
            }, timeout=15)

            data = resp.json()
            items = (
                data.get("mods", {})
                    .get("listItems", [])
            )

            if not items:
                break

            for item in items:
                name     = item.get("name", "")
                price    = item.get("price", "0")
                sold_str = item.get("itemSoldCntShow", "0")
                shop     = item.get("sellerName", "")
                link     = "https:" + item.get("itemUrl", "")

                # แปลงราคา
                try:
                    price_num = float(str(price).replace(",", ""))
                except:
                    price_num = 0

                # แปลงยอดขาย เช่น "1K+" → 1000
                sold_num = parse_sold(sold_str)

                # กรองเฉพาะยาง
                if not any(kw in name.lower() for kw in ["ยาง", "tire", "tyre"]):
                    continue

                results.append({
                    "platform": "Lazada",
                    "brand":    brand,
                    "name":     name,
                    "price":    price_num,
                    "sold":     sold_num,
                    "shop":     shop,
                    "link":     link,
                })

            print(f"    หน้า {page+1}: ได้ {len(items)} รายการ")
            delay()

        except Exception as e:
            print(f"    ❌ Error หน้า {page+1}: {e}")
            delay()

    return results


def parse_sold(sold_str: str) -> int:
    """แปลง '1K+', '2.5K' → ตัวเลข"""
    if not sold_str:
        return 0
    sold_str = str(sold_str).replace("+", "").strip()
    try:
        if "K" in sold_str.upper():
            return int(float(sold_str.upper().replace("K", "")) * 1000)
        return int(float(sold_str.replace(",", "")))
    except:
        return 0


# ── Export ──────────────────────────────────────────────────────────

def export_excel(all_results: list[dict]):
    df = pd.DataFrame(all_results)

    if df.empty:
        print("❌ ไม่มีข้อมูล")
        return

    # ── Sheet 1: ข้อมูลดิบทั้งหมด
    df_all = df.copy()

    # ── Sheet 2: สรุปยอดขายรายแบรนด์ รายแพลตฟอร์ม
    df_summary = (
        df.groupby(["platform", "brand"])
        .agg(
            จำนวนสินค้า=("name",  "count"),
            ยอดขายรวม  =("sold",  "sum"),
            ราคาเฉลี่ย =("price", "mean"),
            ราคาต่ำสุด =("price", "min"),
            ราคาสูงสุด =("price", "max"),
        )
        .round(2)
        .reset_index()
        .sort_values(["platform", "ยอดขายรวม"], ascending=[True, False])
    )

    # ── Sheet 3: Market Share % แยก platform
    share_rows = []
    for platform, grp in df.groupby("platform"):
        total_sold = grp["sold"].sum()
        for brand, b_grp in grp.groupby("brand"):
            brand_sold = b_grp["sold"].sum()
            share = round(brand_sold / total_sold * 100, 1) if total_sold > 0 else 0
            share_rows.append({
                "platform": platform,
                "brand":    brand,
                "ยอดขายรวม": brand_sold,
                "share_%":  share,
            })

    df_share = (
        pd.DataFrame(share_rows)
        .sort_values(["platform", "share_%"], ascending=[True, False])
    )

    # ── Sheet 4: Top 20 สินค้าขายดี
    df_top = (
        df.sort_values("sold", ascending=False)
        .head(20)
        [["platform", "brand", "name", "sold", "price", "shop", "link"]]
    )

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        df_all.to_excel(    writer, sheet_name="ข้อมูลทั้งหมด",    index=False)
        df_summary.to_excel(writer, sheet_name="สรุปรายแบรนด์",    index=False)
        df_share.to_excel(  writer, sheet_name="Market Share %",   index=False)
        df_top.to_excel(    writer, sheet_name="Top 20 ขายดี",     index=False)

    print(f"\n✅ บันทึกแล้ว → {OUTPUT_FILE}")
    print(f"   รวม {len(df):,} รายการ จาก {df['platform'].nunique()} platform")
    print("\n📊 Market Share โดยรวม:")
    print(df_share.to_string(index=False))


# ── Main ────────────────────────────────────────────────────────────

def main():
    print("=" * 55)
    print("  🏍️  Scraper ยางมอเตอร์ไซค์ — Shopee & Lazada")
    print("=" * 55)
    print(f"  แบรนด์  : {', '.join(BRANDS)}")
    print(f"  เวลาโดยประมาณ: {len(BRANDS) * (SHOPEE_PAGES + LAZADA_PAGES) * 2} - {len(BRANDS) * (SHOPEE_PAGES + LAZADA_PAGES) * 3} วินาที")
    print("=" * 55 + "\n")

    all_results = []

    for brand in BRANDS:
        print(f"\n🔍 แบรนด์: {brand}")
        print("-" * 40)

        # Shopee
        shopee_data = scrape_shopee(brand)
        all_results.extend(shopee_data)
        print(f"  ✅ Shopee: {len(shopee_data)} รายการ")

        # Lazada
        lazada_data = scrape_lazada(brand)
        all_results.extend(lazada_data)
        print(f"  ✅ Lazada: {len(lazada_data)} รายการ")

    print(f"\n{'='*55}")
    print(f"  รวมทั้งหมด: {len(all_results):,} รายการ")

    export_excel(all_results)


if __name__ == "__main__":
    main()
