from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.validators import RegexValidator
from .models import Student, Booking, ContactEnquiry


class StudentLoginForm(forms.Form):
    admission_number = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. PL-2024-001', 'autocomplete': 'username'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••', 'autocomplete': 'current-password'})
    )


class StudentRegistrationForm(UserCreationForm):
    class Meta:
        model  = Student
        fields = ('first_name', 'last_name', 'admission_number', 'email', 'phone', 'branch')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class BookingForm(forms.ModelForm):
    first_name = forms.CharField(max_length=60, required=True)
    email      = forms.EmailField(required=True)

    class Meta:
        model  = Booking
        fields = ('room', 'check_in', 'check_out', 'guests', 'notes')
        widgets = {
            'check_in':  forms.DateInput(attrs={'type': 'date'}),
            'check_out': forms.DateInput(attrs={'type': 'date'}),
            'notes':     forms.Textarea(attrs={'rows': 3}),
        }

    def clean(self):
        cleaned   = super().clean()
        check_in  = cleaned.get('check_in')
        check_out = cleaned.get('check_out')
        if check_in and check_out and check_out <= check_in:
            raise forms.ValidationError("Check-out must be after check-in.")
        return cleaned


class ContactForm(forms.ModelForm):
    class Meta:
        model  = ContactEnquiry
        fields = ('name', 'email', 'phone', 'subject', 'message')
        widgets = {
            'message': forms.Textarea(attrs={'rows': 5}),
        }


class MpesaSTKPushForm(forms.Form):
    phone_number = forms.CharField(
        max_length=20,
        help_text='Format: 0712345678 or +254712345678',
    )
    amount = forms.IntegerField(min_value=1)
    booking_id = forms.IntegerField(required=False)

    def clean_phone_number(self):
        """
        Extract only digits and +, then validate format.
        Accepts: 0712345678, +254712345678, 254712345678, 712345678
        """
        value = self.cleaned_data['phone_number'].strip()
        # Remove spaces, dashes, commas
        value = value.replace(' ', '').replace('-', '').replace(',', '')
        
        # Extract digits and + only
        cleaned = ''.join(c for c in value if c.isdigit() or c == '+')
        
        # Must have at least 9 digits (shortest: 712345678)
        digit_count = len(cleaned.replace('+', ''))
        if digit_count < 9 or digit_count > 15:
            raise forms.ValidationError(
                f'Phone number must have 9-15 digits (got {digit_count}). '
                'Try: 0712345678 or +254712345678'
            )
        
        return cleaned
    
    def clean_amount(self):
        """Validate amount is positive."""
        value = self.cleaned_data['amount']
        if value <= 0:
            raise forms.ValidationError('Amount must be greater than 0.')
        if value > 999999:
            raise forms.ValidationError('Amount is too large (max 999,999 KES).')
        return value
