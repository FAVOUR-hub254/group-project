from django import forms
from django.contrib.auth.forms import UserCreationForm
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
