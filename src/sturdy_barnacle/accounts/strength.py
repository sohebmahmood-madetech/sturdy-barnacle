from zxcvbn import zxcvbn

# zxcvbn scores 0-4. Only 0 ("too guessable") is rejected; 1+ is allowed with a warning.
LABELS = ["Very weak", "Weak", "Fair", "Strong", "Very strong"]
MAX_LENGTH = 128  # zxcvbn gets slow on very long inputs; score only a prefix


def rate_password(password: str, user_inputs: list[str] | None = None) -> dict:
    result = zxcvbn(password[:MAX_LENGTH], user_inputs=[u for u in user_inputs or [] if u])
    feedback = result["feedback"]
    return {
        "score": result["score"],
        "label": LABELS[result["score"]],
        "warning": feedback.get("warning", ""),
        "suggestions": feedback.get("suggestions", []),
    }
