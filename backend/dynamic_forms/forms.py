import json
from django import forms

from accounting.models import PaymentMethod
from constants import INLINE_FIELD, SELECT, CHECKBOX, DATE, ACCEPTING_PAYMENT, \
    FULL, PAYMENT_METHOD, PAYMENT_CONFIRMATION, BANK, SURCHARGE, DISCOUNT, MATERIAL_BY_CATEGORY
from products.models import Material
from .models import FormField
EMPTY_CHOICE = ('', '---------')


class PaymentMethodSelect(forms.Select):
    def __init__(self, attrs=None, choices=(), payment_methods=None):
        self.payment_methods = payment_methods or {}
        super().__init__(attrs, choices)

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex=subindex, attrs=attrs)
        if value:
            value_id = json.loads(value).get('id')
            payment_method = self.payment_methods.get(value_id)
            if value_id in self.payment_methods:
                option['attrs']['data-id'] = payment_method.id
                option['attrs']['data-bank'] = payment_method.bank.id
                option['attrs']['data-commission'] = payment_method.commission
            if index != 0:  # this is the default/empty option
                option['attrs']['class'] = 'd-none'  # hide the default/empty option
        return option


class CustomSelect(forms.Select):
    def __init__(self, attrs=None, choices=(), data_list=None):
        super().__init__(attrs, choices)
        self.data_list = data_list

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option_dict = super().create_option(name, value, label, selected, index, subindex=None, attrs=None)
        if value == '':
            option_dict['attrs']['data-id'] = ''
        elif self.data_list:
            data_index = index - 1 if value != '' else index
            if data_index < len(self.data_list):
                data_value = self.data_list[data_index] if subindex is None else self.data_list[data_index][subindex]
                option_dict['attrs']['data-id'] = data_value
        return option_dict


