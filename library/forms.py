from django import forms
from django.utils import timezone

from .models import Book


class BookSearchForm(forms.Form):
    q = forms.CharField(
        label='جستجو',
        required=False,
        widget=forms.TextInput(
            attrs={'placeholder': 'عنوان، نویسنده یا موضوع'}
        ),
    )
    only_available = forms.BooleanField(
        label='فقط کتاب‌های موجود',
        required=False,
    )


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            'title',
            'author',
            'publisher',
            'publish_year',
            'subject',
            'total_copies',
            'cover',
        ]
        labels = {
            'title': 'عنوان',
            'author': 'نویسنده',
            'publisher': 'ناشر',
            'publish_year': 'سال انتشار',
            'subject': 'موضوع',
            'total_copies': 'تعداد نسخه‌ها',
            'cover': 'تصویر جلد کتاب',
        }
        help_texts = {
            'cover': 'یک تصویر مناسب با موضوع کتاب انتخاب کنید (اختیاری).',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'مثلاً: کلیدر'}),
            'author': forms.TextInput(attrs={'placeholder': 'مثلاً: محمود دولت‌آبادی'}),
            'publisher': forms.TextInput(attrs={'placeholder': 'مثلاً: نشر چشمه'}),
            'publish_year': forms.NumberInput(attrs={'placeholder': 'مثلاً: ۱۳۶۴', 'min': 1000}),
            'subject': forms.TextInput(attrs={'placeholder': 'مثلاً: ادبیات داستانی'}),
            'total_copies': forms.NumberInput(attrs={'placeholder': 'تعداد نسخه‌های موجود', 'min': 1}),
            'cover': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
        }

    def clean_cover(self):
        cover = self.cleaned_data.get('cover')
        if cover and hasattr(cover, 'size') and cover.size > 3 * 1024 * 1024:
            raise forms.ValidationError(
                'حجم تصویر جلد باید کمتر از ۳ مگابایت باشد.'
            )
        return cover

    def clean_publish_year(self):
        year = self.cleaned_data['publish_year']
        current_year = timezone.localdate().year
        if year < 1000 or year > current_year + 1:
            raise forms.ValidationError(
                'سال انتشار باید بین ۱۰۰۰ و سال جاری باشد.'
            )
        return year

    def clean_total_copies(self):
        copies = self.cleaned_data['total_copies']
        if copies < 1:
            raise forms.ValidationError('تعداد نسخه‌ها باید حداقل ۱ باشد.')
        return copies

    def save(self, commit=True):
        book = super().save(commit=False)
        if not book.pk:
            book.available_copies = book.total_copies
        if commit:
            book.save()
        return book


class BookChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f'{obj.title} — {obj.author}'


class LoanRequestForm(forms.Form):
    book = BookChoiceField(
        queryset=Book.objects.none(),
        label='کتاب مورد نظر',
        empty_label='--- یک کتاب انتخاب کنید ---',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['book'].queryset = (
            Book.objects.filter(available_copies__gt=0).order_by('title')
        )
        self.fields['book'].error_messages = {
            'required': 'انتخاب کتاب الزامی است.',
            'invalid_choice': 'کتاب انتخاب‌شده معتبر یا موجود نیست.',
        }


class ReturnBookForm(forms.Form):
    fine_amount = forms.IntegerField(
        label='مبلغ جریمه (تومان)',
        required=False,
        min_value=0,
        widget=forms.NumberInput(
            attrs={'placeholder': 'مبلغ جریمه را وارد کنید', 'min': 0}
        ),
    )
