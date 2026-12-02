"""Field-level completeness audit: Access exports vs imported SQLite data.

Reads a snapshot copy of db.sqlite3 (pass the path as argv[1]) so it cannot be
blocked by the running dev server.
"""

import json
import sqlite3
import sys
from pathlib import Path

DATA = Path("resources_content/access/data")
DB = sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ahmed/AppData/Local/Temp/pms_audit.sqlite3"


def load(name):
    payload = json.loads((DATA / name).read_text(encoding="utf-8"))
    if isinstance(payload, list):
        payload = payload[0]
    return payload["rows"]


def filled(rows, col):
    return sum(1 for r in rows if r.get(col) not in (None, "", 0, False))


def db_filled(con, table, col):
    return con.execute(
        f'select count(*) from "{table}" where "{col}" is not null and "{col}" != ""'
    ).fetchone()[0]


con = sqlite3.connect(DB, timeout=10)

OPS_FIELDS = [
    ("رقم العملية", "operation_no"),
    ("العام", "year"),
    ("تاريخ إستلام طلب المهمات", "received_date"),
    ("إجمالى القيمة التقديرية", "estimated_value"),
    ("العملة", "currency_id"),
    ("Client Code", "customer_code"),
    ("Cost code", "cost_center_id"),
    ("project code", "project_id"),
    ("Location Code", "location_id"),
    ("الجهة الطالبة", "requesting_entity_id"),
    ("المنطقة", "region_id"),
    ("إدارة الملف", "file_administration_id"),
    ("مستلم طلب المهمات", "receiver_id"),
    ("منفذ سجل الموردين", "list_executor"),
    ("Purchasing department", "purchasing_department"),
    ("بيان المهمات", "statement"),
    ("ملاحظات", "notes"),
    ("طريقة التنفيذ", "execution_method_id"),
    ("تاريخ تسليم قائمة الموردين", "vendors_list_due"),
    ("تاريخ إعتماد القائمة", "vendors_list_approval_date"),
    ("أسم المنفذ", "executor_id"),
    ("أسم المتابع", "follower_id"),
    ("مدة الطرح بالايام", "tender_days"),
    ("الموازنة", "budget"),
    ("موقف أمر التوريد", "purchase_order_status"),
    ("SAP NO", "sap_no"),
    ("Maker Name", "maker_name"),
    ("المواصفات الفنية", "technical_specs"),
    ("صورة من طلب المهمات", "request_image"),
    ("ملاحظات تنفيذ", "execution_notes"),
    ("ملاحظات متابعة", "followup_notes"),
    ("ملاحظات طلبات", "request_notes"),
    ("تاريخ الطرح", "tender_issue_date"),
    ("تاريخ الفض الفنى", "technical_opening_date"),
    ("تاريخ إرسال العروض للجهة الطالبة", "offers_sent_date"),
    ("تاريخ التقرير الفنى النهائى", "technical_report_date"),
    ("تاريخ الفض المالى", "financial_opening_date"),
    ("تاريخ العرض على لجنة البت", "committee_review_date"),
    ("تاريخ إعتماد لجنة البت", "committee_approval_date"),
    ("تاريخ تسليم التنفيذ", "execution_due"),
    ("تاريخ اعداد القائمة", "list_prepared_date"),
    ("تاريخ إرسال القائمة للجهة الطالبة", "list_sent_requester_date"),
    ("تاريخ إرسال القائمة للتنمية الاعمال", "list_sent_bd_date"),
    ("تاريخ إعتماد القائمة من الجهة الطالبة", "list_approved_requester_date"),
    ("تاريخ إعتماد القائمة من تنمية الاعمال", "list_approved_bd_date"),
    ("تاريخ تسليم المتابعة", "followup_due"),
]

VENDOR_FIELDS = [
    ("Supplier ID", "supplier_id"),
    ("أسم المورد A", "name_ar"),
    ("أسم المورد E", "name_en"),
    ("رقم الكراسة", "booklet_no"),
    ("نوع الكراسة", "vendor_type_id"),
    ("الوكيل", "agent_name"),
    ("البلد", "country_id"),
    ("التليفون 1", "phone"),
    ("التليفون 2", "phone_2"),
    ("الفاكس 1", "fax_1"),
    ("الفاكس 2", "fax_2"),
    ("E_mail 1", "email"),
    ("E_mail 2", "email_2"),
    ("E_mail 3", "email_3"),
    ("العنوان", "address"),
    ("المحمول 1", "mobile"),
    ("المحمول 2", "mobile_2"),
    ("الموقع الالكترونى", "website"),
    ("تليفون الوكيل 1", "agent_phone_1"),
    ("تليفون الوكيل 2", "agent_phone_2"),
    ("فاكس الوكيل 1", "agent_fax_1"),
    ("فاكس الوكيل 2", "agent_fax_2"),
    ("عنوان الوكيل", "agent_address"),
    ("E_mail الوكيل 1", "agent_email_1"),
    ("E_mail الوكيل 2", "agent_email_2"),
    ("E_mail الوكيل 3", "agent_email_3"),
    ("محمول الوكيل 1", "agent_mobile_1"),
    ("محمول الوكيل 2", "agent_mobile_2"),
    ("تاريخ اللجنة", "committee_date"),
    ("رقم اللجنة", "committee_no"),
    ("موقف  التسجيل", "legacy_status_id"),
    ("ملاحظات", "notes"),
    ("السجل التجارى", "trade_register_no"),
    ("القيمة المضافه", "vat_no"),
    ("البطاقه الضريبيه", "tax_card_no"),
    ("الشخص المتصل", "contact_person"),
    ("تاريخ انتهاء البطاقة الضريبية", "tax_card_expiry"),
    ("تاريخ انتهاء السجل التجاري", "trade_register_expiry"),
    ("تاريخ انتهاء ضريبة القيمة المضافة", "vat_expiry"),
    ("مبلغ رأس المال", "capital_amount"),
    ("عملة رأس المال", "capital_currency_id"),
    ("موقف التسجيل جديد", "registration_status_id"),
    ("مستندات الوكالة", "agency_documents"),
    ("منطقة حرة", "free_zone_id"),
    ("A certified", "certified_id"),
    ("مسجل البيانات", "data_registrar_id"),
    ("Categry", "category_id"),
    ("رقم الساب", "sap_no"),
]


