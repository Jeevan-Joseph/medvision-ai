from django.contrib import admin
from .models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'age', 'gender', 'blood_group', 'phone', 'created_at']
    list_filter = ['gender', 'blood_group']
    search_fields = ['first_name', 'last_name', 'phone', 'email']
    readonly_fields = ['patient_id', 'created_at', 'updated_at']
