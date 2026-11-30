from django.contrib import admin

from .models import PurchaseOrder, Vendor


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "created_at")
    search_fields = ("name", "email")


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("number", "vendor", "amount", "status", "needed_by", "created_at")
    list_filter = ("status", "needed_by")
    search_fields = ("number", "vendor__name", "description")
    readonly_fields = ("number", "created_at", "updated_at")