def report(title, rows, table, fields, key_col, key_db):
    print(f"\n=== {title} ===")
    src_keys = {str(r.get(key_col)).strip() for r in rows}
    db_keys = {str(r[0]).strip() for r in con.execute(f'select "{key_db}" from "{table}"')}
    print(f"rows: source={len(rows)} unique={len(src_keys)} db={len(db_keys)} "
          f"missing={len(src_keys - db_keys)}")
    if src_keys - db_keys:
        print("  missing sample:", sorted(src_keys - db_keys)[:10])
    worst = []
    for src_col, db_col in fields:
        s = filled(rows, src_col)
        d = db_filled(con, table, db_col)
        if s and d < s:
            worst.append((s - d, src_col, db_col, s, d))
    worst.sort(reverse=True)
    if not worst:
        print("  every mapped column: db filled >= source filled")
    for diff, src_col, db_col, s, d in worst:
        print(f"  SHORT {diff:>5}  {src_col} -> {db_col}: source={s} db={d}")


ops = load("06_Oprations.json")
vendors = load("14_Vendors.json")
report("OPERATIONS (Oprations -> TaskRequest)", ops, "purchasing_taskrequest", OPS_FIELDS,
       "ALL", "source_all_id")
report("VENDORS (Vendors -> Vendor)", vendors, "purchasing_vendor", VENDOR_FIELDS,
       "Supplier ID", "supplier_id")

# vendor activities
links = load("13_Vendor VS Tasks.json")
vmap = {str(r.get("Supplier ID")).strip() for r in vendors}
pairs = {(str(r.get("Supplier ID")).strip(), str(r.get("كود النشاط الفرعى")).strip())
         for r in links if str(r.get("كود النشاط الفرعى") or "").strip()}
db_pairs = {(str(s), str(c)) for s, c in con.execute(
    "select v.supplier_id, a.code from purchasing_vendoractivity va "
    "join purchasing_vendor v on v.id = va.vendor_id "
    "join purchasing_activity a on a.id = va.activity_id")}
print("\n=== VENDOR ACTIVITIES (Vendor VS Tasks -> VendorActivity) ===")
print(f"source rows={len(links)} unique pairs={len(pairs)} db pairs={len(db_pairs)} "
      f"missing={len(pairs - db_pairs)}")

# operation vendors
vo = load("12_Vendor Opration.json")
opnos = {str(r.get("رقم العملية")).strip() for r in ops}
vo_pairs = {(str(r.get("رقم العملية")).strip(), str(r.get("Supplier ID")).strip())
            for r in vo if str(r.get("رقم العملية") or "").strip() in opnos}
db_vo = {(str(o), str(s)) for o, s in con.execute(
    "select t.operation_no, v.supplier_id from purchasing_operationvendor ov "
    "join purchasing_taskrequest t on t.id = ov.task_request_id "
    "join purchasing_vendor v on v.id = ov.vendor_id")}
print("\n=== OPERATION VENDORS (Vendor Opration -> OperationVendor) ===")
print(f"source rows={len(vo)} linkable unique pairs={len(vo_pairs)} db pairs={len(db_vo)} "
      f"missing={len(vo_pairs - db_vo)}")
orphans = [r for r in vo if str(r.get("رقم العملية") or "").strip() not in opnos]
print(f"source rows without a matching operation number: {len(orphans)}")

# purchase orders
po = load("08_Perchase Orders.json")
po_ids = {str(r.get("ID")) for r in po}
db_po = {str(r[0]) for r in con.execute("select source_id from purchasing_purchaseorder")}
print("\n=== PURCHASE ORDERS (Perchase Orders -> PurchaseOrder) ===")
print(f"source={len(po)} db={len(db_po)} missing={len(po_ids - db_po)}")
print("  source rows with a supplier id:", sum(1 for r in po if r.get("Supplier ID")))
print("  db rows with a vendor:", con.execute(
    "select count(*) from purchasing_purchaseorder where vendor_id is not null").fetchone()[0])

# activities / categories
subs = load("11_Tasks sub.json")
tasks = load("10_Tasks.json")
db_act = {str(r[0]) for r in con.execute("select code from purchasing_activity")}
db_cat = {str(r[0]) for r in con.execute("select code from purchasing_activitycategory")}
print("\n=== ACTIVITY TREE ===")
print(f"categories source={len(tasks)} db={len(db_cat)} missing="
      f"{len({str(r.get('كود النشاط الرئيسى')) for r in tasks} - db_cat)}")
print(f"activities source={len(subs)} db={len(db_act)} missing="
      f"{len({str(r.get('كود النشاط الفرعى')) for r in subs} - db_act)}")
