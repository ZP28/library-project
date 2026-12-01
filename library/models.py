from django.db import models
from django.conf import settings

class Book(models.Model):
    title = models.CharField(max_length=200, db_index=True)
    author = models.CharField(max_length=150, db_index=True)
    publisher = models.CharField(max_length=150)
    publish_year = models.PositiveSmallIntegerField()
    subject = models.CharField(max_length=100, db_index=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    cover = models.ImageField(
        upload_to='book_covers/',
        blank=True,
        null=True,
        verbose_name='تصویر جلد کتاب',
    )
 
    @property
    def is_available(self):
        return self.available_copies > 0
 
    def __str__(self):
        return self.title
 
 
class Loan(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تایید"
        REJECTED = "rejected", "رد شده"
        ACTIVE = "active", "امانت داده شده"
        RETURNED = "returned", "بازگردانده شده"
 
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loans")
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="loans")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField(null=True, blank=True)
    return_date = models.DateField(null=True, blank=True)
    renewal_requested = models.BooleanField(default=False)  # تمدید در انتظار تایید
    fine_amount = models.PositiveIntegerField(default=0)    # هنگام بازگشت محاسبه می‌شود

    def __str__(self):
        return f'{self.book.title} — {self.member.username}'
 