from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup),
    path('verify-otp/', views.verify_otp),
    path('login/', views.login),
    path('profile/', views.profile),
    path('profile/update/', views.update_profile),
    path('profile/password/', views.change_password),
]
