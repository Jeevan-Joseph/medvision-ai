from django.urls import path
from . import views

urlpatterns = [
    path('heatmap/<int:diagnosis_pk>/', views.generate_heatmap_view, name='generate_heatmap'),
]
