import random
from datetime import timedelta
from django.utils import timezone
from django.core.mail import send_mail
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .serializers import RegisterSerializer, ProfileSerializer
from .models import OTPProfile


@api_view(['POST'])
def signup(request):
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()

        # Generate OTP
        otp_code = str(random.randint(100000, 999999))
        otp_expiry = timezone.now() + timedelta(minutes=10)

        OTPProfile.objects.create(
            user=user,
            otp_code=otp_code,
            otp_expiry=otp_expiry
        )

        send_mail(
            'Verify your Astral Eye Account',
            f'Your OTP is {otp_code}. It is valid for 10 minutes.',
            'noreply@astraleye.com',
            [user.email],
            fail_silently=False,
        )

        return Response({
            'message': 'Signup successful. Please check your email for the OTP.'
        }, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def verify_otp(request):
    email = request.data.get('email')
    otp_code = request.data.get('otp')

    try:
        user = User.objects.get(email=email)
        otp_profile = user.otp_profile

        if otp_profile.otp_code == str(otp_code) and timezone.now() <= otp_profile.otp_expiry:
            user.is_active = True
            user.save()
            
            # OTP is valid, activate account and grant token
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                'message': 'Account verified successfully!',
                'token': token.key
            }, status=status.HTTP_200_OK)
        else:
            return Response({'error': 'Invalid or expired OTP'}, status=status.HTTP_400_BAD_REQUEST)

    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    except OTPProfile.DoesNotExist:
        return Response({'error': 'OTP not found for this user'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
def login(request):
    # Log in with email, not username
    email = request.data.get('email')
    password = request.data.get('password')

    try:
        user_obj = User.objects.get(email=email)
        username = user_obj.username
    except User.DoesNotExist:
        return Response({'error': 'Invalid credentials'}, status=401)

    user = authenticate(username=username, password=password)
    
    if not user:
        return Response({'error': 'Invalid credentials'}, status=401)
        
    if not user.is_active:
        return Response({'error': 'Account not verified. Please verify your email.'}, status=401)

    token, _ = Token.objects.get_or_create(user=user)
    return Response({
        'message': 'Login successful',
        'token': token.key
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile(request):
    serializer = ProfileSerializer(request.user)
    return Response(serializer.data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    user = request.user
    new_username = request.data.get('username')
    
    if new_username:
        if User.objects.filter(username=new_username).exclude(id=user.id).exists():
            return Response({'error': 'Username already taken'}, status=status.HTTP_400_BAD_REQUEST)
        user.username = new_username
        user.save()
        return Response({'message': 'Profile updated successfully', 'username': user.username})
    return Response({'error': 'No updates provided'}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def change_password(request):
    user = request.user
    old_password = request.data.get('old_password')
    new_password = request.data.get('new_password')

    if not user.check_password(old_password):
        return Response({'error': 'Incorrect current password'}, status=status.HTTP_400_BAD_REQUEST)
        
    if len(new_password) < 8:
        return Response({'error': 'New password must be at least 8 characters long.'}, status=status.HTTP_400_BAD_REQUEST)

    user.set_password(new_password)
    user.save()
    
    # Optional: revoke old tokens to require re-login, or simply issue a new token
    return Response({'message': 'Password changed successfully. Please log in again if required.'})
