from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Book

User = get_user_model()


class LoggedInTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="unused-in-tests")
        self.client.force_login(self.user)


class BookCrudTests(LoggedInTestCase):
    def setUp(self):
        super().setUp()
        self.book = Book.objects.create(
            owner=self.user,
            title="Dune", author="Frank Herbert", format=Book.Format.AUDIOBOOK
        )

    def test_list(self):
        resp = self.client.get(reverse("books:list"))
        self.assertContains(resp, "Dune")

    def test_filter_by_status(self):
        Book.objects.create(owner=self.user, title="Emma", author="Austen", status=Book.Status.DNF)
        resp = self.client.get(reverse("books:list"), {"status": "dnf"})
        self.assertContains(resp, "Emma")
        self.assertNotContains(resp, "Dune")

    def test_create(self):
        resp = self.client.post(
            reverse("books:create"),
            {"title": "Neuromancer", "author": "Gibson", "format": "digital",
             "status": "reading", "rating": 9},
        )
        book = Book.objects.get(title="Neuromancer")
        self.assertRedirects(resp, book.get_absolute_url())
        self.assertEqual(book.rating, 9)
        self.assertEqual(book.owner, self.user)

    def test_rating_must_be_out_of_10(self):
        for bad in (0, 11):
            resp = self.client.post(
                reverse("books:update", args=[self.book.pk]),
                {"title": "Dune", "author": "FH", "format": "physical",
                 "status": "finished", "rating": bad},
            )
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(resp.context["form"].errors["rating"])
        with self.assertRaises(ValidationError):
            Book(owner=self.user, title="x", author="y", rating=11).full_clean()

    def test_update(self):
        self.client.post(
            reverse("books:update", args=[self.book.pk]),
            {"title": "Dune Messiah", "author": "Frank Herbert",
             "format": "audiobook", "status": "reading"},
        )
        self.book.refresh_from_db()
        self.assertEqual(self.book.title, "Dune Messiah")

    def test_delete(self):
        self.client.post(reverse("books:delete", args=[self.book.pk]))
        self.assertFalse(Book.objects.exists())


class StatusActionTests(LoggedInTestCase):
    def setUp(self):
        super().setUp()
        self.book = Book.objects.create(
            owner=self.user, title="Dune", author="Frank Herbert"
        )

    def act(self, action, **data):
        return self.client.post(
            reverse("books:set_status", args=[self.book.pk, action]), data
        )

    def test_start_pause_resume_finish(self):
        self.act("start")
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.READING)
        self.assertIsNotNone(self.book.started_on)

        self.act("pause")
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.PAUSED)

        self.act("resume")
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.READING)

        self.act("finish")
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.FINISHED)
        self.assertIsNotNone(self.book.finished_on)

    def test_dnf(self):
        self.act("dnf")
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.Status.DNF)

    def test_get_not_allowed(self):
        resp = self.client.get(reverse("books:set_status", args=[self.book.pk, "dnf"]))
        self.assertEqual(resp.status_code, 405)

    def test_external_next_ignored(self):
        resp = self.act("pause", next="https://evil.example.com/")
        self.assertRedirects(resp, self.book.get_absolute_url())


class OwnershipTests(LoggedInTestCase):
    def setUp(self):
        super().setUp()
        self.bob = User.objects.create_user("bob", password="unused-in-tests")
        self.bobs_book = Book.objects.create(owner=self.bob, title="Bob's", author="B")

    def test_list_only_shows_own_books(self):
        Book.objects.create(owner=self.user, title="Alice's", author="A")
        resp = self.client.get(reverse("books:list"))
        self.assertContains(resp, "Alice&#x27;s")
        self.assertNotContains(resp, "Bob&#x27;s")

    def test_cannot_touch_other_users_books(self):
        pk = self.bobs_book.pk
        for name in ("detail", "update", "delete"):
            self.assertEqual(self.client.get(reverse(f"books:{name}", args=[pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("books:delete", args=[pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("books:set_status", args=[pk, "dnf"])).status_code, 404
        )
        self.bobs_book.refresh_from_db()
        self.assertEqual(self.bobs_book.status, Book.Status.WANT_TO_READ)

    def test_owner_cannot_be_set_via_form(self):
        self.client.post(
            reverse("books:create"),
            {"title": "Sneaky", "author": "A", "format": "physical",
             "status": "reading", "owner": self.bob.pk},
        )
        self.assertEqual(Book.objects.get(title="Sneaky").owner, self.user)


class AnonymousTests(TestCase):
    def test_book_pages_redirect_to_login(self):
        for url in (reverse("books:list"), reverse("books:create")):
            resp = self.client.get(url)
            self.assertRedirects(resp, f"{reverse('login')}?next={url}")
