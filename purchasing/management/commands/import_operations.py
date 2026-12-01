"""Import operations, lookups, vendor-operation evaluations, and purchase orders
from the exported Microsoft Access JSON tables in ``resources_content/access/data``.

Safe to re-run: records are matched by source IDs or natural keys.

Usage:
    PYTHONPATH=.pylibs python3 manage.py import_operations
"""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from purchasing.management.commands.import_vendors import (
    as_date,
    as_decimal,
    is_true,
    supplier_key,
    text,
)
from purchasing.models import (
    Client,
    CostCenter,
    Currency,
    ExecutionMethod,
    FileAdministration,
    LocationCode,
    OperationVendor,
    Project,
    PurchaseOrder,
    Region,
    RequestingEntity,
    StaffMember,
    TaskReceiver,
    TaskRequest,
    Vendor,
    VendorClass,
)


class Command(BaseCommand):
    help = "Load operations, lookups, evaluations, and purchase orders from Access JSON exports."

    def add_arguments(self, parser):
        parser.add_argument(
            "--json-dir",
            default="resources_content/access/data",
            help="Directory containing Access JSON exports.",
        )

    @staticmethod
    def _load_tables(directory):
        tables = {}
        for path in sorted(Path(directory).glob("*.json")):
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, list):
                payload = payload[0]
            tables[payload["table"]] = payload["rows"]
        return tables

    @staticmethod
    def _name_lookup(model, values):
        clean = {v for v in values if v}
        existing = {obj.name: obj for obj in model.objects.all()}
        missing = [model(name=v) for v in sorted(clean) if v not in existing]
        if missing:
            model.objects.bulk_create(missing, ignore_conflicts=True)
        return {obj.name: obj for obj in model.objects.all()}

    @staticmethod
    def _int_or_none(value):
        if value in (None, ""):
            return None
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None

    def handle(self, *args, **options):
        json_dir = options["json_dir"]
        tables = self._load_tables(json_dir)

        client_rows = tables.get("Client Code", [])
        cost_rows = tables.get("Cost Center", [])
        location_rows = tables.get("Location Code", [])
        project_rows = tables.get("Project Code", [])
        data_rows = tables.get("Data", [])
        op_rows = tables.get("Oprations", [])
        po_rows = tables.get("Perchase Orders", [])
        vo_rows = tables.get("Vendor Opration", [])

        with transaction.atomic():
            clients = self._load_code_table(
                Client, client_rows, "Client code", "Client name"
            )
            cost_centers = self._load_code_table(
                CostCenter, cost_rows, "Cost code", "Cost name"
            )
            locations = self._load_code_table(
                LocationCode, location_rows, "Location code", "Location name"
            )
            projects = self._load_code_table(
                Project, project_rows, "project code", "project name"
            )

            currencies = self._name_lookup(
                Currency,
                [text(r.get("العملة"), 40) for r in op_rows + po_rows],
            )
            entities = self._name_lookup(
                RequestingEntity,
                [text(r.get("الجهة الطالبة"), 120) for r in op_rows + data_rows],
            )
            file_admins = self._name_lookup(
                FileAdministration,
                [text(r.get("إدارة الملف"), 120) for r in op_rows],
            )
            exec_methods = self._name_lookup(
                ExecutionMethod,
                [text(r.get("طريقة التنفيذ"), 80) for r in op_rows],
            )
            regions = self._name_lookup(
                Region,
                [text(r.get("المنطقة"), 120) for r in op_rows],
            )
            receivers = self._name_lookup(
                TaskReceiver,
                [text(r.get("مستلم طلب المهمات"), 120) for r in op_rows],
            )
            staff_names = []
            for r in op_rows:
                staff_names.append(text(r.get("أسم المنفذ"), 120))
                staff_names.append(text(r.get("أسم المتابع"), 120))
            for r in po_rows:
                staff_names.append(text(r.get("أسم المتابع"), 120))
            for r in data_rows:
                staff_names.append(text(r.get("إسم المشتري"), 120))
                staff_names.append(text(r.get("المتابعة"), 120))
            staff = self._name_lookup(StaffMember, staff_names)

            for name in ("A", "B", "C", "D"):
                VendorClass.objects.get_or_create(name=name)

            lookups = {
                "clients": clients,
                "cost_centers": cost_centers,
                "locations": locations,
                "projects": projects,
                "currencies": currencies,
                "entities": entities,
                "file_admins": file_admins,
                "exec_methods": exec_methods,
                "regions": regions,
                "receivers": receivers,
                "staff": staff,
            }

            ops_by_no = self._load_operations(op_rows, lookups)
            self.stdout.write(f"  operations (TaskRequest): {TaskRequest.objects.count()}")

            vo_count = self._load_vendor_operations(vo_rows, ops_by_no)
            self.stdout.write(f"  operation-vendor links: {vo_count}")

            po_count = self._load_purchase_orders(po_rows, ops_by_no, lookups)
            self.stdout.write(f"  purchase orders: {po_count}")

        self.stdout.write(self.style.SUCCESS("Operations and POs imported."))

    def _load_code_table(self, model, rows, code_col, name_col):
        has_note = any(f.name == "note" for f in model._meta.fields)
        for row in rows:
            code = text(row.get(code_col), 30)
            if not code:
                continue
            defaults = {"name": text(row.get(name_col), 180)}
            if has_note:
                defaults["note"] = text(row.get("note"), 255)
            model.objects.update_or_create(code=code, defaults=defaults)
        return {obj.code: obj for obj in model.objects.all()}

    def _load_operations(self, rows, lookups):
        existing_by_source = {
            obj.source_all_id: obj
            for obj in TaskRequest.objects.filter(source_all_id__isnull=False)
        }
        used_numbers = set(TaskRequest.objects.values_list("number", flat=True))

        to_create = []
        to_update = []
        update_fields = [
            "operation_no",
            "year",
            "received_date",
            "estimated_value",
            "currency",
            "customer_code",
            "client",
            "cost_center",
            "project",
            "requesting_entity",
            "region_code",
            "location",
            "region",
            "file_administration",
            "receiver",
            "list_executor",
            "purchasing_department",
            "statement",
            "notes",
            "execution_method",
            "vendors_list_due",
            "vendors_list_approval_date",
            "state",
            "executor",
            "follower",
            "tender_days",
            "budget",
            "purchase_order_status",
            "sap_no",
            "maker_name",
            "general_supplies",
            "technical_specs",
            "request_image",
            "execution_notes",
            "followup_notes",
            "request_notes",
            "tender_issue_date",
            "technical_opening_date",
            "offers_sent_date",
            "technical_report_date",
            "financial_opening_date",
            "committee_review_date",
            "committee_approval_date",
            "execution_due",
            "list_prepared_date",
            "list_sent_requester_date",
            "list_sent_bd_date",
            "list_approved_requester_date",
            "list_approved_bd_date",
            "followup_due",
        ]

        for row in rows:
            source_all_id = self._int_or_none(row.get("ALL"))
            if source_all_id is None:
                continue
            op_no = self._int_or_none(row.get("رقم العملية"))
            year = text(row.get("العام"), 10) or "2026"
            received = as_date(row.get("تاريخ إستلام طلب المهمات")) or date(2026, 1, 1)
            est = as_decimal(row.get("إجمالى القيمة التقديرية"))
            if est is None or est < 0:
                est = Decimal("0.00")

            client_code = text(row.get("Client Code"), 30)
            cost_code = text(row.get("Cost code"), 30)
            proj_code = text(row.get("project code"), 30)
            loc_code = text(row.get("Location Code"), 30)
            raw_state = text(row.get("الموقف العام"), 20).lower()
            state = (
                TaskRequest.State.OPEN
                if raw_state in ("open", "")
                else TaskRequest.State.CLOSED
            )

            attrs = {
                "operation_no": op_no,
                "year": year,
                "received_date": received,
                "estimated_value": est,
                "currency": lookups["currencies"].get(text(row.get("العملة"), 40)),
                "customer_code": client_code,
                "client": lookups["clients"].get(client_code),
                "cost_center": lookups["cost_centers"].get(cost_code),
                "project": lookups["projects"].get(proj_code),
                "requesting_entity": lookups["entities"].get(
                    text(row.get("الجهة الطالبة"), 120)
                ),
                "region_code": loc_code,
                "location": lookups["locations"].get(loc_code),
                "region": lookups["regions"].get(text(row.get("المنطقة"), 120)),
                "file_administration": lookups["file_admins"].get(
                    text(row.get("إدارة الملف"), 120)
                ),
                "receiver": lookups["receivers"].get(
                    text(row.get("مستلم طلب المهمات"), 120)
                ),
                "list_executor": text(row.get("منفذ سجل الموردين"), 120),
                "purchasing_department": text(row.get("Purchasing department"), 120),
                "statement": text(row.get("بيان المهمات"), 4000),
                "notes": text(row.get("ملاحظات"), 4000),
                "execution_method": lookups["exec_methods"].get(
                    text(row.get("طريقة التنفيذ"), 80)
                ),
                "vendors_list_due": as_date(row.get("تاريخ تسليم قائمة الموردين")),
                "vendors_list_approval_date": as_date(row.get("تاريخ إعتماد القائمة")),
                "state": state,
                "executor": lookups["staff"].get(text(row.get("أسم المنفذ"), 120)),
                "follower": lookups["staff"].get(text(row.get("أسم المتابع"), 120)),
                "tender_days": self._int_or_none(row.get("مدة الطرح بالايام")),
                "budget": as_decimal(row.get("الموازنة")),
                "purchase_order_status": text(row.get("موقف أمر التوريد"), 80),
                "sap_no": text(row.get("SAP NO"), 60),
                "maker_name": text(row.get("Maker Name"), 120),
                "general_supplies": is_true(row.get("توريدات عمومية")),
                "technical_specs": text(row.get("المواصفات الفنية"), 4000),
                "request_image": text(row.get("صورة من طلب المهمات"), 255),
                "execution_notes": text(row.get("ملاحظات تنفيذ"), 4000),
                "followup_notes": text(row.get("ملاحظات متابعة"), 4000),
                "request_notes": text(row.get("ملاحظات طلبات"), 4000),
                "tender_issue_date": as_date(row.get("تاريخ الطرح")),
                "technical_opening_date": as_date(row.get("تاريخ الفض الفنى")),
                "offers_sent_date": as_date(
                    row.get("تاريخ إرسال العروض للجهة الطالبة")
                ),
                "technical_report_date": as_date(
                    row.get("تاريخ التقرير الفنى النهائى")
                ),
                "financial_opening_date": as_date(row.get("تاريخ الفض المالى")),
                "committee_review_date": as_date(
                    row.get("تاريخ العرض على لجنة البت")
                ),
                "committee_approval_date": as_date(
                    row.get("تاريخ إعتماد لجنة البت")
                ),
                "execution_due": as_date(row.get("تاريخ تسليم التنفيذ")),
                "list_prepared_date": as_date(row.get("تاريخ اعداد القائمة")),
                "list_sent_requester_date": as_date(
                    row.get("تاريخ إرسال القائمة للجهة الطالبة")
                ),
                "list_sent_bd_date": as_date(
                    row.get("تاريخ إرسال القائمة للتنمية الاعمال")
                ),
                "list_approved_requester_date": as_date(
                    row.get("تاريخ إعتماد القائمة من الجهة الطالبة")
                ),
                "list_approved_bd_date": as_date(
                    row.get("تاريخ إعتماد القائمة من تنمية الاعمال")
                ),
                "followup_due": as_date(row.get("تاريخ تسليم المتابعة")),
            }

            if source_all_id in existing_by_source:
                obj = existing_by_source[source_all_id]
                for k, v in attrs.items():
                    setattr(obj, k, v)
                to_update.append(obj)
            else:
                base_num = (
                    f"{year}/{op_no:04d}" if op_no is not None else f"{year}/A{source_all_id}"
                )
                number = base_num
                if number in used_numbers:
                    number = f"{base_num}-{source_all_id}"
                used_numbers.add(number)
                to_create.append(
                    TaskRequest(
                        source_all_id=source_all_id,
                        number=number,
                        **attrs,
                    )
                )

        if to_create:
            TaskRequest.objects.bulk_create(to_create, batch_size=300)
        if to_update:
            TaskRequest.objects.bulk_update(to_update, update_fields, batch_size=300)

        ops_by_no = {}
        for op in TaskRequest.objects.filter(operation_no__isnull=False).order_by("id"):
            ops_by_no.setdefault(op.operation_no, op)
        return ops_by_no

    def _load_vendor_operations(self, rows, ops_by_no):
        vendor_ids = dict(Vendor.objects.values_list("supplier_id", "id"))
        links = {}
        for row in rows:
            op_no = self._int_or_none(row.get("رقم العملية"))
            op = ops_by_no.get(op_no)
            vendor_id = vendor_ids.get(supplier_key(row.get("Supplier ID")))
            if op is None or not vendor_id:
                continue
            links[(op.id, vendor_id)] = OperationVendor(
                task_request_id=op.id,
                vendor_id=vendor_id,
                serial_no=self._int_or_none(row.get("مسلسل")),
                submission_status=text(row.get("موقف التقدم"), 60),
                initial_bond_status=text(row.get("موقف التأمين الإبتدائى"), 60),
                initial_bond_type=text(row.get("نوع التأمين الإبتدائى"), 60),
                technical_study_status=text(row.get("موقف الدراسة الفنية"), 60),
                technical_rejection_reason=text(row.get("سبب الرفض الفنى"), 255),
                final_bond_status=text(row.get("موقف التأمين النهائى"), 60),
                po_issuance_status=text(row.get("موقف إصدار أمر التوريد"), 60),
                supply_status=text(row.get("موقف التوريد"), 60),
                technical_conformity=text(row.get("المطابقة الفنية"), 60),
                delay_penalty_status=text(row.get("موقف غرامة التأخير"), 60),
                certificates_status=text(row.get("موقف الشهادات"), 60),
                notes=text(row.get("ملاحظات"), 2000),
                year=text(row.get("العام"), 10),
            )

        OperationVendor.objects.bulk_create(
            links.values(),
            batch_size=500,
            update_conflicts=True,
            unique_fields=["task_request", "vendor"],
            update_fields=[
                "serial_no",
                "submission_status",
                "initial_bond_status",
                "initial_bond_type",
                "technical_study_status",
                "technical_rejection_reason",
                "final_bond_status",
                "po_issuance_status",
                "supply_status",
                "technical_conformity",
                "delay_penalty_status",
                "certificates_status",
                "notes",
                "year",
            ],
        )
        return len(links)

    def _load_purchase_orders(self, rows, ops_by_no, lookups):
        vendor_ids = dict(Vendor.objects.values_list("supplier_id", "id"))
        existing = {
            po.source_id: po
            for po in PurchaseOrder.objects.filter(source_id__isnull=False)
        }
        used_numbers = set(PurchaseOrder.objects.values_list("number", flat=True))

        to_create = []
        to_update = []
        update_fields = [
            "task_request",
            "po_number",
            "po_date",
            "vendor_id",
            "supplier_name",
            "description",
            "amount",
            "currency",
            "amount_egp",
            "amount_usd",
            "payment_method",
            "follower",
            "status",
            "needed_by",
            "lc_opening_date",
            "lc_receipt_date",
            "shipping_method",
            "supply_duration_days",
            "supply_start_date",
            "expected_delivery_date",
            "actual_delivery_date",
            "shipping_docs_date",
            "clearance_date",
            "addition_permit_no",
            "payment_request_date",
            "bond_refund_date",
            "supply_status",
            "check_no",
            "bank_name",
            "check_date",
            "delivery_location",
            "year",
            "sap_no",
            "po_image",
            "eval_items_supplied",
            "eval_quantity_ok",
            "eval_on_time",
            "eval_right_location",
            "eval_specs_ok",
            "eval_packing_ok",
            "eval_docs_complete",
        ]

        for row in rows:
            source_id = self._int_or_none(row.get("ID"))
            if source_id is None:
                continue
            op_no = self._int_or_none(row.get("رقم العملية"))
            task_request = ops_by_no.get(op_no)
            vendor_id = vendor_ids.get(supplier_key(row.get("Supplier ID")))
            po_number = text(row.get("رقم أمر التوريد"), 60)
            po_date = as_date(row.get("تاريخ أمر التوريد"))
            expected = as_date(row.get("التاريخ المتوقع للتوريد"))
            actual = as_date(row.get("تاريخ التوريد الفعلى"))
            permit = text(row.get("رقم إذن الإضافة"), 80)
            amount = as_decimal(row.get("قيمة أمر التوريد")) or Decimal("0.00")

            if actual or permit:
                status = PurchaseOrder.Status.RECEIVED
            elif po_date or po_number:
                status = PurchaseOrder.Status.APPROVED
            else:
                status = PurchaseOrder.Status.DRAFT

            attrs = {
                "task_request": task_request,
                "po_number": po_number,
                "po_date": po_date,
                "vendor_id": vendor_id,
                "supplier_name": text(row.get("أسم المورد"), 255),
                "description": text(row.get("بيان المهمات بامر التوريد"), 2000),
                "amount": amount,
                "currency": lookups["currencies"].get(text(row.get("العملة"), 40)),
                "amount_egp": as_decimal(row.get("المبلغ بالجنيه")),
                "amount_usd": as_decimal(row.get("المبلغ بالدولار")),
                "payment_method": text(row.get("طريقة الدفع"), 255),
                "follower": lookups["staff"].get(text(row.get("أسم المتابع"), 120)),
                "status": status,
                "needed_by": expected,
                "lc_opening_date": as_date(row.get("تاريخ فتح الإعتماد")),
                "lc_receipt_date": as_date(row.get("تاريخ إستلام الــ L / C")),
                "shipping_method": text(row.get("طريقة الشحن"), 120),
                "supply_duration_days": self._int_or_none(row.get("مدة التوريد")),
                "supply_start_date": as_date(row.get("بداية إحتساب مدة التوريد")),
                "expected_delivery_date": expected,
                "actual_delivery_date": actual,
                "shipping_docs_date": as_date(
                    row.get("تاريخ إستلام مستندات الشحن")
                ),
                "clearance_date": as_date(row.get("تاريخ التخليص")),
                "addition_permit_no": permit,
                "payment_request_date": as_date(row.get("تاريخ طلب الصرف")),
                "bond_refund_date": as_date(row.get("تاريخ رد التأمين")),
                "supply_status": text(row.get("موقف التوريد1"), 120),
                "check_no": text(row.get("رقم الشيك"), 60),
                "bank_name": text(row.get("أسم البنك"), 120),
                "check_date": as_date(row.get("تاريخ  الشيك")),
                "delivery_location": text(row.get("مكان التوريد"), 255),
                "year": text(row.get("العام"), 10) or "2026",
                "sap_no": text(row.get("SAP NO"), 120),
                "po_image": text(row.get("صورة امر التوريد"), 255),
                "eval_items_supplied": bool(row.get("تم توريد المهمان المطلوبة")),
                "eval_quantity_ok": bool(row.get("تم توريد الكمية المطلوبة")),
                "eval_on_time": bool(row.get("تم التوريد فى الموعد المحدد")),
                "eval_right_location": bool(row.get("تم التوريد فى المكان المحدد")),
                "eval_specs_ok": bool(row.get("تم التوريد مطابق للمواصفات")),
                "eval_packing_ok": bool(row.get("تعبئة أمر التوريد سليمة")),
                "eval_docs_complete": bool(
                    row.get("إكتمال مستندات العملية والفاتورة")
                    or row.get("إكتمال مستندات العملية و الفاتورة")
                ),
            }

            if source_id in existing:
                obj = existing[source_id]
                for k, v in attrs.items():
                    setattr(obj, k, v)
                to_update.append(obj)
            else:
                number = f"PO-2026-{source_id:04d}"
                if number in used_numbers:
                    number = f"PO-SRC-{source_id}"
                used_numbers.add(number)
                to_create.append(
                    PurchaseOrder(source_id=source_id, number=number, **attrs)
                )

        if to_create:
            PurchaseOrder.objects.bulk_create(to_create, batch_size=200)
        if to_update:
            PurchaseOrder.objects.bulk_update(to_update, update_fields, batch_size=200)
        return PurchaseOrder.objects.count()
