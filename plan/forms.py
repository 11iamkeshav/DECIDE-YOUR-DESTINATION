from django import forms
from .models import Trip

class TripForm(forms.ModelForm):

    class Meta:
        model = Trip

        fields = [
            'destination',
            'start_date',
            'end_date',
            'budget',
            'travellers'
        ]
        widgets = {
    'start_date': forms.DateInput(
        attrs={'type': 'date'}
    ),
    'end_date': forms.DateInput(
        attrs={'type': 'date'}
    ),
}

        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }
