from django.urls import path

from . import views

app_name = "purchasing"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("local-purchasing/", views.order_list, name="order_list"),
    path("local-purchasing/new/", views.order_create, name="order_create"),
    path("local-purchasing/<int:pk>/", views.order_detail, name="order_detail"),
    path("local-purchasing/<int:pk>/transition/", views.order_transition, name="order_transition"),
    path("vendor-list/", views.vendor_list, name="vendor_list"),
    path("vendor-list/new/", views.vendor_create, name="vendor_create"),
    path("vendor-list/<int:pk>/", views.vendor_detail, name="vendor_detail"),
    path("rfq/", views.module_page, {"slug": "rfq"}, name="rfq"),
    path(
        "foreign-purchasing/",
        views.module_page,
        {"slug": "foreign_purchasing"},
        name="foreign_purchasing",
    ),
    path(
        "foreign-follow-up/",
        views.module_page,
        {"slug": "foreign_followup"},
        name="foreign_followup",
    ),
    path(
        "local-follow-up/",
        views.module_page,
        {"slug": "local_followup"},
        name="local_followup",
    ),
    path(
        "market-purchasing/",
        views.module_page,
        {"slug": "market_purchasing"},
        name="market_purchasing",
    ),
    path("reports/", views.module_page, {"slug": "reports"}, name="reports"),
    path("statistics/", views.module_page, {"slug": "statistics"}, name="statistics"),
]
