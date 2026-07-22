from django import forms
from django.conf import settings


class SearchForm(forms.Form):
    question = forms.CharField(
        max_length=settings.MAX_QUERY_LENGTH,
        min_length=8,
        strip=True,
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "placeholder": (
                    "I am building a tool to compare housing affordability "
                    "and average income across UK regions…"
                ),
                "class": "form-control query-input",
                "aria-label": "Describe the data you need",
            }
        ),
    )
    geography = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "e.g. United Kingdom"}
        ),
    )
    preferred_format = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Any format"),
            ("CSV", "CSV"),
            ("API", "API"),
            ("JSON", "JSON"),
            ("GeoJSON", "GeoJSON"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    open_licence = forms.BooleanField(
        required=False, widget=forms.CheckboxInput(attrs={"class": "form-check-input"})
    )
