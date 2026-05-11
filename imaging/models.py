from django.db import models
from patients.models import Patient
from accounts.models import User


class MedicalImage(models.Model):
    MODALITY_XRAY = 'chest_xray'
    MODALITY_MRI = 'brain_mri'
    MODALITY_SKIN = 'skin_lesion'
    MODALITY_CT = 'ct_scan'
    MODALITY_HISTO = 'histopathology'

    MODALITY_CHOICES = [
        (MODALITY_XRAY, 'X-Ray (Any Body Part)'),
        (MODALITY_MRI, 'MRI (Any Body Part)'),
        (MODALITY_SKIN, 'Skin Lesion / Dermatology'),
        (MODALITY_CT, 'CT Scan / PET-CT (Any Body Part)'),
        (MODALITY_HISTO, 'Histopathology / Biopsy Slide'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_DONE = 'done'
    STATUS_FAILED = 'failed'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_DONE, 'Done'),
        (STATUS_FAILED, 'Failed'),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='images')
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='uploaded_images')
    image_file = models.ImageField(upload_to='uploads/%Y/%m/%d/')
    modality = models.CharField(max_length=20, choices=MODALITY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    notes = models.TextField(blank=True, help_text="Clinical notes at upload time")
    file_size = models.PositiveIntegerField(default=0, help_text="File size in bytes")
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.image_file and not self.pk:
            try:
                from PIL import Image as PILImage
                img = PILImage.open(self.image_file)
                self.width, self.height = img.size
                self.file_size = self.image_file.size
            except Exception:
                pass
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patient.full_name} - {self.get_modality_display()} ({self.created_at.date()})"

    class Meta:
        db_table = 'medical_images'
        ordering = ['-created_at']