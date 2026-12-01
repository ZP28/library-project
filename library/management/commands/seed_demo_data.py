from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from library.models import Book, Loan


LIBRARIAN_PASSWORD = 'Library@1404'
MEMBER_PASSWORD = 'Member@1404'

DEMO_USERS = [
    {
        'username': 'librarian',
        'password': LIBRARIAN_PASSWORD,
        'role': User.Role.LIBRARIAN,
        'first_name': 'مریم',
        'last_name': 'کتابدار',
        'email': 'librarian@example.com',
        'is_staff': True,
    },
    {
        'username': 'sara',
        'password': MEMBER_PASSWORD,
        'role': User.Role.MEMBER,
        'first_name': 'سارا',
        'last_name': 'احمدی',
        'email': 'sara@example.com',
        'is_staff': False,
    },
    {
        'username': 'reza',
        'password': MEMBER_PASSWORD,
        'role': User.Role.MEMBER,
        'first_name': 'رضا',
        'last_name': 'محمدی',
        'email': 'reza@example.com',
        'is_staff': False,
    },
    {
        'username': 'mina',
        'password': MEMBER_PASSWORD,
        'role': User.Role.MEMBER,
        'first_name': 'مینا',
        'last_name': 'کریمی',
        'email': 'mina@example.com',
        'is_staff': False,
    },
    {
        'username': 'amir',
        'password': MEMBER_PASSWORD,
        'role': User.Role.MEMBER,
        'first_name': 'امیر',
        'last_name': 'رضایی',
        'email': 'amir@example.com',
        'is_staff': False,
    },
]

DEMO_BOOKS = [
    {
        'title': 'کلیدر',
        'author': 'محمود دولت‌آبادی',
        'publisher': 'نشر چشمه',
        'publish_year': 1364,
        'subject': 'ادبیات داستانی',
        'total_copies': 4,
        'cover': 'book_covers/kelidar.jpg',
    },
    {
        'title': 'سووشون',
        'author': 'سیمین دانشور',
        'publisher': 'انتشارات خوارزمی',
        'publish_year': 1348,
        'subject': 'ادبیات داستانی',
        'total_copies': 3,
        'cover': 'book_covers/savushun.jpg',
    },
    {
        'title': 'تاریخ ایران باستان',
        'author': 'حسن پیرنیا',
        'publisher': 'انتشارات دنیای کتاب',
        'publish_year': 1380,
        'subject': 'تاریخ',
        'total_copies': 2,
        'cover': 'book_covers/ancient_iran.jpg',
    },
    {
        'title': 'چنین گفت زرتشت',
        'author': 'فریدریش نیچه',
        'publisher': 'نشر مرکز',
        'publish_year': 1390,
        'subject': 'فلسفه',
        'total_copies': 2,
        'cover': 'book_covers/zarathustra.jpg',
    },
    {
        'title': 'روانشناسی شخصیت',
        'author': 'یوسف کریمی',
        'publisher': 'انتشارات ویرایش',
        'publish_year': 1398,
        'subject': 'روانشناسی',
        'total_copies': 3,
        'cover': 'book_covers/personality.jpg',
    },
    {
        'title': 'برنامه‌نویسی پایتون',
        'author': 'مهرداد آذرپاد',
        'publisher': 'انتشارات نص',
        'publish_year': 1400,
        'subject': 'فناوری اطلاعات',
        'total_copies': 3,
        'cover': 'book_covers/python.jpg',
    },
    {
        'title': 'طراحی پایگاه داده',
        'author': 'امیرحسین صادقی',
        'publisher': 'انتشارات دانشگاه تهران',
        'publish_year': 1399,
        'subject': 'فناوری اطلاعات',
        'total_copies': 2,
        'cover': 'book_covers/database.jpg',
    },
    {
        'title': 'هنر رنگ',
        'author': 'یوهانس ایتن',
        'publisher': 'انتشارات سروش',
        'publish_year': 1395,
        'subject': 'هنر',
        'total_copies': 2,
        'cover': 'book_covers/art_color.jpg',
    },
    {
        'title': 'قصه‌های خوب برای بچه‌های خوب',
        'author': 'مهدی آذریزدی',
        'publisher': 'انتشارات امیرکبیر',
        'publish_year': 1350,
        'subject': 'کودک و نوجوان',
        'total_copies': 5,
        'cover': 'book_covers/children_stories.jpg',
    },
]

