from django.urls import path
from . import views

urlpatterns = [
    path('alerts/', views.AlertListCreateView.as_view()),
    path('cameras/', views.CameraListCreateView.as_view()),
    path('cameras/<int:pk>/', views.CameraDetailView.as_view()),
    path('feed/<int:camera_id>/', views.video_feed),
]