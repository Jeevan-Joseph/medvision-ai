from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import Diagnosis
from .serializers import DiagnosisSerializer
from imaging.models import MedicalImage
import logging
from .views import sanitize_result

logger = logging.getLogger(__name__)


class DiagnosisListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        diagnoses = Diagnosis.objects.select_related('patient', 'image').all()[:50]
        serializer = DiagnosisSerializer(diagnoses, many=True)
        return Response(serializer.data)


class DiagnosisAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        diagnosis = get_object_or_404(Diagnosis, pk=pk)
        serializer = DiagnosisSerializer(diagnosis)
        return Response(serializer.data)


class RunDiagnosisAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, image_pk):
        image = get_object_or_404(MedicalImage, pk=image_pk)
        image.status = MedicalImage.STATUS_PROCESSING
        image.save()

        try:
            from .llm_engine import get_engine
            engine = get_engine()
            result = engine.analyze(
                image_path=image.image_file.path,
                modality=image.modality
            )

            if result.get('error'):
                raise RuntimeError(result.get('raw_output') or 'AI analysis failed')

            result = sanitize_result(result)
            diagnosis = Diagnosis.objects.create(
                patient=image.patient,
                image=image,
                model_used=result.get('model', 'llava-1.5-7b'),
                primary_diagnosis=result.get('primary_diagnosis', ''),
                findings=result.get('findings', ''),
                confidence=result.get('confidence', 'low'),
                severity=result.get('severity', 'unknown'),
                recommendation=result.get('recommendation', ''),
                reasoning=result.get('reasoning', ''),
                differential_diagnoses=result.get('differential_diagnoses', []),
                raw_output=result.get('raw_output', ''),
            )

            image.status = MedicalImage.STATUS_DONE
            image.save()

            return Response({
                'diagnosis_id': diagnosis.pk,
                'result': DiagnosisSerializer(diagnosis).data
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f"API diagnosis error: {e}")
            image.status = MedicalImage.STATUS_FAILED
            image.save()
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
