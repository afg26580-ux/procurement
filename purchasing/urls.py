from django.urls import path

from . import views

app_name = "purchasing"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/vendors/search/", views.vendor_search_api, name="vendor_search_api"),
    path("purchasing/", views.operation_screen, name="operation_screen"),
    path("purchasing/<int:pk>/", views.operation_screen, name="operation_detail"),
    path("purchasing/<int:pk>/edit/", views.operation_edit, name="operation_edit"),
    path("purchasing/<int:pk>/evaluation/", views.operation_evaluation, name="operation_evaluation"),
    path("purchasing/<int:pk>/print/", views.operation_print, name="operation_print"),
    path("vendor-list/", views.vendor_list, name="vendor_list"),
    path(
        "vendor-list/activities/",
        views.vendor_activities,
        name="vendor_activities",
    ),
    path(
        "vendor-list/presets/save/",
        views.vendor_preset_save,
        name="vendor_preset_save",
    ),
    path(
        "vendor-list/presets/delete/",
        views.vendor_preset_delete,
        name="vendor_preset_delete",
    ),
    path("vendor-list/new/", views.vendor_create, name="vendor_create"),
    path("vendor-list/<int:pk>/", views.vendor_detail, name="vendor_detail"),
    path("vendor-list/<int:pk>/edit/", views.vendor_edit, name="vendor_edit"),
    path(
        "vendor-list/<int:pk>/activities/add/",
        views.vendor_activity_add,
        name="vendor_activity_add",
    ),
    path(
        "vendor-list/<int:pk>/activities/<int:activity_pk>/remove/",
        views.vendor_activity_remove,
        name="vendor_activity_remove",
    ),
    path(
        "vendor-list/<int:pk>/activities/<int:activity_pk>/edit/",
        views.vendor_activity_edit,
        name="vendor_activity_edit",
    ),
    path(
        "vendor-list/<int:pk>/contacts/",
        views.vendor_contacts,
        name="vendor_contacts",
    ),
    path(
        "vendor-list/<int:pk>/contacts/<int:contact_pk>/edit/",
        views.vendor_contact_edit,
        name="vendor_contact_edit",
    ),
    path(
        "vendor-list/<int:pk>/contacts/<int:contact_pk>/delete/",
        views.vendor_contact_delete,
        name="vendor_contact_delete",
    ),
    path(
        "vendor-list/<int:pk>/agents/",
        views.vendor_agents,
        name="vendor_agents",
    ),
    path(
        "vendor-list/<int:pk>/agents/<int:agent_pk>/edit/",
        views.vendor_agent_edit,
        name="vendor_agent_edit",
    ),
    path(
        "vendor-list/<int:pk>/agents/<int:agent_pk>/delete/",
        views.vendor_agent_delete,
        name="vendor_agent_delete",
    ),
    path("rfq/", views.rfq, name="rfq"),
    path("rfq/new/", views.rfq_create, name="rfq_create"),
    path("rfq/<int:pk>/", views.rfq_detail, name="rfq_detail"),
    path("rfq/<int:pk>/edit/", views.rfq_create, name="rfq_edit"),
    path("orders/", views.order_list, name="order_list"),
    path("orders/new/", views.order_create, name="order_create"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("orders/<int:pk>/edit/", views.order_edit, name="order_edit"),
    path("reports/", views.reports, name="reports"),
    path("statistics/", views.statistics, name="statistics"),
]
