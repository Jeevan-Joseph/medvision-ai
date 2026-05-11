from django.urls import path
from .api_views import DiagnosisAPIView, RunDiagnosisAPIView, DiagnosisListAPIView

urlpatterns = [
    path('diagnoses/', DiagnosisListAPIView.as_view(), name='api_diagnosis_list'),
    path('diagnoses/<int:pk>/', DiagnosisAPIView.as_view(), name='api_diagnosis_detail'),
    path('diagnoses/run/<int:image_pk>/', RunDiagnosisAPIView.as_view(), name='api_run_diagnosis'),
]
