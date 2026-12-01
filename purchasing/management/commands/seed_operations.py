"""Seed the operation vendor list screen (شاشة تسجيل قائمة الموردين — image 3).

Creates the vendor classes, the execution methods, the vendors shown in the
reference screen and one demo operation with those vendors registered on it.
Running it more than once is safe.

Usage:
    PYTHONPATH=.pylibs python3 manage.py seed_operations
"""

from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from purchasing.models import (
    Currency,
    ExecutionMethod,
    FileAdministration,
    OperationVendor,
    Project,
    Region,
    RequestingEntity,
    StaffMember,
    TaskRequest,
    Vendor,
    VendorClass,
)

EXECUTION_METHODS = ("مناقصة محدودة", "مناقصة عامة", "أمر مباشر", "مشتريات عاجلة")
VENDOR_CLASSES = ("A", "B", "C", "D")
STAFF = ("أحمد هاني", "أيهاب أحمد", "رضوى", "منى ياسين", "صابر سعد")

VENDORS = [
    {
        "supplier_id": "20200169",
        "name_ar": "ايه جي ام للتجارة والتوريدات",
        "mobile": "01022215333",
        "emails": ["AGM.supply@Gmail.com"],
        "address": "مساكن الضباط - صقر قريش - المعادي ٩ ش مساكن المحكمة - عين شمس",
    },
    {
        "supplier_id": "20200255",
        "name_ar": "شركة كيمكس التجارية",
        "mobile": "01222695957",
        "emails": ["inst@comex-egvpt.com", "info@comex-egvpt.com", "myahya@comex-egvpt.com"],
        "address": "١٤ مول - الحي العاشر - المجاورة السادسة - طريق شباب - الشيخ خليل - الجيزة - مصر",
    },
    {
        "supplier_id": "20200883",
        "name_ar": "أرش ميدل إيست",
        "mobile": "01222353127",
        "emails": ["ahmed.tolymaat@arsh-eg.com"],
        "address": "٦٢ طريق الأسكندرية الصحراوي - ديرم العامرية - الأسكندرية",
    },
    {
        "supplier_id": "20201244",
        "name_ar": "السالم التجارية",
        "mobile": "01223906604",
        "emails": ["info@alsalemp.net", "moneer.nagvh@alsalemp.net"],
        "address": "٣٦ شارع د. محمد حسنين هيكل - مدينة نصر - القاهرة",
    },
    {
        "supplier_id": "20201365",
        "name_ar": "الاعتماد مارين سيرفيس",
        "mobile": "01284174973",
        "emails": ["e69344181@gmail.com"],
        "address": "٦٢ ش باب الكريشة (البيان) - الأسكندرية",
    },
    {
        "supplier_id": "20201490",
        "name_ar": "المصرية للخدمات المتكاملة (الترجمة)",
        "mobile": "01144504515",
        "emails": ["info@eiseq.com", "a2eftaw@eiseq.com"],
        "address": "٢١١٧ ش عمر بن الخطاب - الممراح العلوي - المعادي",
    },
    {
        "supplier_id": "20201645",
        "name_ar": "اكسيوم مصر للخدمات البترولية والتكنولوجيا",
        "mobile": "",
        "emails": ["sales@axiomeq.com", "elbehairy@axiomeq.com", "s.sayed@axiomeq.com"],
        "address": "تقسيم الألسكي - المعادي الجديدة",
    },
    {
        "supplier_id": "20201646",
        "name_ar": "ايه وان ريسورس",
        "mobile": "",
        "emails": ["info@aone.com.eg"],
        "address": "٣٣ البتاني - عباس العقاد - مدينة نصر - القاهرة",
    },
    {
        "supplier_id": "20203070",
        "name_ar": "المركز الهندسي للتوريدات الصناعية",
        "mobile": "0122332787",
        "emails": ["Engineeringcenter16@gmail.com"],
        "address": "طريق اسكندرية - مطروح - جامع النخل العام",
    },
    {
        "supplier_id": "20203138",
        "name_ar": "المصرية السويدية لأسلاك اللحام",
        "mobile": "01013405519",
        "emails": ["Mohamedsaid@esweco.com", "sales.alex@esweco.com"],
        "address": "٢٣ طريق اسكندرية القاهرة الصحراوي - مرغم العامرية - الأسكندرية",
    },
]

LINKS = [
    ("20200169", "A"),
    ("20200255", "A"),
    ("20200883", "A"),
    ("20201244", "A"),
    ("20201365", "B"),
    ("20201490", "B"),
    ("20201645", "B"),
    ("20201646", "C"),
    ("20203070", "C"),
    ("20203138", "C"),
]


