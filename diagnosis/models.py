from django.db import models
from patients.models import Patient
from imaging.models import MedicalImage
from accounts.models import User


class ModelVersion(models.Model):
    name = models.CharField(max_length=100)
    version = models.CharField(max_length=20)
    model_path = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} v{self.version}"

    class Meta:
        db_table = 'model_versions'


class Diagnosis(models.Model):
    CONFIDENCE_HIGH = 'high'
    CONFIDENCE_MEDIUM = 'medium'
    CONFIDENCE_LOW = 'low'

    CONFIDENCE_CHOICES = [
        (CONFIDENCE_HIGH, 'High'),
        (CONFIDENCE_MEDIUM, 'Medium'),
        (CONFIDENCE_LOW, 'Low'),
    ]

    SEVERITY_CHOICES = [
        ('normal', 'Normal'),
        ('mild', 'Mild'),
        ('moderate', 'Moderate'),
        ('severe', 'Severe'),
        ('critical', 'Critical'),
        ('unknown', 'Unknown'),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='diagnoses')
    image = models.ForeignKey(MedicalImage, on_delete=models.CASCADE, related_name='diagnoses')
    model_used = models.CharField(max_length=100, default='llava-1.5-7b')
    model_version = models.ForeignKey(ModelVersion, on_delete=models.SET_NULL, null=True, blank=True)

    # AI output
    primary_diagnosis = models.CharField(max_length=255)
    findings = models.TextField()
    confidence = models.CharField(max_length=10, choices=CONFIDENCE_CHOICES, default='low')
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='unknown')
    recommendation = models.TextField(blank=True)
    reasoning = models.TextField(blank=True)
    differential_diagnoses = models.JSONField(default=list)
    raw_output = models.TextField(blank=True)

    # Doctor review
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_diagnoses'
    )
    doctor_notes = models.TextField(blank=True)
    final_diagnosis = models.CharField(max_length=255, blank=True)
    is_ai_accepted = models.BooleanField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient.full_name} — {self.primary_diagnosis} ({self.created_at.date()})"

    class Meta:
        db_table = 'diagnoses'
        ordering = ['-created_at']
        verbose_name_plural = 'Diagnoses'


class RadiologistAnnotation(models.Model):
    diagnosis = models.ForeignKey(Diagnosis, on_delete=models.CASCADE, related_name='annotations')
    radiologist = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    annotation_text = models.TextField()
    agrees_with_ai = models.BooleanField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'radiologist_annotations'
