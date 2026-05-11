from rest_framework import serializers
from .models import Diagnosis


class DiagnosisSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    modality = serializers.CharField(source='image.get_modality_display', read_only=True)
    image_url = serializers.SerializerMethodField()

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image.image_file and request:
            return request.build_absolute_uri(obj.image.image_file.url)
        return None

    class Meta:
        model = Diagnosis
        fields = [
            'id', 'patient_name', 'modality', 'image_url',
            'primary_diagnosis', 'findings', 'confidence', 'severity',
            'recommendation', 'reasoning', 'differential_diagnoses',
            'model_used', 'is_ai_accepted', 'final_diagnosis',
            'doctor_notes', 'created_at',
        ]
