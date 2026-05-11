from django.contrib import admin
from .models import MedicalImage


@admin.register(MedicalImage)
class MedicalImageAdmin(admin.ModelAdmin):
    list_display = ['patient', 'modality', 'status', 'uploaded_by', 'created_at']
    list_filter = ['modality', 'status']
    search_fields = ['patient__first_name', 'patient__last_name']
    readonly_fields = ['created_at', 'file_size', 'width', 'height']
