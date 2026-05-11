from django import forms
from .models import MedicalImage


class ImageUploadForm(forms.ModelForm):
    class Meta:
        model = MedicalImage
        fields = ['modality', 'image_file', 'notes']
        widgets = {
            'modality': forms.Select(attrs={'class': 'form-select'}),
            'image_file': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*,.dcm'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3,
                                           'placeholder': 'Optional clinical notes...'}),
        }
