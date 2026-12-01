from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.utils.translation import gettext_lazy as _

from .models import (
    Activity,
    OperationVendor,
    PurchaseOrder,
    TaskRequest,
    Vendor,
    VendorActivity,
    VendorAgent,
    VendorContact,
)


class EmployeeLoginForm(AuthenticationForm):
    """Login form labelled the same way as the PMS Drive login page."""

    error_messages = {
        "invalid_login": _(
            "يرجى إدخال رقم موظف وكلمة مرور صحيحين. تنبيه: الحقلان حساسان لحالة الأحرف."
        ),
        "inactive": _("هذا الحساب غير نشط."),
    }

    username = forms.CharField(
        label=_("رقم الموظف"),
        widget=forms.TextInput(
            attrs={"placeholder": _("أدخل رقم الموظف"), "autofocus": True}
        ),
    )
    password = forms.CharField(
        label=_("كلمة المرور"),
        strip=False,
        widget=forms.PasswordInput(attrs={"placeholder": _("أدخل كلمة المرور")}),
    )


class PurchaseOrderForm(forms.ModelForm):
    """إنشاء وتعديل أمر التوريد وتقييم أمر التوريد المثالي (Perfect Order)."""

    DATE_FIELDS = (
        "po_date",
        "needed_by",
        "lc_opening_date",
        "lc_receipt_date",
        "supply_start_date",
        "expected_delivery_date",
        "actual_delivery_date",
        "shipping_docs_date",
        "clearance_date",
        "payment_request_date",
        "bond_refund_date",
        "check_date",
    )

    class Meta:
        model = PurchaseOrder
        fields = [
            "task_request",
            "po_number",
            "po_date",
            "vendor",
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
            "sap_no",
            "year",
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
            "eval_items_supplied",
            "eval_quantity_ok",
            "eval_on_time",
            "eval_right_location",
            "eval_specs_ok",
            "eval_packing_ok",
            "eval_docs_complete",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "po_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "needed_by": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "lc_opening_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "lc_receipt_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "supply_start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "expected_delivery_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "actual_delivery_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "shipping_docs_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "clearance_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "payment_request_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "bond_refund_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "check_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in self.DATE_FIELDS:
            self.fields[name].input_formats = ["%Y-%m-%d"]
        for field in self.fields.values():
            if isinstance(field, forms.ModelChoiceField):
                field.empty_label = _("بدون")

        # Keep full querysets for validation, but render a bounded list of recent
        # operations so the HTML payload stays fast even with thousands of rows.
        self.fields["task_request"].queryset = TaskRequest.objects.all()
        recent_ops = list(TaskRequest.objects.order_by("-received_date", "-id")[:100])
        selected_op = getattr(self.instance, "task_request", None) or kwargs.get(
            "initial", {}
        ).get("task_request")
        if selected_op and selected_op not in recent_ops:
            recent_ops.insert(0, selected_op)
        self.fields["task_request"].widget.choices = [("", _("بدون"))] + [
            (op.pk, str(op)) for op in recent_ops
        ]

        self.fields["vendor"].queryset = Vendor.objects.all()
        self.fields["vendor"].widget = forms.HiddenInput()

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount is not None and amount < 0:
            raise forms.ValidationError(_("لا يمكن أن يكون المبلغ سالبًا."))
        return amount


class VendorForm(forms.ModelForm):
    """شاشة إدخال/تعديل بيانات المورد — نسخة الويب من نموذج Access «شاشة التعديل»."""

    GROUPS = (
        (
            _("بيانات التسجيل"),
            [
                "supplier_id",
                "name_ar",
                "name_en",
                "vendor_type",
                "registration_status",
                "category",
                "country",
                "booklet_no",
                "committee_no",
                "committee_date",
                "committee",
                "free_zone",
                "certified",
                "legacy_status",
                "data_registrar",
                "sap_no",
                "cd_vendor",
                "agency_documents",
            ],
        ),
        (
            _("بيانات التواصل"),
            [
                "contact_person",
                "owner_name",
                "phone",
                "phone_2",
                "phone_3",
                "fax_1",
                "fax_2",
                "mobile",
                "mobile_2",
                "mobile_3",
                "email",
                "email_2",
                "email_3",
                "website",
                "address",
            ],
        ),
        (
            _("المستندات والتواريخ"),
            [
                "trade_register_no",
                "trade_register_expiry",
                "tax_card_no",
                "tax_card_expiry",
                "vat_no",
                "vat_expiry",
                "capital_amount",
                "capital_currency",
            ],
        ),
        (
            _("الوكيل"),
            [
                "agent_name",
                "agent_address",
                "agent_phone_1",
                "agent_phone_2",
                "agent_phone_3",
                "agent_fax_1",
                "agent_fax_2",
                "agent_fax_3",
                "agent_mobile_1",
                "agent_mobile_2",
                "agent_mobile_3",
                "agent_email_1",
                "agent_email_2",
                "agent_email_3",
            ],
        ),
        (
            _("الحالة والملاحظات"),
            [
                "registered_local",
                "registered_foreign",
                "suspended",
                "struck_off",
                "notes",
                "notes_special",
                "notes_2",
            ],
        ),
    )

    # Tab layout of the redesigned supplier screen.  Every field of the form
    # appears exactly once; the groups only control presentation order.
    TABS = (
        (
            _("البيانات الأساسية"),
            [
                "supplier_id",
                "name_ar",
                "name_en",
                "vendor_type",
                "category",
                "country",
            ],
        ),
        (
            _("بيانات التسجيل"),
            [
                "registration_status",
                "legacy_status",
                "certified",
                "registered_local",
                "registered_foreign",
                "suspended",
                "struck_off",
                "booklet_no",
                "committee_no",
                "committee_date",
                "committee",
                "free_zone",
                "data_registrar",
                "sap_no",
                "cd_vendor",
                "agency_documents",
            ],
        ),
        (
            _("المستندات والتواريخ"),
            [
                "trade_register_no",
                "trade_register_expiry",
                "tax_card_no",
                "tax_card_expiry",
                "vat_no",
                "vat_expiry",
                "capital_amount",
                "capital_currency",
            ],
        ),
        (
            _("جهات الاتصال"),
            [
                "contact_person",
                "owner_name",
                "phone",
                "phone_2",
                "phone_3",
                "fax_1",
                "fax_2",
                "mobile",
                "mobile_2",
                "mobile_3",
                "email",
                "email_2",
                "email_3",
                "website",
                "address",
            ],
        ),
        (
            _("الوكيل"),
            [
                "agent_name",
                "agent_address",
                "agent_phone_1",
                "agent_phone_2",
                "agent_phone_3",
                "agent_fax_1",
                "agent_fax_2",
                "agent_fax_3",
                "agent_mobile_1",
                "agent_mobile_2",
                "agent_mobile_3",
                "agent_email_1",
                "agent_email_2",
                "agent_email_3",
            ],
        ),
        (
            _("الملاحظات"),
            [
                "notes",
                "notes_special",
                "notes_2",
            ],
        ),
    )

    class Meta:
        model = Vendor
        fields = [
            "supplier_id",
            "name_ar",
            "name_en",
            "vendor_type",            "registration_status",
            "category",
            "country",
            "booklet_no",
            "committee_no",
            "committee_date",
            "committee",
            "free_zone",
            "certified",
            "legacy_status",
            "data_registrar",
            "sap_no",
            "cd_vendor",
            "agency_documents",
            "contact_person",
            "owner_name",
            "phone",
            "phone_2",
            "phone_3",
            "fax_1",
            "fax_2",
            "mobile",
            "mobile_2",
            "mobile_3",
            "email",
            "email_2",
            "email_3",
            "website",
            "address",
            "trade_register_no",
            "trade_register_expiry",
            "tax_card_no",
            "tax_card_expiry",
            "vat_no",
            "vat_expiry",
            "capital_amount",
            "capital_currency",
            "agent_name",
            "agent_address",
            "agent_phone_1",
            "agent_phone_2",
            "agent_phone_3",
            "agent_fax_1",
            "agent_fax_2",
            "agent_fax_3",
            "agent_mobile_1",
            "agent_mobile_2",
            "agent_mobile_3",
            "agent_email_1",
            "agent_email_2",
            "agent_email_3",
            "registered_local",
            "registered_foreign",
            "suspended",
            "struck_off",
            "notes",
            "notes_special",
            "notes_2",
        ]
        widgets = {
            "committee_date": forms.DateInput(attrs={"type": "date", "dir": "ltr"}, format="%Y-%m-%d"),
            "trade_register_expiry": forms.DateInput(attrs={"type": "date", "dir": "ltr"}, format="%Y-%m-%d"),
            "tax_card_expiry": forms.DateInput(attrs={"type": "date", "dir": "ltr"}, format="%Y-%m-%d"),
            "vat_expiry": forms.DateInput(attrs={"type": "date", "dir": "ltr"}, format="%Y-%m-%d"),
            "notes": forms.Textarea(attrs={"rows": 3}),
            "notes_special": forms.Textarea(attrs={"rows": 3}),
            "notes_2": forms.Textarea(attrs={"rows": 3}),
            "capital_amount": forms.NumberInput(attrs={"step": "0.01", "min": "0", "dir": "ltr"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in (
            "committee_date",
            "trade_register_expiry",
            "tax_card_expiry",
            "vat_expiry",
        ):
            self.fields[name].input_formats = ["%Y-%m-%d"]

    def clean_supplier_id(self):
        supplier_id = self.cleaned_data["supplier_id"].strip()
        if not supplier_id:
            raise forms.ValidationError(_("كود المورد مطلوب."))
        return supplier_id

    def groups(self):
        """(عنوان المجموعة، حقولها) لترتيب الشاشة كما في Access."""
        return [(title, [self[name] for name in names]) for title, names in self.GROUPS]

    def tabs(self):
        """(عنوان التبويب، حقوله) لشاشة المورد الجديدة."""
        return [(title, [self[name] for name in names]) for title, names in self.TABS]


class VendorActivityForm(forms.ModelForm):
    """تسجيل نشاط للمورد (شاشة الأنشطة داخل نموذج المورد)."""

    class Meta:
        model = VendorActivity
        fields = [
            "activity",
            "registration_type",
            "capacity",
            "brand",
            "origin_country",
            "origin",
            "original_factory",
            "notes",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["activity"].queryset = Activity.objects.select_related(
            "category"
        ).order_by("code")


class TaskRequestForm(forms.ModelForm):
    """The RFQ entry sheet: every list is a lookup table related to the record."""

    class Meta:
        model = TaskRequest
        fields = [
            "previous",
            "estimated_value",
            "currency",
            "received_date",
            "client",
            "customer_code",
            "cost_center",
            "project",
            "requesting_entity",
            "location",
            "region_code",
            "region",
            "file_administration",
            "execution_method",
            "receiver",
            "statement",
            "vendor_documents",
            "notes",
            "main_sector",
            "general_administration",
            "administration",
            "section",
        ]
        widgets = {
            "received_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "estimated_value": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "statement": forms.Textarea(attrs={"rows": 3}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["received_date"].input_formats = ["%Y-%m-%d"]
        for field in self.fields.values():
            if isinstance(field, forms.ModelChoiceField):
                field.empty_label = _("بدون")
        recent_prev = list(TaskRequest.objects.order_by("-received_date", "-id")[:100])
        if self.instance and self.instance.previous_id and self.instance.previous not in recent_prev:
            recent_prev.insert(0, self.instance.previous)
        self.fields["previous"].widget.choices = [("", _("بدون"))] + [
            (op.pk, str(op)) for op in recent_prev
        ]

    def clean_estimated_value(self):
        value = self.cleaned_data["estimated_value"]
        if value is not None and value < 0:
            raise forms.ValidationError(_("لا يمكن أن تكون القيمة التقديرية سالبة."))
        return value


class TaskRequestCycleForm(forms.ModelForm):
    """تحرير دورة المناقصة والتنفيذ والمتابعة لعملية الشراء."""

    DATE_FIELDS = (
        "vendors_list_due",
        "vendors_list_approval_date",
        "items_due",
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
    )

    class Meta:
        model = TaskRequest
        fields = [
            "state",
            "stage",
            "execution_method",
            "executor",
            "follower",
            "list_executor",
            "representative",
            "delegate",
            "committee_type",
            "tender_days",
            "budget",
            "purchase_order_status",
            "sap_no",
            "maker_name",
            "general_supplies",
            "vendors_list_due",
            "vendors_list_approval_date",
            "items_due",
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
            "technical_specs",
            "execution_notes",
            "followup_notes",
            "request_notes",
        ]
        widgets = {
            **{
                name: forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
                for name in (
                    "vendors_list_due",
                    "vendors_list_approval_date",
                    "items_due",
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
                )
            },
            "technical_specs": forms.Textarea(attrs={"rows": 3}),
            "execution_notes": forms.Textarea(attrs={"rows": 3}),
            "followup_notes": forms.Textarea(attrs={"rows": 3}),
            "request_notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in self.DATE_FIELDS:
            self.fields[name].input_formats = ["%Y-%m-%d"]
        for field in self.fields.values():
            if isinstance(field, forms.ModelChoiceField):
                field.empty_label = _("بدون")


class OperationVendorEvaluationForm(forms.ModelForm):
    """نموذج تقييم المورد داخل شاشة Evaluation (4.png)."""

    SUBMISSION_CHOICES = (
        ("0", "0"),
        ("قدم", "قدم"),
        ("لم يقدم", "لم يقدم"),
        ("قدم إعتذار", "قدم إعتذار"),
    )
    BOND_CHOICES = (
        ("0", "0"),
        ("قدم تأمين", "قدم تأمين"),
        ("لم يقدم تأمين", "لم يقدم تأمين"),
        ("معفي", "معفي"),
    )
    STUDY_CHOICES = (
        ("0", "0"),
        ("مطابق فنياً", "مطابق فنياً"),
        ("مطابق لبعض البنود", "مطابق لبعض البنود"),
        ("غير مطابق فنياً", "غير مطابق فنياً"),
    )
    PO_ISSUANCE_CHOICES = (
        ("0", "0"),
        ("صدر له أمر التوريد", "صدر له أمر التوريد"),
    )
    SUPPLY_CHOICES = (
        ("0", "0"),
        ("تم التوريد مبكراً", "تم التوريد مبكراً"),
        ("التوريد في الميعاد", "التوريد في الميعاد"),
        ("متأخر عن الميعاد", "متأخر عن الميعاد"),
    )
    CONFORMITY_CHOICES = (
        ("0", "0"),
        ("مطابق فنياً", "مطابق فنياً"),
        ("غير مطابق فنياً", "غير مطابق فنياً"),
    )

    class Meta:
        model = OperationVendor
        fields = [
            "vendor_class",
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
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choice_map = {
            "submission_status": self.SUBMISSION_CHOICES,
            "initial_bond_status": self.BOND_CHOICES,
            "technical_study_status": self.STUDY_CHOICES,
            "po_issuance_status": self.PO_ISSUANCE_CHOICES,
            "supply_status": self.SUPPLY_CHOICES,
            "technical_conformity": self.CONFORMITY_CHOICES,
        }
        for name, base_choices in choice_map.items():
            current = (getattr(self.instance, name, "") or "").strip()
            options = list(base_choices)
            known = {val for val, _ in options}
            if current and current not in known:
                options.append((current, current))
            self.fields[name].widget = forms.Select(choices=options)


class VendorContactForm(forms.ModelForm):
    """Form for adding/editing a vendor contact person."""

    class Meta:
        model = VendorContact
        fields = [
            "name", "title", "department", "phone", "mobile",
            "email", "fax", "notes", "is_primary",
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class VendorAgentForm(forms.ModelForm):
    """Form for adding/editing an agent (وكيل) of a vendor."""

    class Meta:
        model = VendorAgent
        fields = [
            "name", "address", "phone_1", "phone_2", "phone_3",
            "mobile_1", "mobile_2", "mobile_3", "fax_1", "fax_2", "fax_3",
            "email_1", "email_2", "email_3", "notes", "is_primary",
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
        }
