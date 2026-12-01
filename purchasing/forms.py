from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import PurchaseOrder, Vendor


class EmployeeLoginForm(AuthenticationForm):
    """Login form labelled the same way as the PMS Drive login page."""

    error_messages = {
        "invalid_login": (
            "Please enter a correct employee ID and password. "
            "Note that both fields may be case-sensitive."
        ),
        "inactive": "This account is inactive.",
    }

    username = forms.CharField(
        label="Employee ID",
        widget=forms.TextInput(
            attrs={"placeholder": "Enter your employee ID", "autofocus": True}
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"placeholder": "Enter your password"}),
    )


class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ["vendor", "description", "amount", "status", "needed_by"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "needed_by": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount is not None and amount < 0:
            raise forms.ValidationError("Amount cannot be negative.")
        return amount


class VendorForm(forms.ModelForm):
    class Meta:
        model = Vendor
        fields = [
            "supplier_id",
            "name_ar",
            "name_en",
            "vendor_type",
            "registration_status",
            "category",
            "country",
            "email",
            "phone",
            "mobile",
            "address",
            "website",
            "contact_person",
            "agent_name",
            "notes",
        ]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def clean_supplier_id(self):
        supplier_id = self.cleaned_data["supplier_id"].strip()
        if not supplier_id:
            raise forms.ValidationError("Supplier ID is required.")
        return supplier_id