class CreateFieldMixin(forms.Form):

    def create_field(self, field, company):
        field_name = field.name.lower().replace(' ', '_')
        if field.field_type == SELECT:
            self.create_choice_field(field_name, field, field.is_required)
        elif field.field_type == CHECKBOX:
            self.create_boolean_field(field_name, field, field.is_required)
        elif field.field_type == DATE:
            self.create_date_field(field_name, field, field.is_required)
        elif field.field_type == ACCEPTING_PAYMENT:
            self.create_accepting_payment_field(field_name, field, field.is_required)
        elif field.field_type == SURCHARGE:
            self.create_surcharge_field(field_name, field, field.is_required)
        elif field.field_type == DISCOUNT:
            self.create_discount_field(field_name, field, field.is_required)
        elif field.field_type == PAYMENT_METHOD:
            payment_methods = PaymentMethod.objects.filter(company=company, bank__isnull=False).all()
            self.create_payment_method_field(payment_methods, field_name, field, field.is_required)
        elif field.field_type == PAYMENT_CONFIRMATION:
            self.create_payment_confirmation_field(field_name, field, field.is_required)
        elif field.field_type == BANK:
            banks = PaymentMethod.objects.filter(company=company, bank__isnull=True).all()
            self.create_bank_field(banks, field_name, field, field.is_required)
        elif field.field_type == MATERIAL_BY_CATEGORY:
            category = field.associated_object_id
            materials = Material.objects.filter(category__company=company).order_by(
                'title').for_category(category).all()
            self.create_material_by_category_field(materials, field_name, field, field.is_required)



        else:
            self.create_default_field(field_name, field, field.is_required)

    def create_choice_field(self, field_name, field, is_required=False):
        """
        Создайте ChoiceField для формы.
        """
        classes = 'form-control select2'
        widget_attrs = {'class': classes}
        if isinstance(field.choices, list):
            choices_tuple = [EMPTY_CHOICE] + [(choice, choice) for choice in field.choices]
        elif isinstance(field.choices, dict):
            choices_tuple = [EMPTY_CHOICE] + list(field.choices.items())
        else:
            raise ValueError(f"Unexpected type for field.choices in '{field.name}', expected dict or list")
        self.fields[field_name] = forms.ChoiceField(label=field.label, choices=choices_tuple, required=is_required,
                                                    widget=forms.Select(attrs=widget_attrs))

    def create_material_by_category_field(self, materials, field_name, field, is_required=False):
        classes = 'form-control select2'
        widget_attrs = {'class': classes}
        choices_tuple = [EMPTY_CHOICE] + [(json.dumps({'id': material.id, 'label': material.title}), material.title) for
                                          material in materials]
        self.fields[field_name] = forms.ChoiceField(
            label=field.label,
            required=is_required,
            choices=choices_tuple,
            widget=CustomSelect(attrs=widget_attrs, data_list=[material.id for material in materials]))

    def create_bank_field(self, banks, field_name, field, is_required=False):
        """
        Создайте PaymentMethod для формы.
        """
        classes = 'form-control select-bank'
        widget_attrs = {'class': classes}
        choices_tuple = [EMPTY_CHOICE]
        if banks:
            choices_tuple += [(json.dumps({'id': bank.id, 'label': bank.title}), bank.title) for bank in banks]
        self.fields[field_name] = forms.ChoiceField(label=field.label, choices=choices_tuple, required=is_required,
                                                    widget=CustomSelect(
                                                        attrs=widget_attrs, data_list=[bank.id for bank in banks]))

    def create_payment_method_field(self, payment_methods, field_name, field, is_required=False):
        classes = 'form-control payment_method'
        associated_field = field.associated_field
        widget_attrs = {'class': classes}
        if associated_field:
            widget_attrs['data-bank'] = associated_field.name
            widget_attrs['data-id'] = field.id
        choices_tuple = [EMPTY_CHOICE] + [(json.dumps({'id': payment_method.id, 'label': payment_method.title}),
                                           payment_method.title) for payment_method in payment_methods]
        payment_methods_dict = {pm.id: pm for pm in payment_methods}
        self.fields[field_name] = forms.ChoiceField(
            label=field.label,
            choices=choices_tuple,
            required=is_required,
            widget=PaymentMethodSelect(attrs=widget_attrs, payment_methods=payment_methods_dict))

    def create_default_field(self, field_name, field, is_required=False):
        """
        Создайте общее поле для формы.
        """
        classes = 'form-control'
        widget_attrs = {'class': classes}
        field_class = getattr(forms, field.field_type.lower(), forms.CharField)
        self.fields[field_name] = field_class(label=field.label, widget=forms.TextInput(attrs=widget_attrs),
                                              required=is_required)

    def create_boolean_field(self, field_name, field, is_required=False):
        """
        Создайте BooleanField для формы.
        """
        classes = 'form-check-input'
        widget_attrs = {'class': classes}
        field_class = getattr(forms, field.field_type.lower(), forms.BooleanField)
        self.fields[field_name] = field_class(label=field.label, widget=forms.CheckboxInput(attrs=widget_attrs),
                                              required=is_required)

    def create_payment_confirmation_field(self, field_name, field, is_required=False):
        """
        Создайте PAYMENT_CONFIRMATION для формы.
        """
        classes = ''
        widget_attrs = {'class': classes}
        field_class = getattr(forms, field.field_type.lower(), forms.BooleanField)
        self.fields[field_name] = field_class(label=field.label, widget=forms.CheckboxInput(attrs=widget_attrs),
                                              required=is_required)

    def create_hidden_field(self, field_name):
        self.fields[field_name] = forms.CharField(widget=forms.HiddenInput(), required=False)

    def create_date_field(self, field_name, field, is_required=False):
        """
        Создайте DateField для формы.
        """
        classes = 'form-control'
        widget_attrs = {'class': classes, 'type': 'date'}
        field_class = getattr(forms, field.field_type.lower(), forms.DateField)
        self.fields[field_name] = field_class(label=field.label, widget=forms.DateInput(attrs=widget_attrs),
                                              required=is_required)

    def create_decimal_field(self, field_name, field, is_required=False, classes='form-control'):
        """
        Create a DecimalField for the form.
        """
        widget_attrs = {'class': classes}
        associated_field = field.associated_field
        if associated_field:
            widget_attrs['data-associated'] = associated_field.name
        field_class = getattr(forms, field.field_type.lower(), forms.DecimalField)
        self.fields[field_name] = field_class(
            label=field.label,
            widget=forms.NumberInput(attrs=widget_attrs),
            max_digits=19,
            decimal_places=0,
            required=is_required
        )

    def create_integer_field(self, field_name, field, is_required=False, classes='form-control'):
        """
        Create a DecimalField for the form.
        """
        widget_attrs = {'class': classes}
        associated_field = field.associated_field
        if associated_field:
            widget_attrs['data-associated'] = associated_field.name
        field_class = getattr(forms, field.field_type.lower(), forms.IntegerField)
        self.fields[field_name] = field_class(
            label=field.label,
            widget=forms.NumberInput(attrs=widget_attrs),
            required=is_required
        )

    def create_surcharge_field(self, field_name, field, is_required=False):
        """
        Create a DecimalField for the form with 'surcharge' class.
        """
        classes = 'form-control surcharge'
        self.create_integer_field(field_name, field, is_required=is_required, classes=classes)

    def create_discount_field(self, field_name, field, is_required=False):
        """
        Create a DecimalField for the form with 'surcharge' class.
        """
        classes = 'form-control discount'
        self.create_integer_field(field_name, field, is_required=is_required, classes=classes)

    def create_accepting_payment_field(self, field_name, field, is_required=False):
        """
        Create a DecimalField for the accepting_payment with 'accepting_payment' class.
        """
        classes = 'form-control accepting_payment accepting_payment_by_commission'
        self.create_integer_field(field_name, field, is_required=is_required, classes=classes)


