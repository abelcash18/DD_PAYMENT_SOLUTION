import os
import unittest
from unittest.mock import patch

from app import app

class AppRoutesTest(unittest.TestCase):

    def setUp(self):
        app.testing = True
        self.client = app.test_client()

    def test_home_redirect(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'DD Payment', response.data)

    def test_admin_login_page(self):
        response = self.client.get('/admin/login')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Admin Login', response.data)

    def test_admin_settings_redirects_without_login(self):
        response = self.client.get('/admin/settings', follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.headers['Location'])

    @patch('app.PAYSTACK_CONNECT_CLIENT_ID', 'test_client_id')
    @patch('app.PAYSTACK_CONNECT_CLIENT_SECRET', 'test_client_secret')
    @patch('app.PAYSTACK_OAUTH_AUTHORIZE_URL', 'https://paystack.com/connect/authorize')
    def test_connect_paystack_requires_login(self):
        response = self.client.get('/connect-paystack')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.headers['Location'])


if __name__ == '__main__':
    unittest.main()
