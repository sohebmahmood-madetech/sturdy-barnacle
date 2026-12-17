import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def assign_existing_books(apps, schema_editor):
    """Books created before accounts existed go to the first superuser."""
    Book = apps.get_model("books", "Book")
    orphans = Book.objects.filter(owner__isnull=True)
    if not orphans.exists():
        return
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    admin = User.objects.filter(is_superuser=True).order_by("pk").first()
    if admin is None:
        raise RuntimeError(
            "Existing books need an owner. Run `manage.py createsuperuser`, "
            "then re-run `manage.py migrate`."
        )
    orphans.update(owner=admin)


class Migration(migrations.Migration):
    dependencies = [
        ("books", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="book",
            name="owner",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="books",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(assign_existing_books, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="book",
            name="owner",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="books",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
