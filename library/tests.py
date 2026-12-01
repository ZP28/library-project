from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import Book, Loan
from .views import FINE_PER_DAY


class LibraryFlowTests(TestCase):
    def setUp(self):
        self.librarian = User.objects.create_user(
            username='librarian_test',
            password='Test@12345',
            role=User.Role.LIBRARIAN,
        )
        self.member = User.objects.create_user(
            username='member_test',
            password='Test@12345',
            role=User.Role.MEMBER,
        )
        self.book = Book.objects.create(
            title='کتاب آزمون',
            author='نویسنده آزمون',
            publisher='ناشر آزمون',
            publish_year=1400,
            subject='آزمون',
            total_copies=2,
            available_copies=2,
        )

    def login_member(self):
        self.client.login(username='member_test', password='Test@12345')

    def login_librarian(self):
        self.client.login(username='librarian_test', password='Test@12345')

    def test_member_can_request_loan_only_once(self):
        self.login_member()

        response = self.client.post(
            reverse('request_loan', args=[self.book.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Loan.objects.filter(member=self.member).count(),
            1,
        )

        loan = Loan.objects.get(member=self.member)
        self.assertEqual(loan.status, Loan.Status.PENDING)

        self.client.post(reverse('request_loan', args=[self.book.id]))
        self.assertEqual(
            Loan.objects.filter(member=self.member).count(),
            1,
        )

    def test_librarian_approves_loan_and_updates_availability(self):
        loan = Loan.objects.create(member=self.member, book=self.book)

        self.login_librarian()
        response = self.client.post(
            reverse('approve_loan', args=[loan.id])
        )
        self.assertEqual(response.status_code, 302)

        loan.refresh_from_db()
        self.book.refresh_from_db()

        self.assertEqual(loan.status, Loan.Status.ACTIVE)
        self.assertIsNotNone(loan.due_date)
        self.assertEqual(self.book.available_copies, 1)

    def test_return_loan_calculates_late_fine(self):
        loan = Loan.objects.create(
            member=self.member,
            book=self.book,
            status=Loan.Status.ACTIVE,
            due_date=timezone.localdate() - timedelta(days=3),
        )
        self.book.available_copies = 1
        self.book.save()

        self.login_librarian()
        response = self.client.post(
            reverse('return_loan', args=[loan.id]),
            {'fine_amount': ''},
        )
        self.assertEqual(response.status_code, 302)

        loan.refresh_from_db()
        self.book.refresh_from_db()

        self.assertEqual(loan.status, Loan.Status.RETURNED)
        self.assertEqual(loan.fine_amount, 3 * FINE_PER_DAY)
        self.assertEqual(loan.return_date, timezone.localdate())
        self.assertEqual(self.book.available_copies, 2)

    def test_return_loan_accepts_manual_fine(self):
        loan = Loan.objects.create(
            member=self.member,
            book=self.book,
            status=Loan.Status.ACTIVE,
            due_date=timezone.localdate() - timedelta(days=2),
        )

        self.login_librarian()
        self.client.post(
            reverse('return_loan', args=[loan.id]),
            {'fine_amount': 7000},
        )

        loan.refresh_from_db()
        self.assertEqual(loan.fine_amount, 7000)

    def test_renewal_request_and_approval(self):
        loan = Loan.objects.create(
            member=self.member,
            book=self.book,
            status=Loan.Status.ACTIVE,
            due_date=timezone.localdate() + timedelta(days=2),
        )

        self.login_member()
        self.client.post(reverse('request_renewal', args=[loan.id]))

        loan.refresh_from_db()
        self.assertTrue(loan.renewal_requested)

        old_due_date = loan.due_date

        self.client.logout()
        self.login_librarian()
        self.client.post(reverse('approve_renewal', args=[loan.id]))

        loan.refresh_from_db()
        self.assertFalse(loan.renewal_requested)
        self.assertEqual(loan.due_date, old_due_date + timedelta(days=14))

    def test_edit_book_keeps_borrowed_copies(self):
        self.book.available_copies = 1
        self.book.save()

        self.login_librarian()
        response = self.client.post(
            reverse('edit_book', args=[self.book.id]),
            {
                'title': self.book.title,
                'author': self.book.author,
                'publisher': self.book.publisher,
                'publish_year': self.book.publish_year,
                'subject': self.book.subject,
                'total_copies': 5,
            },
        )
        self.assertEqual(response.status_code, 302)

        self.book.refresh_from_db()
        self.assertEqual(self.book.total_copies, 5)
        self.assertEqual(self.book.available_copies, 4)

    def test_book_delete_blocked_when_loan_history_exists(self):
        Loan.objects.create(member=self.member, book=self.book)

        self.login_librarian()
        response = self.client.post(
            reverse('delete_book', args=[self.book.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Book.objects.filter(id=self.book.id).exists())

    def test_member_cannot_access_librarian_pages(self):
        self.login_member()
        response = self.client.get(reverse('loan_list'))
        self.assertEqual(response.status_code, 302)
