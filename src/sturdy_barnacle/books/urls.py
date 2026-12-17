from django.urls import path

from . import views

app_name = "books"

urlpatterns = [
    path("", views.BookListView.as_view(), name="list"),
    path("books/new/", views.BookCreateView.as_view(), name="create"),
    path("books/<int:pk>/", views.BookDetailView.as_view(), name="detail"),
    path("books/<int:pk>/edit/", views.BookUpdateView.as_view(), name="update"),
    path("books/<int:pk>/delete/", views.BookDeleteView.as_view(), name="delete"),
    path("books/<int:pk>/<slug:action>/", views.set_status, name="set_status"),
]
