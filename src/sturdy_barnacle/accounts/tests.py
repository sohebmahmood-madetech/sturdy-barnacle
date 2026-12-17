import json

from django.contrib.auth import get_user_model
from django.db.models import F
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
GOOD_PASSWORD = "correct horse battery"


class RegistrationTests(TestCase):
    def register(self, username="alice", p1=GOOD_PASSWORD, p2=None):
        return self.client.post(
            reverse("register"),
            {"username": username, "password1": p1, "password2": p1 if p2 is None else p2},
        )

    def test_success_logs_in_and_hashes_password(self):
        resp = self.register()
        self.assertRedirects(resp, reverse("books:list"))
        user = User.objects.get(username="alice")
        self.assertNotEqual(user.password, GOOD_PASSWORD)
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        self.assertTrue(user.check_password(GOOD_PASSWORD))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_passwords_must_match(self):
        resp = self.register(p2="correct horse battery!")
        self.assertIn("password2", resp.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_must_be_more_than_8_characters(self):
        resp = self.register(p1="x7#kQ9!m")  # exactly 8, otherwise strong
        self.assertIn("password2", resp.context["form"].errors)
        self.assertRedirects(self.register(p1="x7#kQ9!mZ"), reverse("books:list"))  # 9 is fine
        self.assertTrue(User.objects.filter(username="alice").exists())

    def test_rejects_very_predictable_passwords(self):
        for pw in ("password123", "qwertyuiop", "aaaaaaaaaaaa", "alice12345"):
            resp = self.register(p1=pw)
            self.assertEqual(resp.status_code, 200, pw)
            self.assertIn("password2", resp.context["form"].errors, pw)
        self.assertFalse(User.objects.exists())

    def test_allows_weak_but_not_terrible_passwords(self):
        # zxcvbn score 1: shown as "Weak" on the page, but not rejected
        resp = self.register(p1="bookshelf1")
        self.assertRedirects(resp, reverse("books:list"))

    def test_duplicate_username(self):
        User.objects.create_user("alice", password=GOOD_PASSWORD)
        resp = self.register()
        self.assertIn("username", resp.context["form"].errors)


class LoginTests(TestCase):
    def setUp(self):
        User.objects.create_user("alice", password=GOOD_PASSWORD)

    def test_correct_password(self):
        resp = self.client.post(
            reverse("login"), {"username": "alice", "password": GOOD_PASSWORD}
        )
        self.assertRedirects(resp, reverse("books:list"))

    def test_wrong_password(self):
        resp = self.client.post(reverse("login"), {"username": "alice", "password": "nope"})
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout(self):
        self.client.force_login(User.objects.get(username="alice"))
        resp = self.client.post(reverse("logout"))
        self.assertRedirects(resp, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class BruteForceTests(TestCase):
    def setUp(self):
        User.objects.create_user("alice", password=GOOD_PASSWORD)
        User.objects.create_user("bob", password=GOOD_PASSWORD)

    def attempt(self, username="alice", password="wrong-password", ip="10.0.0.1"):
        return self.client.post(
            reverse("login"),
            {"username": username, "password": password},
            REMOTE_ADDR=ip,
        )

    def test_locked_out_after_5_failures_even_with_right_password(self):
        for _ in range(4):
            self.assertEqual(self.attempt().status_code, 200)
        resp = self.attempt()  # 5th failure triggers the lockout
        self.assertEqual(resp.status_code, 429)
        self.assertContains(resp, "Too many failed login attempts", status_code=429)
        self.assertContains(resp, "15 minutes", status_code=429)

        resp = self.attempt(password=GOOD_PASSWORD)
        self.assertEqual(resp.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_lockout_covers_every_account_from_that_ip(self):
        for _ in range(5):
            self.attempt(username="alice")
        self.assertEqual(self.attempt(username="bob", password=GOOD_PASSWORD).status_code, 429)

    def test_other_ips_unaffected(self):
        for _ in range(5):
            self.attempt()
        resp = self.attempt(password=GOOD_PASSWORD, ip="10.0.0.2")
        self.assertRedirects(resp, reverse("books:list"))

    def test_lockout_expires_after_cooloff(self):
        from datetime import timedelta

        from axes.models import AccessAttempt

        for _ in range(5):
            self.attempt()
        AccessAttempt.objects.update(attempt_time=F("attempt_time") - timedelta(minutes=16))
        resp = self.attempt(password=GOOD_PASSWORD)
        self.assertRedirects(resp, reverse("books:list"))

    def test_success_resets_failure_count(self):
        for _ in range(4):
            self.attempt()
        self.attempt(password=GOOD_PASSWORD)
        self.client.post(reverse("logout"))
        for _ in range(4):
            self.assertEqual(self.attempt().status_code, 200)


class PasswordStrengthEndpointTests(TestCase):
    def rate(self, password, username=""):
        resp = self.client.post(
            reverse("password_strength"),
            json.dumps({"password": password, "username": username}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        return resp.json()

    def test_scores(self):
        self.assertEqual(self.rate("password")["score"], 0)
        self.assertEqual(self.rate(GOOD_PASSWORD)["label"], "Very strong")

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(reverse("password_strength")).status_code, 405)

    def test_register_page_has_meter(self):
        resp = self.client.get(reverse("register"))
        self.assertContains(resp, "data-strength-meter")
        self.assertContains(resp, "accounts/strength.js")
