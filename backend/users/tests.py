from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Follow, Profile

User = get_user_model()


class AuthAPITests(APITestCase):
    def setUp(self):
        self.register_url = reverse('users:register')
        self.login_url = reverse('users:login')

    def test_auth_urls_match_expected_paths(self):
        self.assertEqual(self.register_url, '/api/auth/register')
        self.assertEqual(self.login_url, '/api/auth/login')

    def test_register_success(self):
        payload = {
            'username': 'alice',
            'email': 'alice@example.com',
            'password': 'StrongPassword123!',
        }
        response = self.client.post(self.register_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['username'], 'alice')
        self.assertEqual(response.data['email'], 'alice@example.com')
        self.assertNotIn('password', response.data)

        user = User.objects.get(username='alice')
        self.assertTrue(user.check_password('StrongPassword123!'))

    def test_register_missing_fields_fails(self):
        response = self.client.post(self.register_url, {'username': 'alice'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)
        self.assertIn('password', response.data)

    def test_register_duplicate_username_fails(self):
        User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
        )
        payload = {
            'username': 'alice',
            'email': 'other@example.com',
            'password': 'StrongPassword123!',
        }
        response = self.client.post(self.register_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)

    def test_register_duplicate_email_fails(self):
        User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
        )
        payload = {
            'username': 'bob',
            'email': 'ALICE@example.com',
            'password': 'StrongPassword123!',
        }
        response = self.client.post(self.register_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_register_invalid_email_fails(self):
        payload = {
            'username': 'alice',
            'email': 'not-an-email',
            'password': 'StrongPassword123!',
        }
        response = self.client.post(self.register_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_register_weak_password_fails(self):
        payload = {
            'username': 'alice',
            'email': 'alice@example.com',
            'password': '123',
        }
        response = self.client.post(self.register_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.data)

    def test_login_success_returns_valid_token(self):
        user = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
        )
        response = self.client.post(
            self.login_url,
            {'username': 'alice', 'password': 'StrongPassword123!'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)

        token = Token.objects.get(user=user)
        self.assertEqual(response.data['token'], token.key)

        auth_user, auth_token = TokenAuthentication().authenticate_credentials(
            response.data['token']
        )
        self.assertEqual(auth_user, user)
        self.assertEqual(auth_token, token)

    def test_login_wrong_password_fails(self):
        User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
        )
        response = self.client.post(
            self.login_url,
            {'username': 'alice', 'password': 'WrongPassword!'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn('token', response.data)

    def test_login_nonexistent_user_fails(self):
        response = self.client.post(
            self.login_url,
            {'username': 'nobody', 'password': 'StrongPassword123!'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn('token', response.data)

    def test_login_missing_fields_fails(self):
        response = self.client.post(self.login_url, {'username': 'alice'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.data)


class UserModelTests(TestCase):
    def test_profile_auto_created_on_user_create(self):
        user = User.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='StrongPassword123!',
        )

        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertEqual(user.profile.user, user)

    def test_profile_auto_created_on_register_api(self):
        response = self.client.post(
            reverse('users:register'),
            {
                'username': 'charlie',
                'email': 'charlie@example.com',
                'password': 'StrongPassword123!',
            },
            content_type='application/json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='charlie')
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_duplicate_follow_fails(self):
        u1 = User.objects.create_user(username='u1', password='StrongPassword123!')
        u2 = User.objects.create_user(username='u2', password='StrongPassword123!')
        Follow.objects.create(follower=u1, following=u2)

        with self.assertRaises(IntegrityError):
            Follow.objects.create(follower=u1, following=u2)

    def test_self_follow_fails(self):
        u1 = User.objects.create_user(username='u1', password='StrongPassword123!')

        with self.assertRaises(IntegrityError):
            Follow.objects.create(follower=u1, following=u1)

    def test_deleting_user_cascades_profile_and_follows(self):
        u1 = User.objects.create_user(username='u1', password='StrongPassword123!')
        u2 = User.objects.create_user(username='u2', password='StrongPassword123!')
        Follow.objects.create(follower=u1, following=u2)
        Follow.objects.create(follower=u2, following=u1)

        u1.delete()

        self.assertEqual(Profile.objects.filter(user__username='u1').count(), 0)
        self.assertEqual(Follow.objects.count(), 0)

    def test_profile_bio_max_length_validation(self):
        user = User.objects.create_user(username='u1', password='StrongPassword123!')
        profile = user.profile

        profile.bio = 'a' * 150
        profile.full_clean()

        profile.bio = 'a' * 151
        with self.assertRaises(ValidationError) as ctx:
            profile.full_clean()
        self.assertIn('bio', ctx.exception.message_dict)
