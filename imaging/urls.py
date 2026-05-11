from django.urls import path
from . import views

urlpatterns = [
    path('', views.image_list, name='image_list'),
    path('upload/<int:patient_pk>/', views.upload_image, name='upload_image'),
    path('<int:pk>/', views.image_detail, name='image_detail'),
]
