import json

from django.contrib.auth import login
from django.contrib.auth.decorators import login_not_required
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import RegistrationForm
from .strength import rate_password


@login_not_required
def register(request):
    if request.user.is_authenticated:
        return redirect("books:list")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return redirect("books:list")
    return render(request, "registration/register.html", {"form": form})


@login_not_required
@require_POST
def password_strength(request):
    """Rate a candidate password for the live meter on the registration page."""
    try:
        data = json.loads(request.body)
        password, username = str(data.get("password", "")), str(data.get("username", ""))
    except (ValueError, AttributeError):
        return HttpResponseBadRequest()
    return JsonResponse(rate_password(password, [username]))
