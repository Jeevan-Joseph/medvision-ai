from django import forms
from .models import Diagnosis, RadiologistAnnotation


class DoctorReviewForm(forms.ModelForm):
    is_ai_accepted = forms.NullBooleanField(
        widget=forms.RadioSelect(choices=[
            (True, 'Accept AI Diagnosis'),
            (False, 'Override with my diagnosis'),
        ]),
        required=False,
        label='AI Decision'
    )

    class Meta:
        model = Diagnosis
        fields = ['is_ai_accepted', 'final_diagnosis', 'doctor_notes']
        widgets = {
            'final_diagnosis': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your diagnosis (leave blank to accept AI)'
            }),
            'doctor_notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Add clinical notes, observations...'
            }),
        }


class RadiologistAnnotationForm(forms.ModelForm):
    agrees_with_ai = forms.NullBooleanField(
        widget=forms.RadioSelect(choices=[
            (True, 'Agree with AI'),
            (False, 'Disagree with AI'),
            (None, 'Uncertain'),
        ]),
        required=False
    )

    class Meta:
        model = RadiologistAnnotation
        fields = ['agrees_with_ai', 'annotation_text']
        widgets = {
            'annotation_text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Add your radiological annotation...'
            }),
        }
