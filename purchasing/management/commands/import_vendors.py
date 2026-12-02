"""Import the vendor register and activity rows from the Access exports.

Lookup values (booklet type, registration status, category, country) are stored
in their own tables; the vendor master only keeps foreign keys.  Vendors are
linked to the real activity tree (Tasks / Tasks sub) through VendorActivity,
which also carries the capacity, brand and origin of that registration.

Usage:
    python3 manage.py import_vendors --json-dir resources_content/access/data
"""

import json
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from purchasing.models import (
    Activity,
    ActivityCategory,
    CapitalCurrency,
    CertifiedStatus,
    Country,
    DataRegistrar,
    FreeZone,
    LegacyRegistrationStatus,
    OriginCountry,
    OriginType,
    RegistrationCapacity,
    RegistrationKind,
    RegistrationStatus,
    Vendor,
    VendorActivity,
    VendorCategory,
    VendorType,
)

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
JSON_EXPORTS = (
    ("Vendors", "14_Vendors.json"),
    ("Tasks", "10_Tasks.json"),
    ("Tasks sub", "11_Tasks sub.json"),
    ("Vendor VS Tasks", "13_Vendor VS Tasks.json"),
)


def repair(value):
    """Undo the mixed UTF-16 / UTF-16LE decoding produced by access_parser."""
    if not isinstance(value, str):
        return value
    candidates = [value]
    for encoding, decoding in (("utf-16-be", "utf-16-le"), ("latin-1", "utf-16-le")):
        try:
            candidates.append(value.encode(encoding).decode(decoding, "replace"))
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue

    def score(text):
        control = sum(1 for ch in text if ord(ch) < 32 and ch not in "\t\n\r")
        letters = sum(1 for ch in text if ch.isascii() and ch.isalnum())
        arabic = sum(1 for ch in text if "\u0600" <= ch <= "\u06ff")
        return letters + arabic - 4 * control

    return max(candidates, key=score)


def text(value, limit=255):
    value = repair(value)
    if value is None:
        return ""
    value = " ".join(str(value).split())
    return value[:limit]


def supplier_key(value):
    value = repair(value)
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def email_of(value):
    """Access hyperlinks look like 'a@b.com;c@d.com#mailto:...#'. Keep the first address.

    Some rows hold a website or a malformed address instead of an email; keep the
    text the user typed rather than dropping the cell.
    """
    raw = repair(value) or ""
    display, _, target = raw.partition("#")
    match = EMAIL_RE.search(display) or EMAIL_RE.search(target)
    if match:
        return match.group(0)[:254]
    fallback = display.strip() or target.split("#")[0].strip()
    fallback = re.sub(r"^mailto:", "", fallback, flags=re.IGNORECASE)
    return fallback[:254]


def is_true(value):
    return text(value).lower() in {"1", "true", "yes", "y", "نعم", "مصنع أصلى"}


def as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = text(value, 60)
    for fmt in (
        "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y",
        "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d",
    ):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def as_decimal(value):
    raw = text(value, 60).replace(",", "")
    match = re.search(r"-?\d+(?:\.\d+)?", raw)
    if not match:
        return None
    try:
        return Decimal(match.group(0)).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