class BaseDynamicForm(CreateFieldMixin):
    def __init__(self, company, user_type, model_ct, instance=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.company = company
        self.user_type = user_type
        self.model_ct = model_ct
        self.instance = instance

    def _get_form_fields(self, user_type):
        return FormField.objects.select_related('content_type').filter(
            content_type=self.model_ct,
            formfieldpermission__permission=FULL,
            formfieldpermission__user_type=user_type
        ).for_company(self.company).exclude(
            field_type=INLINE_FIELD
        ).all()

    def _is_valid_payment_method(self, value):
        try:
            value_dict = json.loads(value)
            if 'id' in value_dict and 'label' in value_dict:
                return PaymentMethod.objects.filter(company=self.company, id=value_dict['id']).exists()
            else:
                return False
        except json.JSONDecodeError:
            return False

    def _check_required_field(self, required_field, cleaned_data):
        # This is the default implementation.
        # Subclasses can override this method to change the behavior.
        return cleaned_data.get(required_field.name)

    def _get_field_errors(self, cleaned_data, field_name, value):
        errors = []
        form_field = self.form_fields_dict.get(field_name)
        if form_field is None:
            errors.append(forms.ValidationError(f"Field Name: {field_name} does not exist in form_fields"))
        elif value:
            if form_field.field_type == PAYMENT_METHOD and not self._is_valid_payment_method(value):
                errors.append(forms.ValidationError(f"Field Name: {field_name} does not exist in form_fields"))
        return errors

    def clean(self):
        cleaned_data = super().clean()
        errors = []

        for field_name, value in cleaned_data.items():
            errors.extend(self._get_field_errors(cleaned_data, field_name, value))
        if errors:
            raise forms.ValidationError(errors)

        return cleaned_data


class DynamicFormDataForm(BaseDynamicForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.form_fields = self._get_form_fields(self.user_type)
        self.form_fields_dict = {field.name: field for field in self.form_fields}
        for field in self.form_fields:
            self.create_field(field, self.company)


class DynamicSingleDataForm(BaseDynamicForm):
    def __init__(self, field_name, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.form_field = FormField.objects.filter(
                content_type=self.model_ct, formfieldpermission__permission=FULL,
                formfieldpermission__user_type=self.user_type).get(name=field_name)
            self.create_field(self.form_field, self.company)
            self.form_fields_dict = {self.form_field.name: self.form_field}
        except FormField.DoesNotExist:
            error_message = f"No field matching '{field_name}'"
            self.add_error(None, error_message)

    def _check_required_field(self, required_field, cleaned_data):
        return required_field.name in self.instance.extra_data

