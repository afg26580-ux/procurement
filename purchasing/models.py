from datetime import date
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class VendorType(models.Model):
    """Booklet type (نوع الكراسة): local or foreign registration."""

    name = models.CharField(_("النوع"), max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("نوع الكراسة")
        verbose_name_plural = _("أنواع الكراسات")

    def __str__(self) -> str:
        return self.name


class RegistrationStatus(models.Model):
    """Registration state (موقف التسجيل): registered, not registered, etc."""

    name = models.CharField(_("الحالة"), max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("موقف التسجيل")
        verbose_name_plural = _("مواقف التسجيل")

    def __str__(self) -> str:
        return self.name


class VendorCategory(models.Model):
    """Supplier classification (Categry): original maker, agent, supply house, contractor."""

    name = models.CharField(_("التصنيف"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("تصنيف المورد")
        verbose_name_plural = _("تصنيفات الموردين")

    def __str__(self) -> str:
        return self.name


class Country(models.Model):
    name = models.CharField(_("الدولة"), max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("الدولة")
        verbose_name_plural = _("الدول")

    def __str__(self) -> str:
        return self.name


# ---------------------------------------------------------------------------
# Lookup tables for every dropdown the Access forms expose on the vendor
# register.  Each list lives in its own table and reaches the vendor master
# (or the vendor-activity link) through a foreign key, so a value is stored
# once and can be renamed without rewriting thousands of rows.
# ---------------------------------------------------------------------------


class CapitalCurrency(models.Model):
    """Currency of the declared capital (عملة رأس المال) — combo on New Vendor Enter."""

    name = models.CharField(_("العملة"), max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("عملة رأس المال")
        verbose_name_plural = _("عملات رأس المال")

    def __str__(self) -> str:
        return self.name


class FreeZone(models.Model):
    """Free-zone marker (منطقة حرة) — combo on New Vendor Enter."""

    name = models.CharField(_("المنطقة الحرة"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("منطقة حرة")
        verbose_name_plural = _("المناطق الحرة")

    def __str__(self) -> str:
        return self.name


class CertifiedStatus(models.Model):
    """A-certificate flag (A certified) — combo on the A Certified form."""

    name = models.CharField(_("الحالة"), max_length=20, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("حالة الاعتماد A")
        verbose_name_plural = _("حالات الاعتماد A")

    def __str__(self) -> str:
        return self.name

    @property
    def is_yes(self) -> bool:
        return self.name.strip().upper() == "YES"


class DataRegistrar(models.Model):
    """Employee who recorded the vendor (مسجل البيانات) — combo value list."""

    name = models.CharField(_("المسجل"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("مسجل البيانات")
        verbose_name_plural = _("مسجلو البيانات")

    def __str__(self) -> str:
        return self.name


class LegacyRegistrationStatus(models.Model):
    """Historical status column (موقف  التسجيل) kept beside the current one."""

    name = models.CharField(_("الحالة"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("موقف التسجيل (قديم)")
        verbose_name_plural = _("مواقف التسجيل القديمة")

    def __str__(self) -> str:
        return self.name


class RegistrationKind(models.Model):
    """What the registration covers (نوع التسجيل) on Vendor VS Tasks."""

    name = models.CharField(_("النوع"), max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("نوع التسجيل")
        verbose_name_plural = _("أنواع التسجيل")

    def __str__(self) -> str:
        return self.name


class RegistrationCapacity(models.Model):
    """Vendor's capacity (صفة التسجيل): agent, distributor, maker..."""

    name = models.CharField(_("الصفة"), max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("صفة التسجيل")
        verbose_name_plural = _("صفات التسجيل")

    def __str__(self) -> str:
        return self.name


class OriginType(models.Model):
    """Origin of the goods (المنشأ): European, American, Japanese..."""

    name = models.CharField(_("المنشأ"), max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("منشأ البضاعة")
        verbose_name_plural = _("منشآت البضائع")

    def __str__(self) -> str:
        return self.name


class OriginCountry(models.Model):
    """Country of manufacture (بلد المنشأ) — separate from the vendor's country."""

    name = models.CharField(_("بلد المنشأ"), max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("بلد المنشأ")
        verbose_name_plural = _("بلدان المنشأ")

    def __str__(self) -> str:
        return self.name


class ActivityCategory(models.Model):
    """Main activity group (كرة النشاط الرئيسى), 107 records in the source."""

    code = models.CharField(_("الكود"), max_length=20, unique=True)
    name_ar = models.CharField(_("الاسم بالعربية"), max_length=255, blank=True)
    name_en = models.CharField(_("الاسم بالإنجليزية"), max_length=255, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name = _("نشاط رئيسي")
        verbose_name_plural = _("الأنشطة الرئيسية")

    def __str__(self) -> str:
        return self.name_en or self.name_ar or self.code


class Activity(models.Model):
    """Sub-activity, service or product a vendor is registered for (Tasks sub)."""

    category = models.ForeignKey(
        ActivityCategory,
        verbose_name=_("النشاط الرئيسي"),
        on_delete=models.PROTECT,
        related_name="activities",
    )
    code = models.CharField(_("الكود"), max_length=20, unique=True)
    name_ar = models.CharField(_("الاسم بالعربية"), max_length=255, blank=True)
    name_en = models.CharField(_("الاسم بالإنجليزية"), max_length=255, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name = _("نشاط")
        verbose_name_plural = _("الأنشطة")

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"

    @property
    def name(self) -> str:
        return self.name_ar or self.name_en or self.code


class Vendor(models.Model):
    supplier_id = models.CharField(_("كود المورد"), max_length=20, unique=True)
    name_ar = models.CharField(_("الاسم بالعربية"), max_length=255, blank=True)
    name_en = models.CharField(_("الاسم بالإنجليزية"), max_length=255, blank=True)
    vendor_type = models.ForeignKey(
        VendorType, verbose_name=_("نوع الكراسة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendors",
    )
    registration_status = models.ForeignKey(
        RegistrationStatus, verbose_name=_("موقف التسجيل"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendors",
    )
    category = models.ForeignKey(
        VendorCategory, verbose_name=_("التصنيف"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendors",
    )
    country = models.ForeignKey(
        Country, verbose_name=_("الدولة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendors",
    )
    booklet_no = models.CharField(_("رقم الكراسة"), max_length=60, blank=True)
    committee_no = models.CharField(_("رقم اللجنة"), max_length=60, blank=True)
    committee_date = models.DateField(_("تاريخ اللجنة"), null=True, blank=True)
    free_zone = models.ForeignKey(
        FreeZone, verbose_name=_("المنطقة الحرة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendors",
    )
    agency_documents = models.CharField(_("مستندات الوكالة"), max_length=255, blank=True)
    sap_no = models.CharField(_("رقم SAP"), max_length=60, blank=True)
    cd_vendor = models.CharField(_("مورد CD"), max_length=60, blank=True)
    committee = models.CharField(_("اللجنة"), max_length=120, blank=True)
    data_registrar = models.ForeignKey(
        DataRegistrar, verbose_name=_("مسجل البيانات"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendors",
    )
    certified = models.ForeignKey(
        CertifiedStatus, verbose_name=_("معتمد"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendors",
    )
    legacy_status = models.ForeignKey(
        LegacyRegistrationStatus, verbose_name=_("موقف التسجيل (قديم)"),
        null=True, blank=True, on_delete=models.SET_NULL, related_name="vendors",
    )
    registered_local = models.BooleanField(_("مسجل محليًا"), default=False)
    registered_foreign = models.BooleanField(_("مسجل بالخارج"), default=False)
    suspended = models.BooleanField(_("موقوف"), default=False)
    struck_off = models.BooleanField(_("مشطوب"), default=False)

    email = models.EmailField(_("البريد الإلكتروني"), blank=True)
    email_2 = models.CharField(_("بريد إلكتروني ٢"), max_length=120, blank=True)
    email_3 = models.CharField(_("بريد إلكتروني ٣"), max_length=120, blank=True)
    phone = models.CharField(_("هاتف ١"), max_length=120, blank=True)
    phone_2 = models.CharField(_("هاتف ٢"), max_length=120, blank=True)
    phone_3 = models.CharField(_("هاتف ٣"), max_length=120, blank=True)
    mobile = models.CharField(_("محمول ١"), max_length=120, blank=True)
    mobile_2 = models.CharField(_("محمول ٢"), max_length=120, blank=True)
    mobile_3 = models.CharField(_("محمول ٣"), max_length=120, blank=True)
    fax_1 = models.CharField(_("فاكس ١"), max_length=120, blank=True)
    fax_2 = models.CharField(_("فاكس ٢"), max_length=120, blank=True)
    address = models.CharField(_("العنوان"), max_length=255, blank=True)
    website = models.CharField(_("الموقع الإلكتروني"), max_length=255, blank=True)
    contact_person = models.CharField(_("مسؤول التواصل"), max_length=120, blank=True)
    owner_name = models.CharField(_("اسم المالك"), max_length=255, blank=True)

    trade_register_no = models.CharField(_("رقم السجل التجاري"), max_length=60, blank=True)
    trade_register_expiry = models.DateField(_("انتهاء السجل التجاري"), null=True, blank=True)
    tax_card_no = models.CharField(_("رقم البطاقة الضريبية"), max_length=60, blank=True)
    tax_card_expiry = models.DateField(_("انتهاء البطاقة الضريبية"), null=True, blank=True)
    vat_no = models.CharField(_("رقم ضريبة القيمة المضافة"), max_length=60, blank=True)
    vat_expiry = models.DateField(_("انتهاء ضريبة القيمة المضافة"), null=True, blank=True)
    capital_amount = models.DecimalField(
        _("رأس المال"), max_digits=18, decimal_places=2, null=True, blank=True
    )
    capital_currency = models.ForeignKey(
        CapitalCurrency, verbose_name=_("العملة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendors",
    )

    agent_name = models.CharField(_("الوكيل"), max_length=255, blank=True)
    agent_address = models.CharField(_("عنوان الوكيل"), max_length=255, blank=True)
    agent_phone_1 = models.CharField(_("هاتف الوكيل ١"), max_length=120, blank=True)
    agent_phone_2 = models.CharField(_("هاتف الوكيل ٢"), max_length=120, blank=True)
    agent_phone_3 = models.CharField(_("هاتف الوكيل ٣"), max_length=120, blank=True)
    agent_mobile_1 = models.CharField(_("محمول الوكيل ١"), max_length=120, blank=True)
    agent_mobile_2 = models.CharField(_("محمول الوكيل ٢"), max_length=120, blank=True)
    agent_mobile_3 = models.CharField(_("محمول الوكيل ٣"), max_length=120, blank=True)
    agent_fax_1 = models.CharField(_("فاكس الوكيل ١"), max_length=120, blank=True)
    agent_fax_2 = models.CharField(_("فاكس الوكيل ٢"), max_length=120, blank=True)
    agent_fax_3 = models.CharField(_("فاكس الوكيل ٣"), max_length=120, blank=True)
    agent_email_1 = models.CharField(_("بريد الوكيل ١"), max_length=120, blank=True)
    agent_email_2 = models.CharField(_("بريد الوكيل ٢"), max_length=120, blank=True)
    agent_email_3 = models.CharField(_("بريد الوكيل ٣"), max_length=120, blank=True)

    notes = models.TextField(_("ملاحظات"), blank=True)
    notes_special = models.TextField(_("ملاحظات خاصة"), blank=True)
    notes_2 = models.TextField(_("ملاحظات ٢"), blank=True)
    created_at = models.DateTimeField(_("تاريخ الإضافة"), auto_now_add=True)

    class Meta:
        ordering = ["name_en", "name_ar"]
        verbose_name = _("مورد")
        verbose_name_plural = _("الموردون")

    def __str__(self) -> str:
        return self.name

    @property
    def name(self) -> str:
        return self.name_ar or self.name_en or self.supplier_id


class VendorActivity(models.Model):
    """Which activity a vendor is registered for, and in what capacity (Vendor VS Tasks)."""

    vendor = models.ForeignKey(
        Vendor, verbose_name=_("المورد"), on_delete=models.CASCADE, related_name="activities"
    )
    activity = models.ForeignKey(
        Activity, verbose_name=_("النشاط"), on_delete=models.PROTECT, related_name="vendors"
    )
    registration_type = models.ForeignKey(
        RegistrationKind, verbose_name=_("نوع التسجيل"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendor_activities",
    )
    capacity = models.ForeignKey(
        RegistrationCapacity, verbose_name=_("الصفة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendor_activities",
    )
    brand = models.CharField(_("العلامة التجارية"), max_length=120, blank=True)
    origin_country = models.ForeignKey(
        OriginCountry, verbose_name=_("بلد المنشأ"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendor_activities",
    )
    origin = models.ForeignKey(
        OriginType, verbose_name=_("المنشأ"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vendor_activities",
    )
    original_factory = models.BooleanField(_("المصنع الأصلي"), default=False)
    notes = models.TextField(_("ملاحظات"), blank=True)

    class Meta:
        ordering = ["activity__code"]
        verbose_name = _("نشاط مورد")
        verbose_name_plural = _("أنشطة الموردين")
        constraints = [
            models.UniqueConstraint(
                fields=["vendor", "activity"], name="unique_vendor_activity"
            )
        ]

    def __str__(self) -> str:
        return f"{self.vendor_id} / {self.activity_id}"


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", _("مسودة")
        SUBMITTED = "submitted", _("مقدَّم")
        APPROVED = "approved", _("معتمد")
        RECEIVED = "received", _("مستلم")
        CANCELLED = "cancelled", _("ملغي")

    PERFECT_ORDER_FIELDS = (
        "eval_items_supplied",
        "eval_quantity_ok",
        "eval_on_time",
        "eval_right_location",
        "eval_specs_ok",
        "eval_packing_ok",
        "eval_docs_complete",
    )

    source_id = models.IntegerField(_("معرف المصدر"), unique=True, null=True, blank=True)
    number = models.CharField(_("الرقم"), max_length=30, unique=True, editable=False, blank=True)
    task_request = models.ForeignKey(
        "TaskRequest",
        verbose_name=_("رقم العملية"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="purchase_orders",
    )
    po_number = models.CharField(_("رقم أمر التوريد"), max_length=60, blank=True)
    po_date = models.DateField(_("تاريخ أمر التوريد"), null=True, blank=True)
    vendor = models.ForeignKey(
        Vendor,
        verbose_name=_("المورد"),
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    supplier_name = models.CharField(_("أسم المورد"), max_length=255, blank=True)
    description = models.TextField(_("الوصف"), blank=True)
    amount = models.DecimalField(
        _("المبلغ"), max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    currency = models.ForeignKey(
        "Currency",
        verbose_name=_("العملة"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="purchase_orders",
    )
    amount_egp = models.DecimalField(
        _("المبلغ بالجنيه"), max_digits=14, decimal_places=2, null=True, blank=True
    )
    amount_usd = models.DecimalField(
        _("المبلغ بالدولار"), max_digits=14, decimal_places=2, null=True, blank=True
    )
    payment_method = models.CharField(_("طريقة الدفع"), max_length=255, blank=True)
    follower = models.ForeignKey(
        "StaffMember",
        verbose_name=_("إسم المتابع"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="followed_purchase_orders",
    )
    status = models.CharField(_("الحالة"), max_length=20, choices=Status.choices, default=Status.DRAFT)
    needed_by = models.DateField(_("مطلوب بحلول"), null=True, blank=True)

    # --- تتبع التوريد والإفراج الجمركي والصرف (جدول Perchase Orders في Access) ---
    lc_opening_date = models.DateField(_("تاريخ فتح الإعتماد"), null=True, blank=True)
    lc_receipt_date = models.DateField(_("تاريخ إستلام الـ L/C"), null=True, blank=True)
    shipping_method = models.CharField(_("طريقة الشحن"), max_length=120, blank=True)
    supply_duration_days = models.PositiveIntegerField(_("مدة التوريد بالأيام"), null=True, blank=True)
    supply_start_date = models.DateField(_("بداية إحتساب مدة التوريد"), null=True, blank=True)
    expected_delivery_date = models.DateField(_("التاريخ المتوقع للتوريد"), null=True, blank=True)
    actual_delivery_date = models.DateField(_("تاريخ التوريد الفعلى"), null=True, blank=True)
    shipping_docs_date = models.DateField(_("تاريخ إستلام مستندات الشحن"), null=True, blank=True)
    clearance_date = models.DateField(_("تاريخ التخليص"), null=True, blank=True)
    addition_permit_no = models.CharField(_("رقم إذن الإضافة"), max_length=80, blank=True)
    payment_request_date = models.DateField(_("تاريخ طلب الصرف"), null=True, blank=True)
    bond_refund_date = models.DateField(_("تاريخ رد التأمين"), null=True, blank=True)
    supply_status = models.CharField(_("موقف التوريد"), max_length=120, blank=True)
    check_no = models.CharField(_("رقم الشيك"), max_length=60, blank=True)
    bank_name = models.CharField(_("إسم البنك"), max_length=120, blank=True)
    check_date = models.DateField(_("تاريخ الشيك"), null=True, blank=True)
    delivery_location = models.CharField(_("مكان التوريد"), max_length=255, blank=True)
    year = models.CharField(_("العام"), max_length=10, blank=True)
    sap_no = models.CharField(_("رقم SAP"), max_length=120, blank=True)
    po_image = models.CharField(_("صورة أمر التوريد"), max_length=255, blank=True)

    # --- تقييم أمر التوريد المثالي (Perfect Order) ---
    eval_items_supplied = models.BooleanField(_("تم توريد المهمات المطلوبة"), default=False)
    eval_quantity_ok = models.BooleanField(_("تم توريد الكمية المطلوبة"), default=False)
    eval_on_time = models.BooleanField(_("تم التوريد فى الموعد المحدد"), default=False)
    eval_right_location = models.BooleanField(_("تم التوريد فى المكان المحدد"), default=False)
    eval_specs_ok = models.BooleanField(_("تم التوريد مطابق للمواصفات"), default=False)
    eval_packing_ok = models.BooleanField(_("تعبئة أمر التوريد سليمة"), default=False)
    eval_docs_complete = models.BooleanField(_("إكتمال مستندات العملية والفاتورة"), default=False)

    created_at = models.DateTimeField(_("تاريخ الإنشاء"), auto_now_add=True)
    updated_at = models.DateTimeField(_("آخر تحديث"), auto_now=True)

    class Meta:
        ordering = ["-po_date", "-created_at"]
        verbose_name = _("أمر شراء")
        verbose_name_plural = _("أوامر الشراء")

    def __str__(self) -> str:
        label = self.po_number or self.number
        return f"{label} - {self.vendor_display}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.number:
            self.number = f"PO-{self.pk:05d}"
            super().save(update_fields=["number"])

    @property
    def vendor_display(self) -> str:
        if self.vendor_id:
            return self.vendor.name
        return self.supplier_name or self.sap_no or "—"

    @property
    def is_open(self) -> bool:
        return self.status in {
            self.Status.DRAFT,
            self.Status.SUBMITTED,
            self.Status.APPROVED,
        }

    @property
    def perfect_order_count(self) -> int:
        return sum(1 for field in self.PERFECT_ORDER_FIELDS if getattr(self, field))

    @property
    def perfect_order_pct(self) -> int:
        return round(self.perfect_order_count / len(self.PERFECT_ORDER_FIELDS) * 100)

    @property
    def is_perfect_order(self) -> bool:
        return self.perfect_order_count == len(self.PERFECT_ORDER_FIELDS)


# ---------------------------------------------------------------------------
# طلبات المهمات (RFQ) — القوائم المنفصلة
# ---------------------------------------------------------------------------


class MainSector(models.Model):
    """Sector shown in the org cascade of the request form."""

    name = models.CharField(_("القطاع الرئيسي"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("قطاع رئيسي")
        verbose_name_plural = _("القطاعات الرئيسية")

    def __str__(self) -> str:
        return self.name


class GeneralAdministration(models.Model):
    name = models.CharField(_("الإدارة العامة"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("إدارة عامة")
        verbose_name_plural = _("الإدارات العامة")

    def __str__(self) -> str:
        return self.name


class Administration(models.Model):
    name = models.CharField(_("الإدارة"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("إدارة")
        verbose_name_plural = _("الإدارات")

    def __str__(self) -> str:
        return self.name


class Section(models.Model):
    name = models.CharField(_("القسم"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("قسم")
        verbose_name_plural = _("الأقسام")

    def __str__(self) -> str:
        return self.name


class Currency(models.Model):
    name = models.CharField(_("العملة"), max_length=40, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("عملة")
        verbose_name_plural = _("العملات")

    def __str__(self) -> str:
        return self.name


class RequestingEntity(models.Model):
    name = models.CharField(_("الجهة الطالبة"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("جهة طالبة")
        verbose_name_plural = _("الجهات الطالبة")

    def __str__(self) -> str:
        return self.name


class FileAdministration(models.Model):
    name = models.CharField(_("إدارة الملف"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("إدارة ملف")
        verbose_name_plural = _("إدارات الملف")

    def __str__(self) -> str:
        return self.name


class Region(models.Model):
    name = models.CharField(_("المنطقة"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("منطقة")
        verbose_name_plural = _("المناطق")

    def __str__(self) -> str:
        return self.name


class TaskReceiver(models.Model):
    name = models.CharField(_("مستلم طلب المهمات"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("مستلم طلب المهمات")
        verbose_name_plural = _("مستلمو طلبات المهمات")

    def __str__(self) -> str:
        return self.name


class CostCenter(models.Model):
    code = models.CharField(_("كود مركز التكلفة"), max_length=30, unique=True)
    name = models.CharField(_("اسم مركز التكلفة"), max_length=180, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name = _("مركز تكلفة")
        verbose_name_plural = _("مراكز التكلفة")

    def __str__(self) -> str:
        return f"{self.code} - {self.name}" if self.name else self.code


class Project(models.Model):
    code = models.CharField(_("كود المشروع"), max_length=30, unique=True)
    name = models.CharField(_("اسم المشروع"), max_length=180, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name = _("مشروع")
        verbose_name_plural = _("المشروعات")

    def __str__(self) -> str:
        return f"{self.code} - {self.name}" if self.name else self.code


class Client(models.Model):
    code = models.CharField(_("كود العميل"), max_length=30, unique=True)
    name = models.CharField(_("اسم العميل"), max_length=180, blank=True)
    note = models.CharField(_("ملاحظات"), max_length=255, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name = _("عميل")
        verbose_name_plural = _("العملاء")

    def __str__(self) -> str:
        return f"{self.code} - {self.name}" if self.name else self.code


class LocationCode(models.Model):
    code = models.CharField(_("كود الموقع"), max_length=30, unique=True)
    name = models.CharField(_("اسم الموقع"), max_length=180, blank=True)
    note = models.CharField(_("ملاحظات"), max_length=255, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name = _("كود موقع")
        verbose_name_plural = _("أكواد المواقع")

    def __str__(self) -> str:
        return f"{self.code} - {self.name}" if self.name else self.code


class StaffMember(models.Model):
    """أسماء العاملين المستخدمة في "أسم المنفذ" و"أسم المتابع"."""

    name = models.CharField(_("الاسم"), max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("عضو فريق")
        verbose_name_plural = _("أعضاء الفريق")

    def __str__(self) -> str:
        return self.name


class TaskRequest(models.Model):
    """طلب مهمات — the RFQ record filled by the purchasing employee."""

    class Stage(models.TextChoices):
        INDICATIVE = "indicative", _("استرشادي")
        BUSINESS = "business", _("اعتماد تنمية الأعمال")
        REQUESTER = "requester", _("اعتماد القائمة من الجهة الطالبة")

    class State(models.TextChoices):
        OPEN = "open", _("مفتوح")
        CLOSED = "closed", _("مغلق")

    source_all_id = models.IntegerField(_("معرف المصدر"), unique=True, null=True, blank=True)
    operation_no = models.PositiveIntegerField(_("رقم العملية بالعام"), null=True, blank=True, db_index=True)
    year = models.CharField(_("العام"), max_length=10, default="2026")
    number = models.CharField(_("رقم العملية"), max_length=30, unique=True, editable=False, blank=True)
    previous = models.ForeignKey(
        "self", verbose_name=_("رقم طلب المهمات سابق"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="follow_ups",
    )
    received_date = models.DateField(_("تاريخ استلام طلب المهمات"), default=date.today)
    estimated_value = models.DecimalField(
        _("إجمالي القيمة التقديرية"), max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    currency = models.ForeignKey(
        Currency, verbose_name=_("العملة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    customer_code = models.CharField(_("كود العميل"), max_length=30, blank=True)
    client = models.ForeignKey(
        Client, verbose_name=_("العميل"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    cost_center = models.ForeignKey(
        CostCenter, verbose_name=_("مركز التكلفة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    project = models.ForeignKey(
        Project, verbose_name=_("كود المشروع"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    requesting_entity = models.ForeignKey(
        RequestingEntity, verbose_name=_("الجهة الطالبة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    region_code = models.CharField(_("كود المنطقة"), max_length=30, blank=True)
    location = models.ForeignKey(
        LocationCode, verbose_name=_("كود الموقع"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    region = models.ForeignKey(
        Region, verbose_name=_("المنطقة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    file_administration = models.ForeignKey(
        FileAdministration, verbose_name=_("إدارة الملف"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    receiver = models.ForeignKey(
        TaskReceiver, verbose_name=_("مستلم طلب المهمات"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    list_executor = models.CharField(_("منفذ سجل الموردين"), max_length=120, blank=True)
    purchasing_department = models.CharField(_("إدارة المشتريات"), max_length=120, blank=True)
    statement = models.TextField(_("بيان طلب المهمات"), blank=True)
    vendor_documents = models.CharField(_("مستندات خاصة بسجل الموردين"), max_length=255, blank=True)
    notes = models.TextField(_("مرفقات وملاحظات طلب المهمات"), blank=True)

    main_sector = models.ForeignKey(
        MainSector, verbose_name=_("القطاع الرئيسي"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    general_administration = models.ForeignKey(
        GeneralAdministration, verbose_name=_("الإدارة العامة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    administration = models.ForeignKey(
        Administration, verbose_name=_("الإدارة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    section = models.ForeignKey(
        Section, verbose_name=_("القسم"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )

    execution_method = models.ForeignKey(
        "ExecutionMethod", verbose_name=_("طريقة التنفيذ"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="task_requests",
    )
    vendors_list_due = models.DateField(_("تاريخ التسليم لقائمة الموردين"), null=True, blank=True)
    vendors_list_approval_date = models.DateField(
        _("تاريخ اعتماد قائمة الموردين"), null=True, blank=True
    )
    items_due = models.DateField(_("تاريخ التسليم للصنف"), null=True, blank=True)
    representative = models.CharField(_("إسم الممثل"), max_length=120, blank=True)
    delegate = models.CharField(_("إسم المندوب"), max_length=120, blank=True)
    stage = models.CharField(
        _("موقف الاعتماد"), max_length=20, choices=Stage.choices, default=Stage.INDICATIVE
    )

    # --- شاشة إدخال العمليات (جدول Oprations في Access) ---
    state = models.CharField(
        _("الموقف العام"), max_length=10, choices=State.choices, default=State.OPEN
    )
    executor = models.ForeignKey(
        "StaffMember", verbose_name=_("إسم المنفذ"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="executed_operations",
    )
    follower = models.ForeignKey(
        "StaffMember", verbose_name=_("إسم المتابع"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="followed_operations",
    )
    committee_type = models.CharField(_("نوع لجنة البت"), max_length=80, blank=True)
    tender_days = models.PositiveSmallIntegerField(
        _("مدة الطرح بالأيام"), null=True, blank=True
    )
    budget = models.DecimalField(
        _("الموازنة"), max_digits=14, decimal_places=2, null=True, blank=True
    )
    purchase_order_status = models.CharField(
        _("موقف أمر التوريد"), max_length=80, blank=True
    )
    sap_no = models.CharField(_("رقم SAP"), max_length=60, blank=True)
    maker_name = models.CharField(_("منشئ السجل"), max_length=120, blank=True)
    general_supplies = models.BooleanField(_("توريدات عمومية"), default=False)
    technical_specs = models.TextField(_("المواصفات الفنية"), blank=True)
    request_image = models.CharField(_("صورة من طلب المهمات"), max_length=255, blank=True)
    execution_notes = models.TextField(_("ملاحظات تنفيذ"), blank=True)
    followup_notes = models.TextField(_("ملاحظات متابعة"), blank=True)
    request_notes = models.TextField(_("ملاحظات طلبات"), blank=True)

    tender_issue_date = models.DateField(_("تاريخ الطرح"), null=True, blank=True)
    technical_opening_date = models.DateField(_("تاريخ الفض الفنى"), null=True, blank=True)
    offers_sent_date = models.DateField(
        _("تاريخ إرسال العروض للجهة الطالبة"), null=True, blank=True
    )
    technical_report_date = models.DateField(
        _("تاريخ التقرير الفنى النهائى"), null=True, blank=True
    )
    financial_opening_date = models.DateField(_("تاريخ الفض المالى"), null=True, blank=True)
    committee_review_date = models.DateField(
        _("تاريخ العرض على لجنة البت"), null=True, blank=True
    )
    committee_approval_date = models.DateField(
        _("تاريخ إعتماد لجنة البت"), null=True, blank=True
    )
    execution_due = models.DateField(_("تاريخ التسليم للتنفيذ"), null=True, blank=True)
    list_prepared_date = models.DateField(_("تاريخ اعداد القائمة"), null=True, blank=True)
    list_sent_requester_date = models.DateField(
        _("تاريخ إرسال القائمة للجهة الطالبة"), null=True, blank=True
    )
    list_sent_bd_date = models.DateField(
        _("تاريخ إرسال القائمة للتنمية الاعمال"), null=True, blank=True
    )
    list_approved_requester_date = models.DateField(
        _("تاريخ إعتماد القائمة من الجهة الطالبة"), null=True, blank=True
    )
    list_approved_bd_date = models.DateField(
        _("تاريخ إعتماد القائمة من تنمية الاعمال"), null=True, blank=True
    )
    followup_due = models.DateField(_("تاريخ تسليم المتابعة"), null=True, blank=True)

    created_at = models.DateTimeField(_("تاريخ الإدخال"), auto_now_add=True)
    updated_at = models.DateTimeField(_("آخر تحديث"), auto_now=True)

    class Meta:
        ordering = ["-received_date", "-id"]
        verbose_name = _("طلب مهمات")
        verbose_name_plural = _("طلبات المهمات")

    def __str__(self) -> str:
        return f"{self.number} - {self.statement[:40]}" if self.statement else self.number

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.number:
            self.number = f"REQ-{self.pk:05d}"
            super().save(update_fields=["number"])

    def get_absolute_url(self):
        return reverse("purchasing:rfq_detail", args=[self.pk])


class ExecutionMethod(models.Model):
    """طريقة التنفيذ (مناقصة محدودة، أمر مباشر ...)."""

    name = models.CharField(_("طريقة التنفيذ"), max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("طريقة التنفيذ")
        verbose_name_plural = _("طرق التنفيذ")

    def __str__(self) -> str:
        return self.name


class VendorClass(models.Model):
    """فئة المورد على قائمة العملية (Class A / B ...)."""

    name = models.CharField(_("الفئة"), max_length=20, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("فئة المورد")
        verbose_name_plural = _("فئات الموردين")

    def __str__(self) -> str:
        return self.name


class OperationVendor(models.Model):
    """مورد مسجل على عملية شراء — قائمة موردي العملية وتقييمه."""

    EVAL_FIELDS = (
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
    )

    task_request = models.ForeignKey(
        TaskRequest, verbose_name=_("رقم العملية"), on_delete=models.CASCADE,
        related_name="vendor_links",
    )
    vendor = models.ForeignKey(
        Vendor, verbose_name=_("المورد"), on_delete=models.CASCADE,
        related_name="operation_links",
    )
    vendor_class = models.ForeignKey(
        VendorClass, verbose_name=_("الفئة"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="operation_links",
    )
    serial_no = models.PositiveIntegerField(_("مسلسل"), null=True, blank=True)
    submission_status = models.CharField(_("موقف التقدم"), max_length=60, blank=True)
    initial_bond_status = models.CharField(_("موقف التأمين الإبتدائى"), max_length=60, blank=True)
    initial_bond_type = models.CharField(_("نوع التأمين الإبتدائى"), max_length=60, blank=True)
    technical_study_status = models.CharField(_("موقف الدراسة الفنية"), max_length=60, blank=True)
    technical_rejection_reason = models.CharField(_("سبب الرفض الفنى"), max_length=255, blank=True)
    final_bond_status = models.CharField(_("موقف التأمين النهائى"), max_length=60, blank=True)
    po_issuance_status = models.CharField(_("موقف إصدار أمر التوريد"), max_length=60, blank=True)
    supply_status = models.CharField(_("موقف التوريد"), max_length=60, blank=True)
    technical_conformity = models.CharField(_("المطابقة الفنية"), max_length=60, blank=True)
    delay_penalty_status = models.CharField(_("موقف غرامة التأخير"), max_length=60, blank=True)
    certificates_status = models.CharField(_("موقف الشهادات"), max_length=60, blank=True)
    notes = models.TextField(_("ملاحظات"), blank=True)
    year = models.CharField(_("العام"), max_length=10, blank=True)
    created_at = models.DateTimeField(_("تاريخ الإضافة"), auto_now_add=True)

    class Meta:
        ordering = ["serial_no", "vendor__supplier_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["task_request", "vendor"], name="unique_operation_vendor"
            )
        ]
        verbose_name = _("مورد على عملية")
        verbose_name_plural = _("موردو العمليات")

    def __str__(self) -> str:
        return f"{self.task_request.number} - {self.vendor}"

    @property
    def evaluation_pct(self) -> int:
        done = sum(
            1
            for field in self.EVAL_FIELDS
            if (getattr(self, field) or "").strip() not in ("", "0")
        )
        return round(done / len(self.EVAL_FIELDS) * 100)


class VendorListPreset(models.Model):
    """A named set of visible columns for the vendor list, saved by one user.

    Every user builds their own presets: the same name can exist for two
    different users and each only ever sees their own.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("المستخدم"),
        on_delete=models.CASCADE,
        related_name="vendor_list_presets",
    )
    name = models.CharField(_("اسم التصفية"), max_length=80)
    columns = models.JSONField(_("الأعمدة"), default=list)
    created_at = models.DateTimeField(_("تاريخ الإنشاء"), auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"], name="unique_user_preset_name"
            )
        ]
        verbose_name = _("تصفية قائمة الموردين")
        verbose_name_plural = _("تصفيات قائمة الموردين")

    def __str__(self) -> str:
        return f"{self.user} — {self.name}"


class VendorContact(models.Model):
    """A contact person associated with a vendor (employee can add/assign)."""

    vendor = models.ForeignKey(
        Vendor, verbose_name=_("المورد"), on_delete=models.CASCADE,
        related_name="contacts",
    )
    name = models.CharField(_("اسم جهة الاتصال"), max_length=120)
    title = models.CharField(_("المسمى الوظيفي"), max_length=120, blank=True)
    department = models.CharField(_("القسم"), max_length=120, blank=True)
    phone = models.CharField(_("هاتف"), max_length=120, blank=True)
    mobile = models.CharField(_("محمول"), max_length=120, blank=True)
    email = models.EmailField(_("البريد الإلكتروني"), blank=True)
    fax = models.CharField(_("فاكس"), max_length=120, blank=True)
    notes = models.TextField(_("ملاحظات"), blank=True)
    is_primary = models.BooleanField(_("جهة اتصال رئيسية"), default=False)
    created_at = models.DateTimeField(_("تاريخ الإضافة"), auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "name"]
        verbose_name = _("جهة اتصال المورد")
        verbose_name_plural = _("جهات اتصال الموردين")

    def __str__(self) -> str:
        return f"{self.name} — {self.vendor}"


class VendorAgent(models.Model):
    """An agent (وكيل) associated with a vendor — a vendor may have many agents/agencies."""

    vendor = models.ForeignKey(
        Vendor, verbose_name=_("المورد"), on_delete=models.CASCADE,
        related_name="agents",
    )
    name = models.CharField(_("اسم الوكيل / الوكالة"), max_length=255)
    address = models.CharField(_("عنوان الوكيل"), max_length=255, blank=True)
    phone_1 = models.CharField(_("هاتف ١"), max_length=120, blank=True)
    phone_2 = models.CharField(_("هاتف ٢"), max_length=120, blank=True)
    phone_3 = models.CharField(_("هاتف ٣"), max_length=120, blank=True)
    mobile_1 = models.CharField(_("محمول ١"), max_length=120, blank=True)
    mobile_2 = models.CharField(_("محمول ٢"), max_length=120, blank=True)
    mobile_3 = models.CharField(_("محمول ٣"), max_length=120, blank=True)
    fax_1 = models.CharField(_("فاكس ١"), max_length=120, blank=True)
    fax_2 = models.CharField(_("فاكس ٢"), max_length=120, blank=True)
    fax_3 = models.CharField(_("فاكس ٣"), max_length=120, blank=True)
    email_1 = models.CharField(_("بريد إلكتروني ١"), max_length=120, blank=True)
    email_2 = models.CharField(_("بريد إلكتروني ٢"), max_length=120, blank=True)
    email_3 = models.CharField(_("بريد إلكتروني ٣"), max_length=120, blank=True)
    notes = models.TextField(_("ملاحظات"), blank=True)
    is_primary = models.BooleanField(_("وكيل رئيسي"), default=False)
    created_at = models.DateTimeField(_("تاريخ الإضافة"), auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "name"]
        verbose_name = _("وكيل المورد")
        verbose_name_plural = _("وكلاء المورد")

    def __str__(self) -> str:
        return f"{self.name} — {self.vendor}"