class Command(BaseCommand):
    help = "Load vendors, lookup tables, activities and registration rows from Access exports."

    def add_arguments(self, parser):
        parser.add_argument("--file", default="2026.accdb", help="Path to the .accdb file.")
        parser.add_argument(
            "--json-dir",
            default="resources_content/access/data",
            help="Directory of tables exported from Access (tools/access_export_data.ps1).",
        )

    @staticmethod
    def _json_tables(directory):
        from pathlib import Path

        directory = Path(directory)
        tables = {}
        for table, filename in JSON_EXPORTS:
            path = directory / filename
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise CommandError(
                    f"Cannot read the {table} export at {path}: {exc}"
                ) from exc
            if isinstance(payload, list):
                if len(payload) != 1 or not isinstance(payload[0], dict):
                    raise CommandError(f"Invalid export format for {table} at {path}.")
                payload = payload[0]
            if (
                not isinstance(payload, dict)
                or payload.get("table") != table
                or not isinstance(payload.get("rows"), list)
            ):
                raise CommandError(f"Invalid export format for {table} at {path}.")
            tables[table] = payload["rows"]
        return tables

    def handle(self, *args, **options):
        json_dir = options.get("json_dir") or ""
        if json_dir:
            tables = self._json_tables(json_dir)
            self.stdout.write(f"Reading tables exported to {json_dir} ...")
            vendor_rows = tables.get("Vendors", [])
            category_rows = tables.get("Tasks", [])
            activity_rows = tables.get("Tasks sub", [])
            link_rows = tables.get("Vendor VS Tasks", [])
        else:
            try:
                from access_parser import AccessParser
            except ImportError as exc:  # pragma: no cover - environment issue
                raise CommandError(
                    "access_parser is required: python3 -m pip install --target .pylibs access-parser"
                ) from exc

            path = options["file"]
            try:
                database = AccessParser(path)
            except Exception as exc:  # pragma: no cover - bad file
                raise CommandError(f"Cannot open {path}: {exc}") from exc

            self.stdout.write(f"Reading {path} ...")
            vendor_rows = self._rows(database.parse_table("Vendors"))
            category_rows = self._rows(database.parse_table("Tasks"))
            activity_rows = self._rows(database.parse_table("Tasks sub"))
            link_rows = self._rows(database.parse_table("Vendor VS Tasks"))

        with transaction.atomic():
            # Every dropdown gets its own lookup table, built from the distinct
            # values of the Access column that feeds it.
            lookups = {
                "vendor_type": self._lookup(VendorType, vendor_rows, "نوع الكراسة"),
                "registration_status": self._lookup(
                    RegistrationStatus, vendor_rows, "موقف التسجيل جديد"
                ),
                "category": self._lookup(VendorCategory, vendor_rows, "Categry"),
                "country": self._lookup(Country, vendor_rows, "البلد", limit=80),
                "capital_currency": self._lookup(
                    CapitalCurrency, vendor_rows, "عملة رأس المال", limit=60
                ),
                "free_zone": self._lookup(FreeZone, vendor_rows, "منطقة حرة"),
                "certified": self._lookup(
                    CertifiedStatus, vendor_rows, "A certified", limit=20
                ),
                "data_registrar": self._lookup(DataRegistrar, vendor_rows, "مسجل البيانات"),
                "legacy_status": self._lookup(
                    LegacyRegistrationStatus, vendor_rows, "موقف  التسجيل"
                ),
                "registration_kind": self._lookup(
                    RegistrationKind, link_rows, "نوع التسجيل", limit=60
                ),
                "registration_capacity": self._lookup(
                    RegistrationCapacity, link_rows, "صفة التسجيل", limit=60
                ),
                "origin": self._lookup(OriginType, link_rows, "المنشأ", limit=60),
                "origin_country": self._lookup(
                    OriginCountry, link_rows, "بلد المنشأ", limit=80
                ),
            }
            for key, mapping in lookups.items():
                self.stdout.write(f"  lookup {key}: {len(mapping)}")

            self._load_activities(category_rows, activity_rows)
            self.stdout.write(f"  activities: {ActivityCategory.objects.count()} categories, "
                              f"{Activity.objects.count()} sub-activities")

            vendors = self._load_vendors(vendor_rows, lookups)
            self.stdout.write(f"  vendors: {Vendor.objects.count()}")

            links = self._load_links(link_rows, vendors, lookups)
            self.stdout.write(f"  vendor-activity links: {links}")

        self.stdout.write(self.style.SUCCESS("Vendor register imported."))

    @staticmethod
    def _rows(table):
        length = max((len(values) for values in table.values()), default=0)
        return [{column: table[column][i] for column in table}
                for i in range(length)]

    def _lookup(self, model, rows, column, limit=120):
        """Create a lookup table from the distinct values of one Access column."""
        values = {text(row.get(column), limit) for row in rows}
        values.discard("")
        for value in sorted(values):
            model.objects.get_or_create(name=value)
        return {obj.name: obj for obj in model.objects.all()}

    def _load_activities(self, category_rows, activity_rows):
        categories = {}
        for row in category_rows:
            code = text(row.get("كود النشاط الرئيسى"), 20)
            if not code:
                continue
            categories[code], _ = ActivityCategory.objects.update_or_create(
                code=code,
                defaults={
                    "name_ar": text(row.get("أسم النشاط الرئيسى A")),
                    "name_en": text(row.get("أسم النشاط الرئيسى E")),
                },
            )
        activities = []
        for row in activity_rows:
            code = text(row.get("كود النشاط الفرعى"), 20)
            category = categories.get(text(row.get("كود النشاط الرئيسى"), 20))
            if not code or category is None:
                continue
            activities.append(
                Activity(
                    code=code,
                    category=category,
                    name_ar=text(row.get("أسم النشاط الفرعى A")),
                    name_en=text(row.get("أسم النشاط الفرعى E")),
                )
            )
        Activity.objects.bulk_create(
            activities,
            batch_size=500,
            update_conflicts=True,
            unique_fields=["code"],
            update_fields=["category", "name_ar", "name_en"],
        )

    def _load_vendors(self, rows, lookups):
        objects = {}
        for row in rows:
            supplier_id = supplier_key(row.get("Supplier ID"))
            if not supplier_id:
                continue
            objects[supplier_id] = Vendor(
                supplier_id=supplier_id,
                name_ar=text(row.get("أسم المورد A")),
                name_en=text(row.get("أسم المورد E")),
                vendor_type=lookups["vendor_type"].get(text(row.get("نوع الكراسة"), 60)),
                registration_status=lookups["registration_status"].get(
                    text(row.get("موقف التسجيل جديد"), 60)
                ),
                legacy_status=lookups["legacy_status"].get(
                    text(row.get("موقف  التسجيل"), 120)
                ),
                category=lookups["category"].get(text(row.get("Categry"), 120)),
                country=lookups["country"].get(text(row.get("البلد"), 80)),
                booklet_no=text(row.get("رقم الكراسة"), 60),
                committee_no=text(row.get("رقم اللجنة"), 60),
                committee_date=as_date(row.get("تاريخ اللجنة")),
                free_zone=lookups["free_zone"].get(text(row.get("منطقة حرة"), 120)),
                agency_documents=text(row.get("مستندات الوكالة")),
                sap_no=text(row.get("رقم الساب"), 60),
                cd_vendor=text(row.get("CD Vendor"), 60),
                committee=text(row.get("committee"), 120),
                data_registrar=lookups["data_registrar"].get(
                    text(row.get("مسجل البيانات"), 120)
                ),
                certified=lookups["certified"].get(text(row.get("A certified"), 20)),
                registered_local=is_true(row.get("مسجل محلي")),
                registered_foreign=is_true(row.get("مسجل خارجى")),
                suspended=is_true(row.get("موقوف")),
                struck_off=is_true(row.get("مشطوب")),
                email=email_of(row.get("E_mail 1")),
                email_2=text(row.get("E_mail 2"), 120),
                email_3=text(row.get("E_mail 3"), 120),
                phone=text(row.get("التليفون 1"), 120),
                phone_2=text(row.get("التليفون 2"), 120),
                phone_3=text(row.get("التليفون 3"), 120),
                mobile=text(row.get("المحمول 1"), 120),
                mobile_2=text(row.get("المحمول 2"), 120),
                mobile_3=text(row.get("المحمول 3"), 120),
                fax_1=text(row.get("الفاكس 1"), 120),
                fax_2=text(row.get("الفاكس 2"), 120),
                address=text(row.get("العنوان")),
                website=text(row.get("الموقع الالكترونى")),
                contact_person=text(row.get("الشخص المتصل"), 120),
                owner_name=text(row.get("أسم صاحب المنشأة")),
                trade_register_no=text(row.get("السجل التجارى"), 60),
                trade_register_expiry=as_date(row.get("تاريخ انتهاء السجل التجاري")),
                tax_card_no=text(row.get("البطاقه الضريبيه"), 60),
                tax_card_expiry=as_date(row.get("تاريخ انتهاء البطاقة الضريبية")),
                vat_no=text(row.get("القيمة المضافه"), 60),
                vat_expiry=as_date(row.get("تاريخ انتهاء ضريبة القيمة المضافة")),
                capital_amount=as_decimal(row.get("مبلغ رأس المال")),
                capital_currency=lookups["capital_currency"].get(
                    text(row.get("عملة رأس المال"), 60)
                ),
                agent_name=text(row.get("الوكيل")),
                agent_address=text(row.get("عنوان الوكيل")),
                agent_phone_1=text(row.get("تليفون الوكيل 1"), 120),
                agent_phone_2=text(row.get("تليفون الوكيل 2"), 120),
                agent_phone_3=text(row.get("تليفون الوكيل 3"), 120),
                agent_mobile_1=text(row.get("محمول الوكيل 1"), 120),
                agent_mobile_2=text(row.get("محمول الوكيل 2"), 120),
                agent_mobile_3=text(row.get("محمول الوكيل 3"), 120),
                agent_fax_1=text(row.get("فاكس الوكيل 1"), 120),
                agent_fax_2=text(row.get("فاكس الوكيل 2"), 120),
                agent_fax_3=text(row.get("فاكس الوكيل 3"), 120),
                agent_email_1=text(row.get("E_mail الوكيل 1"), 120),
                agent_email_2=text(row.get("E_mail الوكيل 2"), 120),
                agent_email_3=text(row.get("E_mail الوكيل 3"), 120),
                notes=text(row.get("ملاحظات"), 4000),
                notes_special=text(row.get("ملاحظات خاصة"), 4000),
                notes_2=text(row.get("ملاحظات2"), 4000),
            )
        update_fields = [
            field.name for field in Vendor._meta.fields
            if field.name not in {"id", "supplier_id", "created_at"}
        ]
        Vendor.objects.bulk_create(
            objects.values(),
            batch_size=300,
            update_conflicts=True,
            unique_fields=["supplier_id"],
            update_fields=update_fields,
        )
        return dict(Vendor.objects.values_list("supplier_id", "id"))

    def _load_links(self, rows, vendors, lookups):
        activity_ids = dict(Activity.objects.values_list("code", "id"))
        links = {}
        scores = {}
        for row in rows:
            vendor_id = vendors.get(supplier_key(row.get("Supplier ID")))
            activity_id = activity_ids.get(text(row.get("كود النشاط الفرعى"), 20))
            if not vendor_id or not activity_id:
                continue
            key = (vendor_id, activity_id)
            score = sum(1 for value in row.values() if value not in (None, ""))
            if key in links and score <= scores[key]:
                continue
            scores[key] = score
            capacity = text(row.get("صفة التسجيل"), 60)
            links[key] = VendorActivity(
                vendor_id=vendor_id,
                activity_id=activity_id,
                registration_type=lookups["registration_kind"].get(
                    text(row.get("نوع التسجيل"), 60)
                ),
                capacity=lookups["registration_capacity"].get(capacity),
                brand=text(row.get("الماركة"), 120),
                origin_country=lookups["origin_country"].get(
                    text(row.get("بلد المنشأ"), 80)
                ),
                origin=lookups["origin"].get(text(row.get("المنشأ"), 60)),
                original_factory=is_true(row.get("مصنع أصلى")) or capacity == "مصنع أصلى",
                notes=text(row.get("ملاحظات"), 2000),
            )
        VendorActivity.objects.bulk_create(
            links.values(),
            batch_size=500,
            update_conflicts=True,
            unique_fields=["vendor", "activity"],
            update_fields=[
                "registration_type", "capacity", "brand", "origin_country",
                "origin", "original_factory", "notes",
            ],
        )
        return len(links)
