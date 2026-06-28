# 🏍️ Tire Scraper — Shopee & Lazada

ดึงข้อมูลยางมอเตอร์ไซค์จาก Shopee และ Lazada วิเคราะห์ Market Share แต่ละแบรนด์

---

## 🚀 วิธีใช้งานบน GitHub Codespaces

### ขั้นตอนที่ 1 — เปิด Codespace
1. กดปุ่ม **`<> Code`** → แท็บ **`Codespaces`**
2. กด **`Create codespace on main`**

### ขั้นตอนที่ 2 — ติดตั้ง
```bash
pip install -r requirements.txt
```

### ขั้นตอนที่ 3 — รัน
```bash
python scraper.py
```

### ขั้นตอนที่ 4 — ดาวน์โหลด Excel
คลิกขวาที่ `tire_sales.xlsx` → **Download**

---

## ⏱️ เวลารัน
ประมาณ **3-5 นาที** (8 แบรนด์ × 2 platform × 3 หน้า)

---

## 📁 Excel ที่ได้ (4 Sheets)

| Sheet | รายละเอียด |
|---|---|
| ข้อมูลทั้งหมด | รายการสินค้าทุกชิ้น |
| สรุปรายแบรนด์ | ยอดขาย, ราคาเฉลี่ย แยก platform |
| Market Share % | แชร์ตลาด % แต่ละแบรนด์ |
| Top 20 ขายดี | สินค้าขายดีที่สุด 20 อันดับ |

---

## ⚙️ ปรับแต่ง

เปิด `scraper.py` แก้ส่วน CONFIG:

```python
# เพิ่ม/ลดแบรนด์
BRANDS = ["Bridgestone", "IRC", "Deestone", ...]

# จำนวนหน้า (มากขึ้น = ข้อมูลเยอะขึ้น แต่ช้าลง)
SHOPEE_PAGES = 3
LAZADA_PAGES = 3
```
