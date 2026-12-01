from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from purchasing.models import PurchaseOrder, Vendor


class Command(BaseCommand):
    help = "Create demo vendors and purchase orders (safe to run twice)."

    def handle(self, *args, **options):
        if PurchaseOrder.objects.exists():
            self.stdout.write("Demo data already present, nothing to seed.")
            return

        vendors = {}
        for supplier_id, name, email, phone in [
            ("DEMO-0001", "Northwind Supplies", "sales@northwind.example", "+1 555 0101"),
            ("DEMO-0002", "Acme Industrial", "orders@acme.example", "+1 555 0142"),
            ("DEMO-0003", "Bluepeak Logistics", "hello@bluepeak.example", "+1 555 0198"),
        ]:
            vendor, _ = Vendor.objects.get_or_create(
                supplier_id=supplier_id,
                defaults={"name_en": name, "name_ar": name, "email": email, "phone": phone},
            )
            vendors[name] = vendor

        today = date.today()
        demo_orders = [
            ("Northwind Supplies", "Office chairs and monitor arms", "1850.00",
             PurchaseOrder.Status.DRAFT, today + timedelta(days=14)),
            ("Acme Industrial", "Packaging materials, Q4 restock", "4320.50",
             PurchaseOrder.Status.SUBMITTED, today + timedelta(days=7)),
            ("Bluepeak Logistics", "Freight for inbound shipment", "975.00",
             PurchaseOrder.Status.APPROVED, today + timedelta(days=3)),
            ("Northwind Supplies", "Printer consumables", "240.75",
             PurchaseOrder.Status.RECEIVED, today - timedelta(days=10)),
            ("Acme Industrial", "Safety gloves and goggles", "612.00",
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

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(demo_orders)} purchase orders."))
