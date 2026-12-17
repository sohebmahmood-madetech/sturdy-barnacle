from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("sturdy_barnacle.accounts.urls")),
    path("", include("sturdy_barnacle.books.urls")),
]
