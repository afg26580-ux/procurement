"""Fill the demo vendors with master-file details so the المشتريات screen shows data.

The real vendor register lives in the Access front-end whose back-end share is not
reachable from this machine, so the three DEMO-000x vendors are completed with
representative data.  Running the command more than once is safe: only empty
fields are filled in and activities are created once.

Usage:
    PYTHONPATH=.pylibs python3 manage.py seed_vendors
"""

from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from purchasing.models import (
    Activity,
    ActivityCategory,
    CapitalCurrency,
    CertifiedStatus,
    Country,
    DataRegistrar,
    FreeZone,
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

VENDOR_TYPES = ("محلى", "خارجى")
REGISTRATION_STATUSES = ("مسجل", "تحت التسجيل")
VENDOR_CATEGORIES = ("توريدات عامة", "خدمات لوجستية")
COUNTRIES = ("مصر", "الإمارات")

DETAILS = {
    "DEMO-0001": {
        "vendor_type": ("محلى",),
        "registration_status": ("مسجل",),
        "category": ("توريدات عامة",),
        "country": ("مصر",),
        "booklet_no": "4821",
        "committee_no": "3",
        "committee_date": date(2006, 1, 10),
        "committee": "لجنة تسجيل الموردين",
        "free_zone": "NO",
        "agency_documents": "وكالة مصدقة من الغرفة التجارية",
        "data_registrar": "رضوى",
        "trade_register_no": "288-500-784",
        "trade_register_expiry": date(2019, 1, 17),
        "tax_card_no": "288-500-784",
        "tax_card_expiry": date(2013, 12, 15),
        "vat_no": "387907",
        "address": "٢٨ ش الحجاز - مصر الجديدة - القاهرة",
        "website": "www.northwind.example",
        "phone": "21806835",
        "fax_1": "21806676",
        "mobile": "01005164513",
        "email_2": "sales2@northwind.example",
        "email_3": "info@northwind.example",
        "contact_person": "محمد شيمي",
        "agent_name": "شركة ماستر للتوكيلات الهندسية",
        "agent_phone_1": "21806676",
        "agent_mobile_1": "01005164513",
        "agent_email_1": "agent@northwind.example",
        "capital_amount": Decimal("500000.00"),
        "capital_currency": "جنيه مصرى",
        "notes": "تم التحديث وأفاد المورد بعدم رغبته في تسجيل الوكالات، وأن الاتصال المباشر يتم مع الشركة الأم.",
    },
    "DEMO-0002": {
        "vendor_type": ("محلى",),
        "registration_status": ("مسجل",),
        "category": ("توريدات عامة",),
        "country": ("مصر",),
        "booklet_no": "4822",
        "committee_no": "4",
        "committee_date": date(2007, 3, 6),
        "committee": "لجنة تسجيل الموردين",
        "free_zone": "NO",
        "data_registrar": "سامية",
        "trade_register_no": "311-204-558",
        "trade_register_expiry": date(2021, 5, 22),
        "tax_card_no": "311-204-558",
        "tax_card_expiry": date(2020, 9, 30),
        "vat_no": "412860",
        "address": "١٢ ش الجلاء - الإسكندرية",
        "phone": "034863321",
        "fax_1": "034863322",
        "mobile": "01223456789",
        "email_2": "purchase@acme.example",
        "contact_person": "هشام عبد الله",
        "agent_name": "مكتب الأمل للتوريدات",
        "agent_phone_1": "034863320",
        "agent_mobile_1": "01223456780",
        "agent_email_1": "agent@acme.example",
        "capital_amount": Decimal("250000.00"),
        "capital_currency": "جنيه مصرى",
        "notes": "المورد مسجل في نشاط التوريدات العامة فقط.",
    },
    "DEMO-0003": {
        "vendor_type": ("محلى",),
        "registration_status": ("تحت التسجيل",),
        "category": ("خدمات لوجستية",),
        "country": ("الإمارات",),
        "booklet_no": "4823",
        "committee_no": "5",
        "committee_date": date(2009, 11, 2),
        "committee": "لجنة تسجيل الموردين",
        "free_zone": "YES",
        "data_registrar": "أميرة",
        "trade_register_no": "145-778-905",
        "trade_register_expiry": date(2022, 7, 14),
        "tax_card_no": "145-778-905",
        "tax_card_expiry": date(2022, 7, 14),
        "vat_no": "521774",
        "address": "مبنى ٧، المنطقة الحرة - جبل علي - دبي",
        "phone": "048812200",
        "fax_1": "048812201",
        "mobile": "00971501234567",
        "contact_person": "كريم منصور",
        "agent_name": "بلوبيك للشحن",
        "agent_phone_1": "048812210",
        "agent_mobile_1": "00971501234570",
        "agent_email_1": "agent@bluepeak.example",
        "capital_amount": Decimal("750000.00"),
        "capital_currency": "درهم إماراتى",
        "notes": "شركة منطقة حرة، تتطلب مستندات شحن إضافية.",
    },
}

CATEGORIES = {
    "01": ("أنشطة التوريد", "Supply activities"),
    "02": ("الخدمات اللوجستية", "Logistics services"),
}

ACTIVITIES = {
    "0101": ("01", "أعمال كهربائية", "Electrical works"),
    "0102": ("01", "توريدات ميكانيكية", "Mechanical supplies"),
    "0103": ("01", "مهمات أمن صناعي", "Safety equipment"),
    "0201": ("02", "شحن ونقل", "Freight and transport"),
    "0202": ("02", "تخليص جمركي", "Customs clearance"),
}

LINKS = {
    "DEMO-0001": [
        ("0101", "مورد", "شنايدر", "مصر", "القاهرة", ""),
        ("0102", "مورد", "سيمنس", "ألمانيا", "ألمانيا", ""),
        ("0103", "وكيل", "3M", "أمريكا", "أمريكا", "توريد مهمات الوقاية"),
        ("0201", "مورد", "DHL", "ألمانيا", "ألمانيا", ""),
    ],
    "DEMO-0002": [
        ("0102", "مورد", "ABB", "سويسرا", "سويسرا", ""),
        ("0103", "مورد", "Honeywell", "أمريكا", "أمريكا", ""),
        ("0202", "وكيل", "—", "مصر", "الإسكندرية", "تخليص شحنات الاستيراد"),
    ],
    "DEMO-0003": [
        ("0201", "مورد", "BluePeak", "الإمارات", "دبي", ""),
        ("0202", "مصنع أصلى", "—", "الإمارات", "جبل علي", ""),
    ],
}


def _fk(model, value):
    """Resolve a dropdown string to its lookup row, or None when blank."""
    value = (value or "").strip()
    if not value:
        return None
    return model.objects.get_or_create(name=value)[0]


class Command(BaseCommand):
    help = "استكمال بيانات الموردين التجريبيين وأنشطتهم لعرض شاشة المشتريات."

    def handle(self, *args, **options):
        types = {name: VendorType.objects.get_or_create(name=name)[0] for name in VENDOR_TYPES}
        statuses = {
            name: RegistrationStatus.objects.get_or_create(name=name)[0]
            for name in REGISTRATION_STATUSES
        }
        categories = {
            name: VendorCategory.objects.get_or_create(name=name)[0]
            for name in VENDOR_CATEGORIES
        }
        countries = {name: Country.objects.get_or_create(name=name)[0] for name in COUNTRIES}

        # Dropdown columns that are now foreign keys into their own lookup table.
        fk_lookups = {
            "free_zone": FreeZone,
            "data_registrar": DataRegistrar,
            "capital_currency": CapitalCurrency,
            "certified": CertifiedStatus,
        }

        filled = 0
        for supplier_id, details in DETAILS.items():
            vendor = Vendor.objects.filter(supplier_id=supplier_id).first()
            if vendor is None:
                continue
            changed = []
            for field, value in details.items():
                if field == "vendor_type":
                    value = types[value[0]]
                elif field == "registration_status":
                    value = statuses[value[0]]
                elif field == "category":
                    value = categories[value[0]]
                elif field == "country":
                    value = countries[value[0]]
                elif field in fk_lookups:
                    value = fk_lookups[field].objects.get_or_create(name=value)[0]
                if getattr(vendor, field):
                    continue
                setattr(vendor, field, value)
                changed.append(field)
            if changed:
                vendor.save(update_fields=changed)
                filled += 1

        for code, (name_ar, name_en) in CATEGORIES.items():
            ActivityCategory.objects.get_or_create(
                code=code, defaults={"name_ar": name_ar, "name_en": name_en}
            )

        for code, (category_code, name_ar, name_en) in ACTIVITIES.items():
            category = ActivityCategory.objects.filter(code=category_code).first()
            if category is None:
                continue
            Activity.objects.get_or_create(
                code=code,
                defaults={"category": category, "name_ar": name_ar, "name_en": name_en},
            )

        links = 0
        for supplier_id, rows in LINKS.items():
            vendor = Vendor.objects.filter(supplier_id=supplier_id).first()
            if vendor is None:
                continue
            for code, capacity, brand, origin_country, origin, notes in rows:
                activity = Activity.objects.filter(code=code).first()
                if activity is None:
                    continue
                _, created = VendorActivity.objects.get_or_create(
                    vendor=vendor,
                    activity=activity,
                    defaults={
                        "registration_type": RegistrationKind.objects.get_or_create(
                            name="محلى"
                        )[0],
                        "capacity": _fk(RegistrationCapacity, capacity),
                        "brand": brand,
                        "origin_country": _fk(OriginCountry, origin_country),
                        "origin": _fk(OriginType, origin),
                        "original_factory": capacity == "مصنع أصلى",
                        "notes": notes,
                    },
                )
                links += int(created)

        self.stdout.write(
            self.style.SUCCESS(
                f"تم استكمال {filled} موردًا وإضافة {links} نشاطًا للموردين."
            )
        )