DEMO_LOANS = [
    {
        'member': 'sara',
        'book': 'کلیدر',
        'status': Loan.Status.ACTIVE,
        'due_offset': 5,
        'requested_offset': 9,
        'renewal_requested': False,
    },
    {
        'member': 'reza',
        'book': 'برنامه‌نویسی پایتون',
        'status': Loan.Status.ACTIVE,
        'due_offset': -4,
        'requested_offset': 18,
        'renewal_requested': False,
    },
    {
        'member': 'mina',
        'book': 'سووشون',
        'status': Loan.Status.RETURNED,
        'due_offset': -20,
        'return_offset': -18,
        'requested_offset': 34,
        'fine_amount': 0,
    },
    {
        'member': 'amir',
        'book': 'تاریخ ایران باستان',
        'status': Loan.Status.RETURNED,
        'due_offset': -25,
        'return_offset': -15,
        'requested_offset': 39,
        'fine_amount': 50000,
    },
    {
        'member': 'sara',
        'book': 'روانشناسی شخصیت',
        'status': Loan.Status.PENDING,
        'requested_offset': 1,
    },
    {
        'member': 'reza',
        'book': 'قصه‌های خوب برای بچه‌های خوب',
        'status': Loan.Status.PENDING,
        'requested_offset': 2,
    },
    {
        'member': 'amir',
        'book': 'هنر رنگ',
        'status': Loan.Status.ACTIVE,
        'due_offset': 10,
        'requested_offset': 4,
        'renewal_requested': True,
    },
    {
        'member': 'mina',
        'book': 'چنین گفت زرتشت',
        'status': Loan.Status.REJECTED,
        'requested_offset': 12,
    },
]


class Command(BaseCommand):
    help = 'ساخت داده‌های نمونه فارسی برای کتابخانه (کاربران، کتاب‌ها و امانت‌ها)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='حذف امانت‌های کاربران نمونه قبل از ساخت داده جدید',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()
        now = timezone.now()

        demo_usernames = [item['username'] for item in DEMO_USERS]

        if options['reset']:
            deleted_count, _ = Loan.objects.filter(
                member__username__in=demo_usernames
            ).delete()
            self.stdout.write(
                self.style.WARNING(
                    f'امانت‌های قبلی کاربران نمونه حذف شدند ({deleted_count} مورد).'
                )
            )

        users = {}

        for item in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=item['username'],
                defaults={
                    'first_name': item['first_name'],
                    'last_name': item['last_name'],
                    'email': item['email'],
                    'role': item['role'],
                    'is_staff': item['is_staff'],
                },
            )

            user.first_name = item['first_name']
            user.last_name = item['last_name']
            user.email = item['email']
            user.role = item['role']
            user.is_staff = item['is_staff']
            user.is_active = True
            user.set_password(item['password'])
            user.save()

            users[item['username']] = user

            status = 'ایجاد شد' if created else 'به‌روزرسانی شد'
            self.stdout.write(
                f'کاربر {item["username"]} ({item["role"]}) {status}.'
            )

        books = {}

        for item in DEMO_BOOKS:
            book, created = Book.objects.update_or_create(
                title=item['title'],
                defaults={
                    'author': item['author'],
                    'publisher': item['publisher'],
                    'publish_year': item['publish_year'],
                    'subject': item['subject'],
                    'total_copies': item['total_copies'],
                    'cover': item['cover'],
                },
            )
            books[item['title']] = book

            status = 'ایجاد شد' if created else 'به‌روزرسانی شد'
            self.stdout.write(
                f'کتاب «{item["title"]}» {status}.'
            )

        for item in DEMO_LOANS:
            member = users[item['member']]
            book = books[item['book']]

            loan = Loan.objects.filter(
                member=member,
                book=book,
                status=item['status'],
            ).first()

            due_date = None
            if 'due_offset' in item:
                due_date = today + timedelta(days=item['due_offset'])

            return_date = None
            if 'return_offset' in item:
                return_date = today + timedelta(days=item['return_offset'])

            if loan is None:
                loan = Loan.objects.create(
                    member=member,
                    book=book,
                    status=item['status'],
                    due_date=due_date,
                    return_date=return_date,
                    renewal_requested=item.get('renewal_requested', False),
                    fine_amount=item.get('fine_amount', 0),
                )
            else:
                loan.due_date = due_date
                loan.return_date = return_date
                loan.renewal_requested = item.get('renewal_requested', False)
                loan.fine_amount = item.get('fine_amount', 0)
                loan.save()

            if 'requested_offset' in item:
                Loan.objects.filter(pk=loan.pk).update(
                    requested_at=now - timedelta(days=item['requested_offset'])
                )

        for book in Book.objects.all():
            active_count = book.loans.filter(
                status=Loan.Status.ACTIVE
            ).count()
            book.available_copies = max(
                book.total_copies - active_count,
                0,
            )
            book.save(update_fields=['available_copies'])

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('داده‌های نمونه با موفقیت آماده شدند.'))
        self.stdout.write('')
        self.stdout.write('حساب‌های آزمایشی:')
        self.stdout.write(
            f'  کتابدار: librarian / {LIBRARIAN_PASSWORD}'
        )
        self.stdout.write(
            f'  اعضا: sara، reza، mina، amir / {MEMBER_PASSWORD}'
        )
        self.stdout.write('')
        self.stdout.write(
            f'تعداد کتاب‌ها: {Book.objects.count()} | '
            f'تعداد امانت‌ها: {Loan.objects.count()} | '
            f'تعداد اعضا: {User.objects.filter(role=User.Role.MEMBER).count()}'
        )
