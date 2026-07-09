# 📋 รายงานวิเคราะห์โครงสร้าง + Refactor Plan
## สำหรับ: `สมุทรสาคร.exe` (PyInstaller bundle ของ Python scraper)

---

## 1. โครงสร้างปัจจุบัน (The Autopsy)

### 🔴 การวินิจฉัยหลัก: **"Procedural Monolith Script"**

ทั้งโปรแกรมคือ **code object ตัวเดียวใน module scope** — ไม่มีแม้แต่ `def` หรือ `class` เดียว

```
[ไฟล์ .py ต้นฉบับ ~120-150 บรรทัด ทั้งหมดอยู่ในระดับ module]
├─ imports (8 ตัว)
├─ Chrome setup (options + driver)        ← logic ผสมกับ config
├─ driver.get(main_url) + sleep(8)        ← network + timing พังผสม
├─ ลูปหา detail_links                     ← scraping logic
├─ ลูปใหญ่ for link in detail_links:      ← 200+ บรรทัด logic ย่อย
│   ├─ driver.get(link) + sleep(5)
│   ├─ try:
│   │   ├─ find_element × 7 ฟิลด์หลัก
│   │   ├─ click accordion
│   │   ├─ find_element × 5 ประเภทอสังหา
│   │   └─ all_data.append(row_data)
│   └─ except Exception as e: print(...)
├─ pd.DataFrame(all_data) + to_excel      ← data layer ผสมกับ UI
└─ driver.quit()
```

### 🩹 บัดทั้ง 7 จุด (Root Causes ของความเละ)

| # | ปัญหา | ตำแหน่ง | ผลกระทบ |
|---|---|---|---|
| 1 | **ไม่มี abstraction** — ทุกอย่างใน module scope | ทั้งไฟล์ | ทดสอบไม่ได้, reuse ไม่ได้ |
| 2 | **Hardcoded config** (URL, XPath, sleep, output name) | กระจายทั่ว | เปลี่ยนจังหวัด = แก้โค้ด + build exe ใหม่ |
| 3 | **จังหวัดฝังในชื่อไฟล์ + ชื่อ exe** | `output_name` | ต้อง clone โค้ดต่อจังหวัด! |
| 4 | **`execute_script('arguments.click()')` ผิด** | บรรทัด click accordion | ลืมส่ง element argument → click ไม่ทำงานจริง |
| 5 | **`except Exception` กลืนทุกอย่าง** | ในลูป | หน้าที่พังจะถูกข้ามแบบเงียบ ไม่มี retry/log |
| 6 | **`time.sleep()` ตายตัว** | หลายจุด | ช้าเกินไปหรือเร็วเกินไป ไม่ adaptive |
| 7 | **ไม่มี logging/resume/checkpoint** | ทั้งไฟล์ | ดึงครึ่งทางพัง = เริ่มใหม่หมด |

---

## 2. Refactor Target Architecture (Service Layer Split)

แยกเป็น 5 layer ตาม Single Responsibility:

```
project/
├── config.py              ← Layer 0: Config (จังหวัด, URL, XPath, timing)
├── services/
│   ├── browser_service.py    ← Layer 1: Chrome lifecycle
│   ├── scraper_service.py    ← Layer 2: ดึงหน้าเว็บ + field extraction
│   ├── parser_service.py     ← Layer 3: XPath → structured data
│   └── export_service.py     ← Layer 4: DataFrame + Excel/CSV
├── models/
│   └── property.py           ← dataclass ของรายการที่ดิน
├── repositories/
│   └── checkpoint_repo.py    ← resume/checkpoint (JSON/SQLite)
├── main.py                   ← Orchestrator (แทนที่ monolith)
└── provinces/                ← config แยกต่อจังหวัด (YAML/JSON)
    ├── samut_sakhon.yaml
    ├── bangkok.yaml
    └── ...
```

### ภาระงานแต่ละ Service:

| Service | หน้าที่ | ขนาดโค้ดเป้าหมาย |
|---|---|---|
| `BrowserService` | เปิด/ปิด Chrome, options, จัดการ session | ~60 บรรทัด |
| `ScraperService` | `get(url)`, `find(xpath)`, `click(elem)`, wait แบบ adaptive | ~100 บรรทัด |
| `ParserService` | XPath → `PropertyRecord` dataclass, จัดการ fallback | ~120 บรรทัด |
| `ExportService` | DataFrame → Excel/CSV/JSON, sheet ต่อจังหวัด | ~50 บรรทัด |
| `CheckpointRepo` | resume จากหน้าที่ค้างไว้, log หน้าที่พัง | ~70 บรรทัด |
| `main.py` | รวมลำดับการทำงาน, CLI args (`--province`, `--resume`) | ~50 บรรทัด |

---

## 3. ลำดับการ Refactor (เรียงจากปลอดภัย → เสี่ยง)

### Phase 1 — ดึง config ออกมา (ปลอดภัยที่สุด, ROI สูงสุด)
- ย้าย URL/XPath/sleep/columns/output_name ไป `config.py`
- ทำให้จังหวัดเป็น **parameter** ไม่ใช่ชื่อไฟล์
- **ผล:** รันหลายจังหวัดจากโค้ดเดียวได้ทันที

### Phase 2 — แยก BrowserService (ปลอดภัย)
- ห่อ `webdriver.Chrome(...)` + options ใน class
- เพิ่ม context manager (`__enter__/__exit__`) ป้องกัน driver ค้าง

### Phase 3 — แยก ParserService (ต้องทดสอบ)
- ย้าย XPath extraction ทั้ง 12 ฟิลด์เป็น method
- **แก้บั๊ก `arguments.click()` ที่พบ:** ต้องเป็น
  `driver.execute_script("arguments[0].click();", accordion_btn)`

### Phase 4 — เพิ่ม CheckpointRepo (optional แต่คุ้ม)
- เซฟ `detail_links` + index ที่ดึงแล้วลง JSON
- `--resume` ต่อจากที่ค้างได้

### Phase 5 — แยก ExportService (ง่าย)
- ห่อ DataFrame + to_excel
- เพิ่มรองรับ CSV/JSON/sheet หลายจังหวัด

---

## 4. ประเด็นด้านความถูกต้อง/จริยธรรม (ต้องรู้ก่อน refactor)

| ประเด็น | รายละเอียด | ข้อแนะนำ |
|---|---|---|
| **`dol.go.th` ToS** | อาจห้าม scraping อัตโนมัติ | ตรวจ `robots.txt` + ToS ก่อนใช้จริง |
| **anti-detection flags** | `excludeSwitches=enable-automation` | เป็นการหลีกเลี่ยงระบบป้องกัน — เสี่ยงข้อหา bypass |
| **profile จริงของ user** | `--user-data-dir=...\User Data` | หาก Chrome เปิดอยู่จะชนกัน + รั่ว cookie/session |
| **`execute_script('arguments.click()')`** | บั๊ก — ลืม args | แก้ใน Phase 3 |

---

## 5. คำถามที่ต้องถามนายท่านก่อน refactor

1. **โค้ดต้นฉบับ `.py` ยังอยู่ไหม?** — ถ้ามี refactor จะปลอดภัยกว่า (reconstruct จาก exe มีโอกาสเพี้ยน ~5-10%)
2. **ต้องการรองรับหลายจังหวัดในไฟล์เดียว หรือ build ต่อจังหวัด?**
3. **ต้องการ resume/checkpoint ไหม?** (ดึงครึ่งทางพังแล้วต่อได้)
4. **มี `requirements.txt` / source repo ไหม?** — จะได้ไม่ต้องแกะจาก exe
