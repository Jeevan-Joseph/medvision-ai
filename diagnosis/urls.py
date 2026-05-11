from django.urls import path
from . import views

urlpatterns = [
    path('', views.diagnosis_list, name='diagnosis_list'),
    path('run/<int:image_pk>/', views.run_diagnosis, name='run_diagnosis'),
    path('<int:pk>/', views.diagnosis_detail, name='diagnosis_detail'),
    path('<int:pk>/review/', views.doctor_review, name='doctor_review'),
    path('<int:pk>/annotate/', views.add_annotation, name='add_annotation'),
]
