from django import forms
from .models import Movies


class MovieForm(forms.ModelForm):
    class Meta:
        model = Movies
        fields = [
            "kino_rasmi",
            "kino_nomi",
            "kino_haqida_qisqacha",
            "janri",
            "yil",
            "mamlakat",
            "kino_categoriyasi",
            "davomiyligi",
            "yosh_chegarasi",
            "rejisyorlar",
            "aktyorlar",
        ]
        widgets = {
            "kino_rasmi": forms.ClearableFileInput(attrs={"class": "file-input-glass"}),
            "kino_nomi": forms.TextInput(attrs={"placeholder": "Kino nomini kiriting"}),
            "kino_haqida_qisqacha": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Kino haqida qisqacha ma'lumot (ixtiyoriy)...",
            }),
            "rejisyorlar": forms.SelectMultiple(attrs={"size": 4}),
            "aktyorlar": forms.SelectMultiple(attrs={"size": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = False