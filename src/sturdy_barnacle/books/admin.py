from django.contrib import admin

from .models import Book


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ["title", "owner", "author", "format", "status", "rating", "updated_at"]
    list_filter = ["owner", "format", "status", "rating"]
    search_fields = ["title", "author", "narrator"]
