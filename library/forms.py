from django import forms
from .models import Book


class BookSearchForm(forms.Form):
    q = forms.CharField(
        label='جستجو',
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'عنوان، نویسنده یا موضوع'}),
    )
    only_available = forms.BooleanField(label='فقط کتاب‌های موجود', required=False)


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['title', 'author', 'publisher', 'publish_year', 'subject', 'total_copies']
        labels = {
            'title': 'عنوان',
            'author': 'نویسنده',
            'publisher': 'ناشر',
            'publish_year': 'سال انتشار',
            'subject': 'موضوع',
            'total_copies': 'تعداد نسخه‌ها',
        }

    def save(self, commit=True):
        book = super().save(commit=False)
        if not book.pk:
            book.available_copies = book.total_copies
        if commit:
            book.save()
        return book