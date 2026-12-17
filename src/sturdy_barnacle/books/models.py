from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class Book(models.Model):
    class Format(models.TextChoices):
        PHYSICAL = "physical", "Physical"
        DIGITAL = "digital", "Digital (ebook)"
        AUDIOBOOK = "audiobook", "Audiobook"

    class Status(models.TextChoices):
        WANT_TO_READ = "want_to_read", "Want to read"
        READING = "reading", "Reading"
        PAUSED = "paused", "Paused"
        FINISHED = "finished", "Finished"
        DNF = "dnf", "Did not finish"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="books"
    )
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    format = models.CharField(max_length=20, choices=Format, default=Format.PHYSICAL)
    narrator = models.CharField(
        max_length=255, blank=True, help_text="For audiobooks."
    )
    status = models.CharField(
        max_length=20, choices=Status, default=Status.WANT_TO_READ
    )
    rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Out of 10.",
    )
    started_on = models.DateField(null=True, blank=True)
    finished_on = models.DateField(
        null=True, blank=True, help_text="Date finished or abandoned."
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__isnull=True)
                | models.Q(rating__gte=1, rating__lte=10),
                name="book_rating_1_to_10",
            )
        ]

    def __str__(self) -> str:
        return f"{self.title} by {self.author}"

    def get_absolute_url(self) -> str:
        return reverse("books:detail", args=[self.pk])
