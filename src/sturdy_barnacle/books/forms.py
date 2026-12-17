from django import forms

from .models import Book


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            "title",
            "author",
            "format",
            "narrator",
            "status",
            "rating",
            "started_on",
            "finished_on",
            "notes",
        ]
        widgets = {
            "rating": forms.NumberInput(attrs={"min": 1, "max": 10}),
            "started_on": forms.DateInput(attrs={"type": "date"}),
            "finished_on": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 4}),
        }

    def clean(self):
        cleaned = super().clean()
        started, finished = cleaned.get("started_on"), cleaned.get("finished_on")
        if started and finished and finished < started:
            self.add_error("finished_on", "Can't finish before you started.")
        return cleaned
