from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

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
