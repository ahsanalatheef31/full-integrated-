from django.db import models
from django.contrib.auth.models import User

class OTPProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='otp_profile')
    otp_code = models.CharField(max_length=6)
    otp_expiry = models.DateTimeField()

    def __str__(self):
        return f"OTP for {self.user.username}"
