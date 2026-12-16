import socket
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(
    STORAGES={
        "default": {"BACKEND": "storages.backends.s3.S3Storage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class PublicPageTests(TestCase):
    def test_public_pages_render_full_html_without_htmx(self):
        pages = (
            ("home", "Ola mundo"),
            ("about", "Sobre"),
            ("contact", "Contato"),
            ("login", "Entrar"),
            ("signup", "Nova Conta"),
        )

        for url_name, heading in pages:
            with self.subTest(page=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, heading)
                self.assertContains(response, "<html")
                self.assertContains(response, 'href="/about"', html=False)

    def test_htmx_requests_use_the_partial_shell_for_navigable_pages(self):
        pages = (("home", "Ola mundo"), ("about", "Sobre"), ("contact", "Contato"))
        for url_name, heading in pages:
            with self.subTest(page=url_name):
                response = self.client.get(reverse(url_name), HTTP_HX_REQUEST="true")
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, heading)
                self.assertNotContains(response, "<!DOCTYPE html>")

    def test_contact_form_rejects_invalid_input_and_queues_valid_message(self):
        response = self.client.post(
            reverse("contact"), {"sender_email": "not-an-email"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("sender_name", response.context["form"].errors)
        self.assertIn("sender_email", response.context["form"].errors)

        with patch("core.views.send_email") as send_email:
            response = self.client.post(
                reverse("contact"),
                {
                    "sender_name": "Maria Silva",
                    "sender_email": "maria@example.com",
                    "subject": "Dúvida",
                    "message": "Olá",
                },
            )
        self.assertRedirects(response, reverse("contact"))
        send_email.enqueue.assert_called_once_with(
            "Dúvida", "Olá", "Maria Silva", "maria@example.com"
        )

    def test_signup_creates_user_and_logs_them_in(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "maria",
                "first_name": "Maria",
                "last_name": "Silva",
                "email": "maria@example.com",
                "password1": "A-strong-test-password-943!",
                "password2": "A-strong-test-password-943!",
            },
        )
        self.assertRedirects(response, reverse("home"))
        self.assertTrue(get_user_model().objects.filter(username="maria").exists())
        user_id = get_user_model().objects.get(username="maria").pk
        self.assertEqual(int(self.client.session["_auth_user_id"]), user_id)


@override_settings(
    STORAGES={
        "default": {"BACKEND": "storages.backends.s3.S3Storage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class BrowserPageTests(StaticLiveServerTestCase):
    """Browser checks for progressive navigation with and without JavaScript."""

    host = "0.0.0.0"

    def assert_navigation_works(self, *, javascript_enabled):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.connect("ws://playwright:3000/")
            context = browser.new_context(java_script_enabled=javascript_enabled)
            page = context.new_page()
            try:
                htmx_requests = []
                page.on(
                    "request",
                    lambda request: (
                        htmx_requests.append(request)
                        if request.headers.get("hx-request") == "true"
                        else None
                    ),
                )
                browser_url = self.live_server_url.replace(
                    "0.0.0.0", socket.gethostname(), 1
                )
                page.goto(browser_url)
                page.get_by_role("link", name="Sobre").click()
                page.wait_for_url("**/about")
                self.assertTrue(page.get_by_role("heading", name="Sobre").is_visible())
                if javascript_enabled:
                    self.assertTrue(
                        htmx_requests, "The click should be handled by HTMX."
                    )
                page.get_by_role("link", name="Contato").click()
                page.wait_for_url("**/contact")
                self.assertTrue(
                    page.get_by_role("heading", name="Contato").is_visible()
                )
                self.assertTrue(page.locator('form[action="/contact"]').is_visible())
            finally:
                context.close()
                browser.close()

    def test_navigation_and_contact_page_work_without_javascript(self):
        self.assert_navigation_works(javascript_enabled=False)

    def test_htmx_navigation_and_contact_page_work_with_javascript(self):
        self.assert_navigation_works(javascript_enabled=True)
