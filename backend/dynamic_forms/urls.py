from django.urls import path
from .views import *

app_name = "dynamic_forms"

urlpatterns = [
    path(
        "admin_form_field/list",
        AdminFormFieldListView.as_view(),
        name="admin_form_field_list",
    ),
    path(
        "sort_form_field/update",
        SortFormFieldUpdateView.as_view(),
        name="sort_form_field_update",
    ),
]