class Command(BaseCommand):
    help = "تهيئة فئات الموردين وطرق التنفيذ وعملية تجريبية بقائمة مورديها."

    def handle(self, *args, **options):
        for name in EXECUTION_METHODS:
            ExecutionMethod.objects.get_or_create(name=name)
        classes = {
            name: VendorClass.objects.get_or_create(name=name)[0] for name in VENDOR_CLASSES
        }

        vendors = {}
        for row in VENDORS:
            emails = row["emails"] + ["", "", ""]
            vendor, _ = Vendor.objects.get_or_create(
                supplier_id=row["supplier_id"],
                defaults={
                    "name_ar": row["name_ar"],
                    "mobile": row["mobile"],
                    "email": emails[0][:120],
                    "email_2": emails[1][:120],
                    "email_3": emails[2][:120],
                    "address": row["address"][:255],
                },
            )
            vendors[row["supplier_id"]] = vendor

        staff = {
            name: StaffMember.objects.get_or_create(name=name)[0] for name in STAFF
        }

        operation = TaskRequest.objects.order_by("id").first()
        created = 0
        if operation is None:
            region, _ = Region.objects.get_or_create(name="الأسكندرية")
            operation = TaskRequest.objects.create(
                received_date=date(2026, 1, 12),
                statement="شراء مهمات برادة ولحام مشروع رأس غفار ١٠٠١٧/٧٨/١٧٠٩١/١٧٠٧٩",
                estimated_value=Decimal("329000.00"),
                currency=Currency.objects.filter(name__contains="جنيه").first(),
                project=Project.objects.filter(code="999").first(),
                requesting_entity=RequestingEntity.objects.filter(name="المشروعات").first(),
                file_administration=FileAdministration.objects.filter(
                    name="المشتريات المحلية"
                ).first(),
                execution_method=ExecutionMethod.objects.filter(
                    name="مناقصة محدودة"
                ).first(),
                region=region,
                vendors_list_due=date(2026, 1, 20),
                vendors_list_approval_date=date(2026, 1, 25),
                items_due=date(2026, 2, 10),
            )

        self._fill_cycle(operation, staff)

        for supplier_id, class_name in LINKS:
            vendor = vendors.get(supplier_id)
            if vendor is None:
                continue
            _, was_created = OperationVendor.objects.get_or_create(
                task_request=operation,
                vendor=vendor,
                defaults={"vendor_class": classes[class_name]},
            )
            created += int(was_created)

        self.stdout.write(
            self.style.SUCCESS(
                f"تمت تهيئة العملية {operation.number} مع {created} موردًا على قائمتها."
            )
        )

    def _fill_cycle(self, operation, staff):
        """املأ حقول دورة المناقصة الناقصة على العملية."""
        cycle = {
            "executor": staff["أحمد هاني"],
            "follower": staff["أيهاب أحمد"],
            "committee_type": "لجنة البت الفنى والمالى",
            "tender_days": 21,
            "budget": Decimal("350000.00"),
            "purchase_order_status": "لم يصدر أمر توريد",
            "sap_no": "4500012345",
            "maker_name": "أحمد هاني",
            "technical_specs": "توريد مهمات برادة ولحام طبقاً للمواصفات الفنية المرفقة بطلب المهمات.",
            "request_image": "طلب المهمات - ممسوح ضوئياً.pdf",
            "execution_notes": "يتم التسليم على مخزن الإسكندرية بعد اعتماد أمر التوريد.",
            "followup_notes": "متابعة مواعيد التوريد مع المورد أسبوعياً.",
            "request_notes": "القائمة معتمدة من الجهة الطالبة.",
            "tender_issue_date": date(2026, 1, 15),
            "technical_opening_date": date(2026, 2, 5),
            "offers_sent_date": date(2026, 2, 10),
            "technical_report_date": date(2026, 2, 18),
            "financial_opening_date": date(2026, 2, 25),
            "committee_review_date": date(2026, 3, 2),
            "committee_approval_date": date(2026, 3, 5),
            "execution_due": date(2026, 4, 15),
            "list_prepared_date": date(2026, 1, 13),
            "list_sent_requester_date": date(2026, 1, 14),
            "list_sent_bd_date": date(2026, 1, 14),
            "list_approved_requester_date": date(2026, 1, 19),
            "list_approved_bd_date": date(2026, 1, 18),
            "followup_due": date(2026, 4, 20),
        }
        changed = []
        for field, value in cycle.items():
            if getattr(operation, field):
                continue
            setattr(operation, field, value)
            changed.append(field)
        if changed:
            operation.save(update_fields=changed)
