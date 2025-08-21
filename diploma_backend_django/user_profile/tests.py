from django.test import TestCase
from django.contrib.auth.models import Group, User
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch

from .models import UserProfile


class UserAuthTests(TestCase):
    def setUp(self):
        self.group = Group.objects.create(name='user')
        self.valid_data = {
            'name': 'John Doe',
            'username': 'johndoe',
            'password': 'securepassword123'
        }
        self.client = APIClient()
        self.url = reverse('user_profile:sign_up')
        self.logout_url = reverse('user_profile:sign_out')

    def test_successful_registration(self):
        response = self.client.post(self.url, self.valid_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        user = User.objects.get(username=self.valid_data['username'])
        profile = UserProfile.objects.get(full_name=self.valid_data['name'])

        self.assertEqual(user.id, response.data['user_id'])
        self.assertEqual(profile.id, response.data['profile_id'])
        self.assertTrue(user.groups.filter(name='user').exists())
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_registration_existing_username(self):
        User.objects.create_user(
            username=self.valid_data['username'],
            password='testpassword'
        )
        response = self.client.post(self.url, self.valid_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data['error'], "Пользователь с таким логином уже существует")

    def test_missing_group(self):
        Group.objects.all().delete()
        response = self.client.post(self.url, self.valid_data, format='json')
        self.assertEqual(response.data['error'], "Группа пользователей не настроена в системе")


    def test_authentication_failure_after_registration(self):
        with patch('user_profile.views.authenticate', return_value=None):
            response = self.client.post(self.url, self.valid_data, format='json')
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
            self.assertEqual(response.data['error'], "Ошибка аутентификации после регистрации")

    def test_logout(self):
        self.client.post(self.url, self.valid_data, format='json')
        response = self.client.post(self.logout_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_unique_full_name_conflict(self):
        response1 = self.client.post(self.url, self.valid_data, format='json')
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)

        data2 = self.valid_data.copy()
        data2['username'] = 'newusername'
        response2 = self.client.post(self.url, data2, format='json')
        self.assertEqual(response2.status_code, status.HTTP_201_CREATED)


from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient, APITestCase
from rest_framework import status
import json

User = get_user_model()


class SignInTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = '/sign-in'  # URL соответствует вашей конфигурации urls.py
        self.user = User.objects.create_user(
            username='testuser',
            password='testpassword'
        )

    def test_successful_signin(self):
        """Проверка успешной аутентификации."""
        payload = {
            'data': json.dumps({
                'username': 'testuser',
                'password': 'testpassword'
            })
        }
        response = self.client.post(self.url, data=payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Проверяем, что пользователь вошел в систему
        self.assertIn('_auth_user_id', self.client.session)

    def test_invalid_credentials(self):
        """Проверка неверных учетных данных."""
        payload = {
            'data': json.dumps({
                'username': 'testuser',
                'password': 'wrongpassword'
            })
        }
        response = self.client.post(self.url, data=payload)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_missing_fields(self):
        """Проверка отсутствия обязательных полей."""
        # Не хватает поля 'password'
        payload = {
            'data': json.dumps({
                'username': 'testuser'
            })
        }
        response = self.client.post(self.url, data=payload)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_invalid_json_format(self):
        """Проверка невалидного JSON."""
        payload = {
            'data': '{invalid_json}'
        }
        response = self.client.post(self.url, data=payload)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_empty_request(self):
        """Проверка пустого запроса."""
        response = self.client.post(self.url, data={})
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_nonexistent_user(self):
        """Проверка несуществующего пользователя."""
        payload = {
            'data': json.dumps({
                'username': 'unknown',
                'password': 'password'
            })
        }
        response = self.client.post(self.url, data=payload)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)