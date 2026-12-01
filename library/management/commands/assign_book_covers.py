from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from library.models import Book


COVER_MAP = {
    'کلیدر': ('book_covers/kelidar.jpg', None),
    'سووشون': ('book_covers/savushun.jpg', None),
    'تاریخ ایران باستان': ('book_covers/ancient_iran.jpg', None),
    'چنین گفت زرتشت': ('book_covers/zarathustra.jpg', None),
    'روانشناسی شخصیت': ('book_covers/personality.jpg', None),
    'برنامه‌نویسی پایتون': ('book_covers/python.jpg', None),
    'طراحی پایگاه داده': ('book_covers/database.jpg', None),
    'هنر رنگ': ('book_covers/art_color.jpg', None),
    'قصه‌های خوب برای بچه‌های خوب': ('book_covers/children_stories.jpg', None),
    'شازده کوچولو': ('book_covers/little_prince.jpg', None),
    'سمفونی مردگان': ('book_covers/symphony.jpg', None),
    'Python Basics': ('book_covers/python.jpg', 'برنامه‌نویسی'),
    'Web Development': ('book_covers/web.jpg', 'برنامه‌نویسی'),
    'Embedded Systems': ('book_covers/electronics.jpg', 'الکترونیک'),
    'shazde kuchulu': ('book_covers/little_prince.jpg', 'کودک و نوجوان'),
}

SUBJECT_FALLBACK = {
    'ادبیات داستانی': 'book_covers/savushun.jpg',
    'داستانی': 'book_covers/savushun.jpg',
    'رمان': 'book_covers/kelidar.jpg',
    'تاریخ': 'book_covers/ancient_iran.jpg',
    'فلسفه': 'book_covers/zarathustra.jpg',
    'روانشناسی': 'book_covers/personality.jpg',
    'فناوری اطلاعات': 'book_covers/python.jpg',
    'هنر': 'book_covers/art_color.jpg',
    'کودک و نوجوان': 'book_covers/children_stories.jpg',
    'برنامه‌نویسی': 'book_covers/python.jpg',
    'الکترونیک': 'book_covers/electronics.jpg',
}


class Command(BaseCommand):
    help = 'انتساب تصویر جلد متناسب با موضوع به همه کتاب‌ها'

    def handle(self, *args, **options):
        updated = 0
        missing_files = set()

        for book in Book.objects.all():
            cover, subject = COVER_MAP.get(
                book.title,
                (SUBJECT_FALLBACK.get(book.subject), None),
            )

            if not cover:
                self.stdout.write(
                    self.style.WARNING(
                        f'برای کتاب «{book.title}» تصویری پیدا نشد.'
                    )
                )
                continue

            cover_path = Path(settings.MEDIA_ROOT) / cover
            if not cover_path.exists():
                missing_files.add(cover)
                self.stdout.write(
                    self.style.ERROR(
                        f'فایل تصویر پیدا نشد: {cover_path}'
                    )
                )
                continue

            book.cover = cover
            fields = ['cover']

            if subject and book.subject != subject:
                book.subject = subject
                fields.append('subject')

            book.save(update_fields=fields)
            updated += 1

            self.stdout.write(
                f'کتاب «{book.title}» ← {cover}'
            )

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'تصویر جلد برای {updated} کتاب ثبت شد.'
            )
        )

        if missing_files:
            self.stdout.write(
                self.style.WARNING(
                    'برخی فایل‌های تصویر موجود نبودند: '
                    + '، '.join(sorted(missing_files))
                )
            )
