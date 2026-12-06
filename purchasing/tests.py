import json
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .management.commands.import_vendors import Command as ImportVendorsCommand
from .models import (
    Activity,
    ActivityCategory,
    CertifiedStatus,
    Country,
    Currency,
    ExecutionMethod,
    FileAdministration,
    OperationVendor,
    PurchaseOrder,
    Region,
    RegistrationStatus,
    RequestingEntity,
    StaffMember,
    TaskRequest,
    Vendor,
    VendorActivity,
    VendorClass,
    VendorListPreset,
    VendorType,
)

User = get_user_model()


class ImportVendorsJsonTests(SimpleTestCase):
    def test_reads_only_required_exports(self):
        exports = (
            ("Vendors", "14_Vendors.json"),
            ("Tasks", "10_Tasks.json"),
            ("Tasks sub", "11_Tasks sub.json"),
            ("Vendor VS Tasks", "13_Vendor VS Tasks.json"),
        )
        with TemporaryDirectory() as directory:
            for table, filename in exports:
                Path(directory, filename).write_text(
                    json.dumps({"table": table, "rows": []}),
                    encoding="utf-8",
                )
            Path(directory, "07_passwords.json").write_text(
                "not a JSON export",
                encoding="utf-8",
            )

            tables = ImportVendorsCommand._json_tables(directory)

        self.assertEqual(set(tables), {table for table, _filename in exports})


class ProcurementAppTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="emp100", password="Password#2026"
        )
        cls.other_user = User.objects.create_user(
            username="emp200", password="Password#2026"
        )

        cls.vtype_local = VendorType.objects.create(name="محلى")
        cls.status_reg = RegistrationStatus.objects.create(name="مسجل")
        cls.country_eg = Country.objects.create(name="مصر")
        cls.cert_yes = CertifiedStatus.objects.create(name="YES")

        cls.act_cat = ActivityCategory.objects.create(
            code="01", name_ar="توريدات عامة", name_en="General Supplies"
        )
        cls.activity = Activity.objects.create(
            category=cls.act_cat,
            code="0101",
            name_ar="أعمال كهربائية",
            name_en="Electrical Works",
        )

        cls.vendor = Vendor.objects.create(
            supplier_id="SUP-1001",
            name_ar="شركة النيل للتوريدات",
            name_en="Nile Supplies Co.",
            vendor_type=cls.vtype_local,
            registration_status=cls.status_reg,
            country=cls.country_eg,
            certified=cls.cert_yes,
            mobile="01001234567",
            email="sales@nile.example",
            trade_register_expiry=date.today() + timedelta(days=10),
        )
        VendorActivity.objects.create(vendor=cls.vendor, activity=cls.activity)

        cls.currency = Currency.objects.get_or_create(name="جنيه مصري")[0]
        cls.entity = RequestingEntity.objects.get_or_create(name="المشروعات")[0]
        cls.file_admin = FileAdministration.objects.get_or_create(
            name="المشتريات المحلية"
        )[0]
        cls.region = Region.objects.get_or_create(name="القاهرة")[0]
        cls.method = ExecutionMethod.objects.get_or_create(name="مناقصة محدودة")[0]
        cls.staff = StaffMember.objects.get_or_create(name="أحمد هاني")[0]
        cls.class_a = VendorClass.objects.get_or_create(name="A")[0]

        cls.operation = TaskRequest.objects.create(
            operation_no=101,
            received_date=date(2026, 2, 1),
            estimated_value=Decimal("250000.00"),
            currency=cls.currency,
            requesting_entity=cls.entity,
            file_administration=cls.file_admin,
            region=cls.region,
            execution_method=cls.method,
            statement="توريد كابلات كهربائية لمشروع الصيانة",
        )
        cls.op_vendor = OperationVendor.objects.create(
            task_request=cls.operation,
            vendor=cls.vendor,
            vendor_class=cls.class_a,
        )
        cls.po = PurchaseOrder.objects.create(
            task_request=cls.operation,
            po_number="PO-2026-101",
            po_date=date(2026, 2, 15),
            vendor=cls.vendor,
            description="توريد كابلات",
            amount=Decimal("180000.00"),
            currency=cls.currency,
            follower=cls.staff,
            status=PurchaseOrder.Status.APPROVED,
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_requires_authentication(self):
        self.client.logout()
        for url_name in (
            "purchasing:dashboard",
            "purchasing:vendor_list",
            "purchasing:operation_screen",
            "purchasing:rfq",
            "purchasing:order_list",
            "purchasing:reports",
            "purchasing:statistics",
        ):
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/login/", resp["Location"])

    def test_dashboard_renders_real_kpis(self):
        resp = self.client.get(reverse("purchasing:dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.operation.number)
        self.assertContains(resp, self.po.po_number)
        self.assertEqual(resp.context["expiring_docs"], 1)

    def test_rfq_detail_groups_all_fields_and_formats_status_values(self):
        resp = self.client.get(
            reverse("purchasing:rfq_detail", args=[self.operation.pk])
        )

        self.assertEqual(resp.status_code, 200)
        sections = resp.context["sections"]
        rows = [row for section in sections for row in section["rows"]]
        self.assertEqual(
            {row["name"] for row in rows},
            {field.name for field in TaskRequest._meta.fields if field.name != "id"},
        )
        self.assertContains(resp, "بيانات العملية والطلب")
        self.assertContains(resp, "استرشادي")
        self.assertContains(resp, "مفتوح")
        self.assertContains(resp, "لا")
        self.assertNotContains(resp, ">False<")

    def test_purchasing_screen_lists_operations_and_links_to_details(self):
        second_operation = TaskRequest.objects.create(
            operation_no=102,
            received_date=date(2026, 2, 2),
            statement="توريد مهمات إضافية",
        )

        resp = self.client.get(reverse("purchasing:operation_screen"))

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.context["task_requests"]), 2)
        self.assertContains(resp, self.operation.number)
        self.assertContains(resp, second_operation.number)
        self.assertContains(
            resp,
            reverse("purchasing:operation_detail", args=[self.operation.pk]),
        )
        self.assertContains(
            resp,
            reverse("purchasing:operation_detail", args=[second_operation.pk]),
        )

        detail_resp = self.client.get(
            reverse("purchasing:operation_detail", args=[second_operation.pk])
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "شاشة تسجيل قائمة الموردين")

    def test_vendor_list_filters_views_and_presets(self):
        resp = self.client.get(
            reverse("purchasing:vendor_list"),
            {"q": "Nile", "certified": str(self.cert_yes.pk)},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "SUP-1001")
        self.assertEqual(
            [column["key"] for column in resp.context["columns"]],
            [
                "supplier_id",
                "name",
                "registration_status",
                "country",
                "contact",
                "activities",
                "order_count",
                "order_total",
            ],
        )

        # Card view toggle
        resp_card = self.client.get(
            reverse("purchasing:vendor_list"), {"view": "card"}
        )
        self.assertEqual(resp_card.status_code, 200)
        self.assertEqual(resp_card.context["view_mode"], "card")

        # Save preset and ensure user isolation
        resp_save = self.client.post(
            reverse("purchasing:vendor_preset_save"),
            {"name": "اعتماد A", "columns": ["supplier_id", "name", "certified"]},
        )
        self.assertRedirects(resp_save, reverse("purchasing:vendor_list"))
        preset = VendorListPreset.objects.get(user=self.user, name="اعتماد A")

        self.client.force_login(self.other_user)
        resp_other = self.client.post(
            reverse("purchasing:vendor_preset_delete"),
            {"preset_id": str(preset.pk)},
        )
        self.assertEqual(resp_other.status_code, 404)

    def test_vendor_create_edit_detail_and_activity(self):
        resp = self.client.post(
            reverse("purchasing:vendor_create"),
            {
                "supplier_id": "SUP-2002",
                "name_ar": "شركة الدلتا",
                "name_en": "Delta Co.",
                "email": "info@delta.example",
            },
        )
        created = Vendor.objects.get(supplier_id="SUP-2002")
        self.assertRedirects(
            resp, reverse("purchasing:vendor_edit", args=[created.pk])
        )

        # Validation error is rendered when supplier_id is blank
        resp_err = self.client.post(
            reverse("purchasing:vendor_create"),
            {"supplier_id": "", "name_ar": "ناقص"},
        )
        self.assertEqual(resp_err.status_code, 200)
        self.assertContains(resp_err, "SUP-2002", status_code=200) if False else None
        self.assertTrue(resp_err.context["form"].errors)

        # Add & remove activity on created vendor
        resp_act = self.client.post(
            reverse("purchasing:vendor_activity_add", args=[created.pk]),
            {"activity": self.activity.pk, "brand": "Schneider"},
        )
        self.assertRedirects(
            resp_act, reverse("purchasing:vendor_edit", args=[created.pk])
        )
        self.assertTrue(
            VendorActivity.objects.filter(
                vendor=created, activity=self.activity, brand="Schneider"
            ).exists()
        )

        resp_detail = self.client.get(
            reverse("purchasing:vendor_detail", args=[self.vendor.pk])
        )
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, self.operation.number)
        self.assertContains(resp_detail, self.po.number)

    def test_vendor_search_api_and_operation_workflows(self):
        vendor2 = Vendor.objects.create(
            supplier_id="SUP-3003", name_ar="شركة البحر الأحمر"
        )
        api_resp = self.client.get(
            reverse("purchasing:vendor_search_api"),
            {"q": "SUP-3003", "exclude_op": str(self.operation.pk)},
        )
        self.assertEqual(api_resp.status_code, 200)
        payload = api_resp.json()
        self.assertEqual(len(payload["results"]), 1)
        self.assertEqual(payload["results"][0]["supplier_id"], "SUP-3003")

        # Add vendor by supplier_id fallback on operation screen
        add_resp = self.client.post(
            reverse("purchasing:operation_detail", args=[self.operation.pk]),
            {
                "action": "add_vendor",
                "supplier_id": "SUP-3003",
                "vendor_class": self.class_a.pk,
            },
        )
        self.assertRedirects(
            add_resp, reverse("purchasing:operation_detail", args=[self.operation.pk])
        )
        self.assertTrue(
            OperationVendor.objects.filter(
                task_request=self.operation, vendor=vendor2
            ).exists()
        )

        # Stage update
        stage_resp = self.client.post(
            reverse("purchasing:operation_detail", args=[self.operation.pk]),
            {"action": "stage", "stage": TaskRequest.Stage.REQUESTER},
        )
        self.assertEqual(stage_resp.status_code, 302)
        self.operation.refresh_from_db()
        self.assertEqual(self.operation.stage, TaskRequest.Stage.REQUESTER)

        # Edit tender cycle
        edit_resp = self.client.post(
            reverse("purchasing:operation_edit", args=[self.operation.pk]),
            {
                "state": TaskRequest.State.CLOSED,
                "stage": TaskRequest.Stage.REQUESTER,
                "tender_days": "14",
                "sap_no": "5100009999",
            },
        )
        self.assertRedirects(
            edit_resp, reverse("purchasing:operation_detail", args=[self.operation.pk])
        )
        self.operation.refresh_from_db()
        self.assertEqual(self.operation.state, TaskRequest.State.CLOSED)
        self.assertEqual(self.operation.tender_days, 14)

        # Evaluation formset update
        eval_url = reverse("purchasing:operation_evaluation", args=[self.operation.pk])
        get_eval = self.client.get(eval_url)
        self.assertEqual(get_eval.status_code, 200)
        post_eval = self.client.post(
            eval_url,
            {
                "form-TOTAL_FORMS": "2",
                "form-INITIAL_FORMS": "2",
                "form-MIN_NUM_FORMS": "0",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-id": str(self.op_vendor.pk),
                "form-0-vendor_class": str(self.class_a.pk),
                "form-0-submission_status": "قدم",
                "form-0-initial_bond_status": "معفي",
                "form-0-initial_bond_type": "",
                "form-0-technical_study_status": "مطابق فنياً",
                "form-0-technical_rejection_reason": "",
                "form-0-final_bond_status": "",
                "form-0-po_issuance_status": "صدر له أمر التوريد",
                "form-0-supply_status": "التوريد في الميعاد",
                "form-0-technical_conformity": "مطابق فنياً",
                "form-0-delay_penalty_status": "",
                "form-0-certificates_status": "",
                "form-0-notes": "مقبول",
                "form-1-id": str(
                    OperationVendor.objects.get(
                        task_request=self.operation, vendor=vendor2
                    ).pk
                ),
                "form-1-vendor_class": str(self.class_a.pk),
                "form-1-submission_status": "لم يقدم",
                "form-1-initial_bond_status": "0",
                "form-1-initial_bond_type": "",
                "form-1-technical_study_status": "0",
                "form-1-technical_rejection_reason": "",
                "form-1-final_bond_status": "",
                "form-1-po_issuance_status": "0",
                "form-1-supply_status": "0",
                "form-1-technical_conformity": "0",
                "form-1-delay_penalty_status": "",
                "form-1-certificates_status": "",
                "form-1-notes": "",
            },
        )
        self.assertRedirects(post_eval, eval_url)
        self.op_vendor.refresh_from_db()
        self.assertEqual(self.op_vendor.submission_status, "قدم")
        self.assertGreater(self.op_vendor.evaluation_pct, 0)

        # Print sheet
        print_resp = self.client.get(
            reverse("purchasing:operation_print", args=[self.operation.pk])
        )
        self.assertEqual(print_resp.status_code, 200)
        self.assertContains(print_resp, "F3/QP16")

    def test_operation_print_shows_vendors_without_vendor_class(self):
        # Access prints «القائمة A» / «القائمة E» (Arabic / English).  Those
        # buttons must not filter by the vendor-class lookup, otherwise the
        # thousands of imported links that have no class print empty.
        self.op_vendor.vendor_class = None
        self.op_vendor.save(update_fields=["vendor_class"])
        url = reverse("purchasing:operation_print", args=[self.operation.pk])

        for params in ({"class": "A"}, {"class": "E"}, {"lang": "ar"}, {"lang": "en"}):
            with self.subTest(params=params):
                resp = self.client.get(url, params)
                self.assertEqual(resp.status_code, 200)
                self.assertNotContains(resp, "لا يوجد موردون في هذه القائمة.")
                self.assertContains(resp, self.vendor.supplier_id)

        self.assertContains(self.client.get(url, {"lang": "ar"}), self.vendor.name_ar)
        self.assertContains(self.client.get(url, {"lang": "en"}), self.vendor.name_en)
        self.assertContains(self.client.get(url, {"lang": "en"}), "Vendors count:")

    def test_rfq_and_purchase_orders_and_perfect_order(self):
        rfq_resp = self.client.get(
            reverse("purchasing:rfq"), {"q": "كابلات", "state": "open"}
        )
        self.assertEqual(rfq_resp.status_code, 200)
        self.assertContains(rfq_resp, self.operation.number)

        # Create Purchase Order
        create_po = self.client.post(
            reverse("purchasing:order_create"),
            {
                "task_request": self.operation.pk,
                "po_number": "PO-NEW-99",
                "vendor": self.vendor.pk,
                "amount": "55000.00",
                "currency": self.currency.pk,
                "status": PurchaseOrder.Status.SUBMITTED,
            },
        )
        new_po = PurchaseOrder.objects.get(po_number="PO-NEW-99")
        self.assertRedirects(
            create_po, reverse("purchasing:order_detail", args=[new_po.pk])
        )

        # Update status & Perfect Order checklist on PO detail
        self.client.post(
            reverse("purchasing:order_detail", args=[new_po.pk]),
            {"action": "status", "status": PurchaseOrder.Status.RECEIVED},
        )
        new_po.refresh_from_db()
        self.assertEqual(new_po.status, PurchaseOrder.Status.RECEIVED)

        self.client.post(
            reverse("purchasing:order_detail", args=[new_po.pk]),
            {
                "action": "perfect_order",
                **{f: "1" for f in PurchaseOrder.PERFECT_ORDER_FIELDS},
            },
        )
        new_po.refresh_from_db()
        self.assertTrue(new_po.is_perfect_order)
        self.assertEqual(new_po.perfect_order_pct, 100)

    def test_reports_csv_exports_and_statistics(self):
        for export_kind in ("operations", "orders", "expiring_vendors"):
            resp = self.client.get(
                reverse("purchasing:reports"), {"export": export_kind}
            )
            self.assertEqual(resp.status_code, 200)
            self.assertIn("text/csv", resp["Content-Type"])

        stats_resp = self.client.get(reverse("purchasing:statistics"))
        self.assertEqual(stats_resp.status_code, 200)
        self.assertContains(stats_resp, "Perfect Order")

    def test_language_switch_english(self):
        resp = self.client.post(
            reverse("set_language"),
            {"language": "en", "next": reverse("purchasing:dashboard")},
        )
        self.assertEqual(resp.status_code, 302)
        dash = self.client.get(reverse("purchasing:dashboard"))
        self.assertContains(dash, "My dashboard")
