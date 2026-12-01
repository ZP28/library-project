from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class RegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')
        labels = {
            'username': 'نام کاربری',
            'email': 'ایمیل',
            'first_name': 'نام',
            'last_name': 'نام خانوادگی',
        }
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'نام کاربری خود را وارد کنید'}),
            'email': forms.EmailInput(attrs={'placeholder': 'example@email.com'}),
            'first_name': forms.TextInput(attrs={'placeholder': 'نام خود را وارد کنید'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'نام خانوادگی خود را وارد کنید'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['username'].help_text = 'حداکثر ۱۵۰ کاراکتر؛ فقط حروف، اعداد و @/./+/-/_ مجاز است.'
        self.fields['password1'].label = 'رمز عبور'
        self.fields['password1'].help_text = 'رمز عبور باید حداقل ۸ کاراکتر باشد و تنها از حروف و اعداد تشکیل نشده باشد.'
        self.fields['password1'].widget.attrs['placeholder'] = 'رمز عبور خود را وارد کنید'
        self.fields['password2'].label = 'تکرار رمز عبور'
        self.fields['password2'].help_text = 'برای تأیید، رمز عبور را دوباره وارد کنید.'
        self.fields['password2'].widget.attrs['placeholder'] = 'رمز عبور را دوباره وارد کنید'


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        labels = {
            'first_name': 'نام',
            'last_name': 'نام خانوادگی',
            'email': 'ایمیل',
        }
        widgets = {
            'first_name': forms.TextInput(attrs={'placeholder': 'نام خود را وارد کنید'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'نام خانوادگی خود را وارد کنید'}),
            'email': forms.EmailInput(attrs={'placeholder': 'example@email.com'}),
        }
