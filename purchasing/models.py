from decimal import Decimal

from django.db import models
from django.urls import reverse


class VendorType(models.Model):
    """Booklet type (نوع الكراسة): local or foreign registration."""

    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "vendor type"

    def __str__(self) -> str:
        return self.name


class RegistrationStatus(models.Model):
    """Registration state (موقف التسجيل): registered, not registered, etc."""

    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "registration statuses"

    def __str__(self) -> str:
        return self.name


class VendorCategory(models.Model):
    """Supplier classification (Categry): original maker, agent, supply house, contractor."""

    name = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "vendor categories"

    def __str__(self) -> str:
        return self.name


class Country(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "countries"

    def __str__(self) -> str:
        return self.name


class ActivityCategory(models.Model):
    """Main activity group (كرة النشاط الرئيسى), 107 records in the source."""

    code = models.CharField(max_length=20, unique=True)
    name_ar = models.CharField("Arabic name", max_length=255, blank=True)
    name_en = models.CharField("English name", max_length=255, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name_plural = "activity categories"

    def __str__(self) -> str:
        return self.name_en or self.name_ar or self.code


class Activity(models.Model):
    """Sub-activity, service or product a vendor is registered for (Tasks sub)."""

    category = models.ForeignKey(
        ActivityCategory, on_delete=models.PROTECT, related_name="activities"
    )
    code = models.CharField(max_length=20, unique=True)
    name_ar = models.CharField("Arabic name", max_length=255, blank=True)
    name_en = models.CharField("English name", max_length=255, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name_plural = "activities"

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"

    @property
    def name(self) -> str:
        return self.name_ar or self.name_en or self.code


class Vendor(models.Model):
    supplier_id = models.CharField(max_length=20, unique=True)
    name_ar = models.CharField("Arabic name", max_length=255, blank=True)
    name_en = models.CharField("English name", max_length=255, blank=True)
    vendor_type = models.ForeignKey(
        VendorType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="vendors",
    )
    registration_status = models.ForeignKey(
        RegistrationStatus, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="vendors",
    )
    category = models.ForeignKey(
        VendorCategory, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="vendors",
    )
    country = models.ForeignKey(
        Country, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="vendors",
    )
    booklet_no = models.CharField("booklet no.", max_length=60, blank=True)
    committee_no = models.CharField(max_length=60, blank=True)
    committee_date = models.DateField(null=True, blank=True)
    free_zone = models.CharField(max_length=120, blank=True)
    agency_documents = models.CharField(max_length=255, blank=True)
    sap_no = models.CharField("SAP no.", max_length=60, blank=True)
    cd_vendor = models.CharField(max_length=60, blank=True)
    committee = models.CharField(max_length=120, blank=True)
    data_registrar = models.CharField(max_length=120, blank=True)
    certified = models.CharField(max_length=20, blank=True)
    registered_local = models.BooleanField(default=False)
    registered_foreign = models.BooleanField(default=False)
    suspended = models.BooleanField(default=False)
    struck_off = models.BooleanField(default=False)

    email = models.EmailField(blank=True)
    email_2 = models.CharField(max_length=120, blank=True)
    email_3 = models.CharField(max_length=120, blank=True)
    phone = models.CharField("phone 1", max_length=120, blank=True)
    phone_2 = models.CharField(max_length=120, blank=True)
    phone_3 = models.CharField(max_length=120, blank=True)
    mobile = models.CharField("mobile 1", max_length=120, blank=True)
    mobile_2 = models.CharField(max_length=120, blank=True)
    mobile_3 = models.CharField(max_length=120, blank=True)
    fax_1 = models.CharField(max_length=120, blank=True)
    fax_2 = models.CharField(max_length=120, blank=True)
    address = models.CharField(max_length=255, blank=True)
    website = models.CharField(max_length=255, blank=True)
    contact_person = models.CharField(max_length=120, blank=True)
    owner_name = models.CharField(max_length=255, blank=True)

    trade_register_no = models.CharField(max_length=60, blank=True)
    trade_register_expiry = models.DateField(null=True, blank=True)
    tax_card_no = models.CharField(max_length=60, blank=True)
    tax_card_expiry = models.DateField(null=True, blank=True)
    vat_no = models.CharField("VAT no.", max_length=60, blank=True)
    vat_expiry = models.DateField(null=True, blank=True)
    capital_amount = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    capital_currency = models.CharField(max_length=40, blank=True)

    agent_name = models.CharField("agent", max_length=255, blank=True)
    agent_address = models.CharField(max_length=255, blank=True)
    agent_phone_1 = models.CharField(max_length=120, blank=True)
    agent_phone_2 = models.CharField(max_length=120, blank=True)
    agent_phone_3 = models.CharField(max_length=120, blank=True)
    agent_mobile_1 = models.CharField(max_length=120, blank=True)
    agent_mobile_2 = models.CharField(max_length=120, blank=True)
    agent_mobile_3 = models.CharField(max_length=120, blank=True)
    agent_fax_1 = models.CharField(max_length=120, blank=True)
    agent_fax_2 = models.CharField(max_length=120, blank=True)
    agent_fax_3 = models.CharField(max_length=120, blank=True)
    agent_email_1 = models.CharField(max_length=120, blank=True)
    agent_email_2 = models.CharField(max_length=120, blank=True)
    agent_email_3 = models.CharField(max_length=120, blank=True)

    notes = models.TextField(blank=True)
    notes_special = models.TextField(blank=True)
    notes_2 = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name_en", "name_ar"]
        verbose_name = "vendor"

    def __str__(self) -> str:
        return self.name

    @property
    def name(self) -> str:
        return self.name_ar or self.name_en or self.supplier_id


class VendorActivity(models.Model):
    """Which activity a vendor is registered for, and in what capacity (Vendor VS Tasks)."""

    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="activities")
    activity = models.ForeignKey(Activity, on_delete=models.PROTECT, related_name="vendors")
    registration_type = models.CharField(max_length=60, blank=True)
    capacity = models.CharField(max_length=60, blank=True)
    brand = models.CharField(max_length=120, blank=True)
    origin_country = models.CharField(max_length=80, blank=True)
    origin = models.CharField(max_length=120, blank=True)
    original_factory = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["activity__code"]
        constraints = [
            models.UniqueConstraint(
                fields=["vendor", "activity"], name="unique_vendor_activity"
            )
        ]

    def __str__(self) -> str:
        return f"{self.vendor_id} / {self.activity_id}"


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        APPROVED = "approved", "Approved"
        RECEIVED = "received", "Received"
        CANCELLED = "cancelled", "Cancelled"

    number = models.CharField(max_length=20, unique=True, editable=False, blank=True)
    vendor = models.ForeignKey(Vendor, on_delete=models.PROTECT, related_name="orders")
    description = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    needed_by = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.number} - {self.vendor}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.number:
            self.number = f"PO-{self.pk:05d}"
            super().save(update_fields=["number"])

    def get_absolute_url(self):
        return reverse("purchasing:order_detail", args=[self.pk])

    @property
    def is_open(self) -> bool:
        return self.status in {
            self.Status.DRAFT,
            self.Status.SUBMITTED,
            self.Status.APPROVED,
        }
