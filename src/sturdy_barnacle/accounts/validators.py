from django.core.exceptions import ValidationError

from .strength import rate_password


class ZxcvbnValidator:
    """Reject only passwords zxcvbn rates below `min_score` (default: score 0, too guessable)."""

    def __init__(self, min_score: int = 1):
        self.min_score = min_score

    def validate(self, password, user=None):
        inputs = [getattr(user, "username", "")] if user else []
        rating = rate_password(password, inputs)
        if rating["score"] < self.min_score:
            msg = "This password is too easy to guess."
            if rating["warning"]:
                msg += f" {rating['warning']}"
            raise ValidationError(msg, code="password_too_guessable")

    def get_help_text(self):
        return "Your password can't be very predictable (e.g. a common word or pattern)."
