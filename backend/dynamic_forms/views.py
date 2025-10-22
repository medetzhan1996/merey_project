import json
from django.http import JsonResponse
from django.views.generic.list import ListView
from django.urls import reverse_lazy
from django.views.generic.base import View

from content_type_constants import get_content_type_for_model, ORDER_CT_CACHE_KEY
from dynamic_forms.models import FormField
from orders.models import Order


class AdminFormFieldMixin(object):
    model = FormField
    context_object_name = "form_fields"
    success_url = reverse_lazy("sales_funnel:admin_funnel_list")

    def get_queryset(self):
        order_ct = get_content_type_for_model(Order, ORDER_CT_CACHE_KEY)
        user = self.request.user
        return (
            self.model.objects.filter(company=user.company, content_type=order_ct)
            .all()
            .order_by("sorting")
        )


class AdminFormFieldListView(AdminFormFieldMixin, ListView):
    template_name = "dynamic_forms/admin_form_field/list.html"


class SortFormFieldUpdateView(View):
    def post(self, request):
        sorted_form_fields = json.loads(request.POST.get("sorted_form_fields", "[]"))
        for index, form_field_id in enumerate(sorted_form_fields):
            funnel = FormField.objects.get(id=int(form_field_id))
            funnel.sorting = index
            funnel.save()
        return JsonResponse({"success": True})
