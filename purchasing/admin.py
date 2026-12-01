from django.contrib import admin

from .models import (
    Activity,
    ActivityCategory,
    Country,
    PurchaseOrder,
    RegistrationStatus,
    Vendor,
    VendorActivity,
    VendorCategory,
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


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("number", "vendor", "amount", "status", "needed_by", "created_at")
    list_filter = ("status", "needed_by")
    search_fields = ("number", "vendor__name_ar", "vendor__name_en", "description")
    readonly_fields = ("number", "created_at", "updated_at")
    autocomplete_fields = ("vendor",)
