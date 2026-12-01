from django.contrib import admin

from .models import (
    Activity,
    ActivityCategory,
    Administration,
    CapitalCurrency,
    CertifiedStatus,
    Client,
    CostCenter,
    Country,
    Currency,
    DataRegistrar,
    ExecutionMethod,
    FileAdministration,
    FreeZone,
    GeneralAdministration,
    LegacyRegistrationStatus,
    LocationCode,
    MainSector,
    OperationVendor,
    OriginCountry,
    OriginType,
    Project,
    PurchaseOrder,
    Region,
    RegistrationCapacity,
    RegistrationKind,
    RegistrationStatus,
    RequestingEntity,
    Section,
    StaffMember,
    TaskReceiver,
    TaskRequest,
    Vendor,
    VendorActivity,
    VendorCategory,
    VendorClass,
    VendorListPreset,
    VendorType,
)


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ("supplier_id", "name_ar", "name_en", "vendor_type", "registration_status", "country")
    list_filter = ("vendor_type", "registration_status", "category", "country")
    search_fields = ("supplier_id", "name_ar", "name_en", "email")
    autocomplete_fields = ("vendor_type", "registration_status", "category", "country")


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ("code", "name_en", "name_ar", "category")
    list_filter = ("category",)
    search_fields = ("code", "name_ar", "name_en")


@admin.register(ActivityCategory)
class ActivityCategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "name_en", "name_ar")
    search_fields = ("code", "name_ar", "name_en")


@admin.register(VendorActivity)
class VendorActivityAdmin(admin.ModelAdmin):
    list_display = ("vendor", "activity", "registration_type", "capacity", "brand", "origin_country")
    list_filter = ("registration_type", "capacity")
    autocomplete_fields = ("vendor", "activity")


@admin.register(VendorType)
class VendorTypeAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(RegistrationStatus)
class RegistrationStatusAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(VendorCategory)
class VendorCategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(TaskRequest)
class TaskRequestAdmin(admin.ModelAdmin):
    list_display = (
        "number",
        "received_date",
        "requesting_entity",
        "file_administration",
        "estimated_value",
        "currency",
    )
    list_filter = ("requesting_entity", "file_administration", "region", "currency")
    search_fields = ("number", "customer_code", "region_code", "statement")
    readonly_fields = ("number", "created_at", "updated_at")
    autocomplete_fields = (
        "previous",
        "currency",
        "client",
        "cost_center",
        "project",
        "requesting_entity",
        "location",
        "region",
        "file_administration",
        "receiver",
        "main_sector",
        "general_administration",
        "administration",
        "section",
    )


@admin.register(OperationVendor)
class OperationVendorAdmin(admin.ModelAdmin):
    list_display = (
        "task_request",
        "vendor",
        "vendor_class",
        "submission_status",
        "technical_study_status",
        "po_issuance_status",
    )
    list_filter = ("vendor_class", "year")
    search_fields = ("task_request__number", "vendor__supplier_id", "vendor__name_ar")
    autocomplete_fields = ("task_request", "vendor")


for _lookup in (
    MainSector,
    GeneralAdministration,
    Administration,
    Section,
    Currency,
    RequestingEntity,
    FileAdministration,
    Region,
    TaskReceiver,
    CostCenter,
    Project,
    Client,
    LocationCode,
    StaffMember,
    ExecutionMethod,
    VendorClass,
    CapitalCurrency,
    FreeZone,
    CertifiedStatus,
    DataRegistrar,
    LegacyRegistrationStatus,
    RegistrationKind,
    RegistrationCapacity,
    OriginType,
    OriginCountry,
):
    admin.site.register(
        _lookup,
        type(
            f"{_lookup.__name__}Admin",
            (admin.ModelAdmin,),
            {"search_fields": ("name",) if hasattr(_lookup, "name") else ("code",)},
        ),
    )


@admin.register(VendorListPreset)
class VendorListPresetAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "created_at")
    search_fields = ("name", "user__username")


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = (
        "number",
        "po_number",
        "task_request",
        "vendor",
        "supplier_name",
        "amount",
        "currency",
        "status",
        "po_date",
    )
    list_filter = ("status", "currency", "year")
    search_fields = (
        "number",
        "po_number",
        "supplier_name",
        "sap_no",
        "vendor__name_ar",
        "vendor__name_en",
        "description",
    )
    readonly_fields = ("number", "created_at", "updated_at")
    autocomplete_fields = ("vendor", "task_request")
