from django.contrib import admin
from .models import Diagnosis, RadiologistAnnotation, ModelVersion


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ['name', 'version', 'is_active', 'created_at']


@admin.register(Diagnosis)
class DiagnosisAdmin(admin.ModelAdmin):
    list_display = ['patient', 'primary_diagnosis', 'confidence', 'severity', 'model_used', 'reviewed_by', 'created_at']
    list_filter = ['confidence', 'severity', 'model_used']
    search_fields = ['patient__first_name', 'patient__last_name', 'primary_diagnosis']
    readonly_fields = ['created_at', 'raw_output']


@admin.register(RadiologistAnnotation)
class AnnotationAdmin(admin.ModelAdmin):
    list_display = ['diagnosis', 'radiologist', 'agrees_with_ai', 'created_at']
