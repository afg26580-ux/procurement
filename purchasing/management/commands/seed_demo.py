from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from purchasing.models import PurchaseOrder, Vendor


class Command(BaseCommand):
    help = "إنشاء موردين وأوامر شراء تجريبية (يمكن تشغيله أكثر من مرة بأمان)."

    def handle(self, *args, **options):
        if PurchaseOrder.objects.exists():
            self.stdout.write("البيانات التجريبية موجودة بالفعل، لا يوجد ما يُضاف.")
            return

        vendors = {}
        for supplier_id, name, email, phone in [
            ("DEMO-0001", "مؤسسة نورث ويند للتوريدات", "sales@northwind.example", "+1 555 0101"),
            ("DEMO-0002", "شركة أكمي الصناعية", "orders@acme.example", "+1 555 0142"),
            ("DEMO-0003", "شركة بلوبيك للخدمات اللوجستية", "hello@bluepeak.example", "+1 555 0198"),
        ]:
            vendor, _ = Vendor.objects.get_or_create(
                supplier_id=supplier_id,
                defaults={"name_en": name, "name_ar": name, "email": email, "phone": phone},
            )
            vendors[name] = vendor

        today = date.today()
        demo_orders = [
            ("مؤسسة نورث ويند للتوريدات", "كراسي مكتب وأذرع شاشات", "1850.00",
             PurchaseOrder.Status.DRAFT, today + timedelta(days=14)),
            ("شركة أكمي الصناعية", "مواد تغليف، توريد الربع الأخير", "4320.50",
             PurchaseOrder.Status.SUBMITTED, today + timedelta(days=7)),
            ("شركة بلوبيك للخدمات اللوجستية", "شحن الشحنة الواردة", "975.00",
             PurchaseOrder.Status.APPROVED, today + timedelta(days=3)),
            ("مؤسسة نورث ويند للتوريدات", "مستلزمات الطابعات", "240.75",
             PurchaseOrder.Status.RECEIVED, today - timedelta(days=10)),
            ("شركة أكمي الصناعية", "قفازات ونظارات أمان", "612.00",
             PurchaseOrder.Status.CANCELLED, today - timedelta(days=20)),
        ]

        for vendor_name, description, amount, status, needed_by in demo_orders:
            PurchaseOrder.objects.create(
                vendor=vendors[vendor_name],
                description=description,
                amount=Decimal(amount),
                status=status,
                needed_by=needed_by,
            )

        self.stdout.write(self.style.SUCCESS(f"تمت إضافة {len(demo_orders)} أمر شراء."))
