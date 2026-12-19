from django import forms
from django.contrib.auth import get_user_model
from django_countries.fields import CountryField
from django_countries.widgets import CountrySelectWidget
from allauth.account.forms import ResetPasswordForm
from .models import Newsletter



PAYMENT_CHOICES = (
    ('S', 'Stripe'),
    ('P', 'PayPal')
)


class CheckoutForm(forms.Form):
    street_address = forms.CharField(widget=forms.TextInput(attrs={
        'placeholder': '1234 Main St',
        'class': 'form-control'
    }))
    apartment_address = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'placeholder': 'Apartment or suite',
        'class': 'form-control'
    }))
    country = CountryField(blank_label='(select country)').formfield(widget=CountrySelectWidget(attrs={
        'class': 'custom-select d-block w-100'

    }))
    zip = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control'
    }))
    same_shipping_address = forms.BooleanField(required=False)
    save_info = forms.BooleanField(required=False)
    payment_option = forms.ChoiceField(
        widget=forms.RadioSelect, choices=PAYMENT_CHOICES)


class CheckoutSummaryForm(forms.Form):
    # Billing address
    billing_street_address = forms.CharField(label="Street Address", widget=forms.TextInput(attrs={
        'placeholder': '1234 Main St',
        'class': 'form-control'
    }))
    billing_apartment_address = forms.CharField(label="Apartment / Suite", required=False, widget=forms.TextInput(attrs={
        'placeholder': 'Apartment or suite',
        'class': 'form-control'
    }))
    billing_country = CountryField(blank_label='(select country)').formfield(
        label="Country",
        widget=CountrySelectWidget(attrs={'class': 'custom-select d-block w-100'})
    )
    billing_zip = forms.CharField(label="ZIP / PIN Code", widget=forms.TextInput(attrs={
        'class': 'form-control'
    }))

    same_as_billing = forms.BooleanField(
        required=False,
        label="Delivery address is same as billing address"
    )

    # Delivery / Shipping address
    delivery_street_address = forms.CharField(label="Street Address", required=False, widget=forms.TextInput(attrs={
        'placeholder': '1234 Main St',
        'class': 'form-control'
    }))
    delivery_apartment_address = forms.CharField(label="Apartment / Suite", required=False, widget=forms.TextInput(attrs={
        'placeholder': 'Apartment or suite',
        'class': 'form-control'
    }))
    delivery_country = CountryField(blank_label='(select country)').formfield(
        label="Country",
        required=False,
        widget=CountrySelectWidget(attrs={'class': 'custom-select d-block w-100'})
    )
    delivery_zip = forms.CharField(label="ZIP / PIN Code", required=False, widget=forms.TextInput(attrs={
        'class': 'form-control'
    }))

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('same_as_billing'):
            required_delivery = [
                'delivery_street_address',
                'delivery_country',
                'delivery_zip',
            ]
            for field in required_delivery:
                if not cleaned_data.get(field):
                    self.add_error(field, "This field is required.")
        return cleaned_data


class CouponForm(forms.Form):
    code = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Promo code'
    }))


REFUND_REASON_CHOICES = (
    ('DAMAGED', 'Damaged product'),
    ('DEFECTIVE', 'Defective / Not working'),
    ('WRONG_ITEM', 'Wrong item delivered'),
    ('NOT_AS_DESCRIBED', 'Not as described'),
    ('LATE_DELIVERY', 'Arrived too late'),
    ('OTHER', 'Other'),
)


class RefundForm(forms.Form):
    ref_code = forms.CharField(widget=forms.HiddenInput())
    reason_category = forms.ChoiceField(
        label="Reason",
        choices=REFUND_REASON_CHOICES,
        widget=forms.RadioSelect()
    )
    message = forms.CharField(label="Additional feedback", widget=forms.Textarea(attrs={
        'rows': 4,
        'class': 'form-control',
        'placeholder': 'Please describe the issue in detail (damage, defect, etc.)...'
    }))
    email = forms.EmailField(label="Contact email", widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'placeholder': 'you@example.com'
    }))

class NewsletterForm(forms.ModelForm):
    class Meta:
        model = Newsletter
        fields = ['email']


class EmailExistsResetPasswordForm(ResetPasswordForm):
    def clean_email(self):
        email = super().clean_email()
        user_exists = get_user_model().objects.filter(
            email__iexact=email,
            is_active=True
        ).exists()
        if not user_exists:
            raise forms.ValidationError(
                "No account exists with this email address."
            )
        return email