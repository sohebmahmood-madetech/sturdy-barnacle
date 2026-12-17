from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import BookForm
from .models import Book


class OwnedBooksMixin:
    """Restrict every book view to the logged-in user's own books (others 404)."""

    model = Book

    def get_queryset(self):
        return Book.objects.filter(owner=self.request.user)


class BookListView(OwnedBooksMixin, ListView):
    paginate_by = 25

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.GET
        if q := params.get("q", "").strip():
            qs = qs.filter(Q(title__icontains=q) | Q(author__icontains=q))
        if (status := params.get("status")) in Book.Status.values:
            qs = qs.filter(status=status)
        if (fmt := params.get("format")) in Book.Format.values:
            qs = qs.filter(format=fmt)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        ctx.update(
            statuses=Book.Status.choices,
            formats=Book.Format.choices,
            current_q=self.request.GET.get("q", ""),
            current_status=self.request.GET.get("status", ""),
            current_format=self.request.GET.get("format", ""),
            querystring=params.urlencode(),
        )
        return ctx


class BookDetailView(OwnedBooksMixin, DetailView):
    pass


class BookCreateView(CreateView):
    model = Book
    form_class = BookForm

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, f"Added “{form.instance.title}”.")
        return super().form_valid(form)


class BookUpdateView(OwnedBooksMixin, UpdateView):
    form_class = BookForm

    def form_valid(self, form):
        messages.success(self.request, f"Updated “{form.instance.title}”.")
        return super().form_valid(form)


class BookDeleteView(OwnedBooksMixin, DeleteView):
    success_url = reverse_lazy("books:list")

    def form_valid(self, form):
        messages.success(self.request, f"Deleted “{self.object.title}”.")
        return super().form_valid(form)


# Quick status transitions: action name -> (new status, message verb)
STATUS_ACTIONS = {
    "start": (Book.Status.READING, "Started"),
    "pause": (Book.Status.PAUSED, "Paused"),
    "resume": (Book.Status.READING, "Resumed"),
    "finish": (Book.Status.FINISHED, "Finished"),
    "dnf": (Book.Status.DNF, "Marked as DNF:"),
}


@require_POST
def set_status(request, pk, action):
    book = get_object_or_404(Book, pk=pk, owner=request.user)
    if action not in STATUS_ACTIONS:
        messages.error(request, "Unknown action.")
        return redirect(book)
    new_status, verb = STATUS_ACTIONS[action]
    today = timezone.localdate()
    book.status = new_status
    if action == "start" and not book.started_on:
        book.started_on = today
    if action in ("finish", "dnf") and not book.finished_on:
        book.finished_on = today
    book.save()
    messages.success(request, f"{verb} “{book.title}”.")
    next_url = request.POST.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect(book)
