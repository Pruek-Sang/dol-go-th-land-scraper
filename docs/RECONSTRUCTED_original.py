# -*- coding: utf-8 -*-
"""
==============================================================================
 RECONSTRUCTED SOURCE — สมุทรสาคร.exe
==============================================================================
 สร้างโดย Cipher (ไซเฟอร่า) จากการแกะ PyInstaller archive + marshal/dis
 analysis ของ Python 3.13 bytecode (magic 0x0DF3 = 3571).

 ระดับความแม่นยำ:
  - import / library usage:   แม่นยำ 100% (จาก CO_NAMES + import tuples)
  - string/XPath constants:   แม่นยำ 100% (จาก CO_CONSTS ตรงๆ)
  - ลำดับการทำงานหลัก:         แม่นยำสูง (จากลำดับ CO_NAMES + control flow)
  - รายละเอียด try/except บางจุด: best-effort (reconstruct จาก patterns)
  - ไม่มีแม้แต่ function/class เดียว — ทั้งโปรแกรมอยู่ใน module scope ติดเดียว
==============================================================================
"""

import os
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ─── Chrome driver setup ─────────────────────────────────────────────────────
options = webdriver.ChromeOptions()
options.add_argument('--start-maximized')
options.add_argument('--disable-gpu')
options.add_argument('--user-data-dir=C:\\Users\\' + os.getlogin() +
                     '\\AppData\\Local\\Google\\Chrome\\User Data')
options.add_argument('--profile-directory=Default')
options.add_experimental_option('excludeSwitches', ['enable-automation'])
options.add_experimental_option('useAutomationExtension', False)

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options,
)
wait = WebDriverWait(driver, 20)

all_data = []

print('กำลังเชื่อมต่อหน้าหลักผ่านโปรไฟล์ Chrome จริงของคุณ...')
main_url = 'https://dol.go.th'
driver.get(main_url)
time.sleep(8)

# ─── ดึงลิงก์รายละเอียด ───────────────────────────────────────────────────────
detail_links = []
elements = driver.find_elements(
    By.XPATH, "//table/tbody/tr//a[contains(@href, '/land/')]"
)
for elem in elements:
    link = elem.get_attribute('href')
    detail_links.append(link)

print('พบลิงก์รายละเอียดทั้งหมด', len(detail_links), 'รายการ')

# ⚠️ มีลอจิก fallback: ถ้า scan ตารางหน้าแรกไม่สำเร็จ → ดึงจากลิงก์ตรงตัวอย่างแทน
#   '⚠️ สแกนตารางหน้าแรกไม่สำเร็จ จะใช้โหมดดึงจากลิงก์ตรงตัวอย่างให้แทน...'

# ─── วนลูปเข้าแต่ละหน้ารายละเอียด ─────────────────────────────────────────────
for index, link in enumerate(detail_links):
    print('[', index + 1, '/', len(detail_links), '] เข้าชมหน้า:', link)
    driver.get(link)
    time.sleep(5)

    try:
        # ดึงฟิลด์หลัก (XPath ตรงจาก CO_CONSTS)
        project_name = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'ชื่อโครงการ')]/parent::div/following-sibling::div | "
            "//*[contains(text(), 'ชื่อโครงการ')]/following-sibling::*"
        ).text

        developer = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'ชื่อผู้จัดสรร')]/parent::div/following-sibling::div | "
            "//*[contains(text(), 'ชื่อผู้จัดสรร')]/following-sibling::*"
        ).text

        province = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'จังหวัด')]/parent::div/following-sibling::div | "
            "//*[contains(text(), 'จังหวัด')]/following-sibling::*"
        ).text

        address = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'ที่ตั้ง')]/parent::div/following-sibling::div | "
            "//*[contains(text(), 'ที่ตั้ง')]/following-sibling::*"
        ).text

        total_qty = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'จำนวนแปลง')]/parent::div/following-sibling::div | "
            "//*[contains(text(), 'จำนวนแปลง')]/following-sibling::*"
        ).text

        total_area = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'เนื้อที่รวม')]/parent::div/following-sibling::div | "
            "//*[contains(text(), 'เนื้อที่รวม')]/following-sibling::*"
        ).text

        approve_date = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'ลงวันที่') or contains(text(), 'วันที่')]"
            "/parent::div/following-sibling::div"
        ).text

        # ─── คลิก accordion เพื่อเปิดส่วนประเภทบ้าน ────────────────────────────
        accordion_btn = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//*[contains(text(), 'จำนวนแปลงจำหน่าย')]")
        ))
        driver.execute_script('arguments.click();')  # ⚠️ ดูหมายเหตุด้านล่าง

        # ─── ดึงประเภทอสังหาฯ (XPath ตรงจาก CO_CONSTS) ─────────────────────────
        single_house = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'บ้านเดี่ยว')]/following-sibling::* | "
            "//div[contains(text(), 'บ้านเดี่ยว')]/span"
        ).text

        townhouse = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'บ้านแถว') or contains(text(), 'ทาวน์')]"
            "/following-sibling::* | //div[contains(text(), 'บ้านแถว')]/span"
        ).text

        twin_house = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'บ้านแฝด')]/following-sibling::* | "
            "//div[contains(text(), 'บ้านแฝด')]/span"
        ).text

        commercial = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'อาคารพาณิชย์')]/following-sibling::* | "
            "//div[contains(text(), 'อาคารพาณิชย์')]/span"
        ).text

        vacant_land = driver.find_element(
            By.XPATH,
            "//*[contains(text(), 'ที่ดินเปล่า')]/following-sibling::* | "
            "//div[contains(text(), 'ที่ดินเปล่า')]/span"
        ).text

        row_data = [project_name, developer, province, address,
                    total_qty, total_area, approve_date,
                    single_house, townhouse, twin_house, commercial, vacant_land]
        all_data.append(row_data)
        print('   -> บันทึกสำเร็จ:', project_name)

    except Exception as e:
        data_error = e
        print('   เกิดข้อผิดพลาดพลาดในการแกะข้อมูล:', e)

# ─── Export เป็น Excel ────────────────────────────────────────────────────────
df = pd.DataFrame(all_data, columns=(
    'ชื่อโครงการ', 'ชื่อผู้จัดสรรที่ดิน', 'จังหวัด',
    'ที่ตั้ง (ถนน , เขต)', 'จำนวนแปลงรวม', 'เนื้อที่รวม (ไร่)',
    'ลงวันที่', 'บ้านเดี่ยว', 'บ้านแถว', 'บ้านแฝด',
    'อาคารพาณิชย์', 'ที่ดินเปล่า',
))
output_name = 'ข้อมูลจัดสรรที่ดิน_สมุทรสาคร_ละเอียด.xlsx'
df.to_excel(output_name, index=False)
print('\n🎉 ดึงข้อมูลสำเร็จเสร็จสิ้น! บันทึกไฟล์ '', output_name, "' เรียบร้อยแล้วครับ")

driver.quit()
