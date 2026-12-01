from django.test import TestCase
from django.urls import reverse

from .models import User


class AccountFlowTests(TestCase):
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
            first_name='عضو',
            last_name='آزمون',
        )

    def test_register_creates_member_account(self):
        response = self.client.post(reverse('register'), {
            'username': 'new_member',
            'email': 'new@example.com',
            'first_name': 'عضو',
            'last_name': 'جدید',
            'password1': 'Test@12345',
            'password2': 'Test@12345',
        })
        self.assertEqual(response.status_code, 302)

        user = User.objects.get(username='new_member')
        self.assertEqual(user.role, User.Role.MEMBER)

    def test_member_list_requires_librarian(self):
        self.client.login(username='member_test', password='Test@12345')
        response = self.client.get(reverse('user_list'))
        self.assertEqual(response.status_code, 302)

        self.client.logout()
        self.client.login(username='librarian_test', password='Test@12345')
        response = self.client.get(reverse('user_list'))
        self.assertEqual(response.status_code, 200)

    def test_member_detail_page(self):
        self.client.login(username='librarian_test', password='Test@12345')
        response = self.client.get(
            reverse('user_detail', args=[self.member.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.member.username)

    def test_profile_update(self):
        self.client.login(username='member_test', password='Test@12345')
        response = self.client.post(reverse('profile'), {
            'first_name': 'نام جدید',
            'last_name': 'نام خانوادگی جدید',
            'email': 'updated@example.com',
        })
        self.assertEqual(response.status_code, 302)

        self.member.refresh_from_db()
        self.assertEqual(self.member.first_name, 'نام جدید')
        self.assertEqual(self.member.email, 'updated@example.com')
