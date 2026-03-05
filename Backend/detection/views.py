import time
import cv2
import numpy as np
import os

from rest_framework import generics, permissions
from django.http import JsonResponse, StreamingHttpResponse, HttpResponseServerError
from django.contrib.auth.models import User
from django.conf import settings

from .models import Alert, Camera
from .serializers import AlertSerializer, CameraSerializer

import torch
import torchvision.transforms as transforms
import torchvision.models as models
import torch.nn as nn

from ultralytics import YOLO
from PIL import Image


# ==============================
# ALERT COOLDOWN (10 seconds)
# ==============================

last_alert_time = {}


# ==============================
# LOAD AI MODELS
# ==============================

YOLO_MODEL_PATH = "yolo/best.pt"
CLASSIFIER_MODEL_PATH = "classifier/best_classifier.pth"

print("Loading YOLO model...")
yolo_model = YOLO(YOLO_MODEL_PATH)

print("Loading classifier model...")

classifier = models.efficientnet_b0(weights=None)
classifier.classifier[1] = nn.Linear(classifier.classifier[1].in_features, 3)

classifier.load_state_dict(torch.load(CLASSIFIER_MODEL_PATH, map_location="cpu"))
classifier.eval()

print("Models loaded successfully.")


# ==============================
# IMAGE TRANSFORM
# ==============================

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor()
])


labels = ["background", "gun", "knife"]


# ======================================
# ALERT API
# ======================================

class AlertListCreateView(generics.ListCreateAPIView):

    serializer_class = AlertSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Alert.objects.filter(user=self.request.user)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context.update({"request": self.request})
        return context


# ======================================
# CAMERA API
# ======================================

class CameraListCreateView(generics.ListCreateAPIView):

    serializer_class = CameraSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Camera.objects.filter(user=self.request.user)

    def perform_create(self, serializer):

        username = self.request.data.get("username")
        camera = None

        if username:
            try:
                user = User.objects.get(username=username)
                camera = serializer.save(user=user)
            except User.DoesNotExist:
                pass

        if not camera:
            camera = serializer.save(user=self.request.user)

        from .detection_manager import start_camera_thread
        start_camera_thread(camera)


class CameraDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = CameraSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Camera.objects.filter(user=self.request.user)

    def perform_update(self, serializer):
        camera = serializer.save()
        from .detection_manager import restart_camera_thread
        restart_camera_thread(camera)

    def perform_destroy(self, instance):
        from .detection_manager import stop_camera_thread
        stop_camera_thread(instance.id)
        instance.delete()


# ======================================
# PLACEHOLDER FRAME
# ======================================

def get_placeholder_frame():

    img = np.zeros((360, 640, 3), dtype=np.uint8)

    cv2.putText(img, "NO SIGNAL", (200, 180),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

    _, buffer = cv2.imencode(".jpg", img)
    return buffer.tobytes()


# ======================================
# FRAME GENERATOR WITH ALERTS
# ======================================

def gen_frames(camera):

    print(f"Connecting to camera: {camera.source_url}")

    cap = cv2.VideoCapture(camera.source_url, cv2.CAP_FFMPEG)

    if not cap.isOpened():

        frame = get_placeholder_frame()

        while True:

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
            )

            time.sleep(1)

    frame_count = 0

    while True:

        success, frame = cap.read()
        frame_count += 1

        if not success:

            frame = get_placeholder_frame()

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
            )

            continue


        # ==============================
        # FRAME SKIPPING
        # ==============================

        if frame_count % 5 != 0:

            _, buffer = cv2.imencode(".jpg", frame)

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + buffer.tobytes() + b"\r\n"
            )

            continue


        # ==============================
        # YOLO DETECTION
        # ==============================

        results = yolo_model(frame)

        for r in results:

            if r.boxes is None:
                continue

            for box in r.boxes:

                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])

                crop = frame[y1:y2, x1:x2]

                if crop.size == 0:
                    continue

                image = Image.fromarray(crop)

                input_tensor = transform(image).unsqueeze(0)

                with torch.no_grad():

                    output = classifier(input_tensor)

                    pred = torch.argmax(output, dim=1).item()

                predicted_label = labels[pred]

                if predicted_label != "background":

                    cv2.rectangle(frame, (x1, y1), (x2, y2),
                                  (0, 0, 255), 2)

                    cv2.putText(frame,
                                f"{predicted_label} {conf:.2f}",
                                (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.8,
                                (0, 0, 255),
                                2)

                    # ==============================
                    # COOLDOWN CHECK
                    # ==============================

                    now = time.time()

                    last_time = last_alert_time.get(camera.id, 0)

                    if now - last_time < 10:
                        continue

                    last_alert_time[camera.id] = now

                    print("Weapon detected:", predicted_label)

                    # ==============================
                    # SAVE SNAPSHOT
                    # ==============================

                    timestamp = int(time.time())

                    filename = f"weapon_{timestamp}.jpg"

                    filepath = os.path.join(settings.MEDIA_ROOT,
                                            "alerts",
                                            filename)

                    cv2.imwrite(filepath, frame)

                    # ==============================
                    # SAVE ALERT
                    # ==============================

                    try:

                        Alert.objects.create(
                            user=camera.user,
                            camera_name=camera.name,
                            weapon_type=predicted_label,
                            confidence=conf,
                            snapshot=f"alerts/{filename}"
                        )

                        print("Alert saved")

                    except Exception as e:

                        print("Alert save error:", e)


        _, buffer = cv2.imencode(".jpg", frame)

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buffer.tobytes() + b"\r\n"
        )


# ======================================
# VIDEO FEED API
# ======================================

def video_feed(request, camera_id):

    try:

        user = request.user

        if not user.is_authenticated:
            token_key = request.GET.get("token")

            if token_key:
                from rest_framework.authtoken.models import Token

                try:
                    token = Token.objects.get(key=token_key)
                    user = token.user
                except Token.DoesNotExist:
                    return JsonResponse({"error": "Invalid token"}, status=403)

        if not user.is_authenticated:
            return JsonResponse({"error": "Unauthorized"}, status=403)

        camera = Camera.objects.get(id=camera_id)

        if camera.user != user:
            return JsonResponse({"error": "Unauthorized"}, status=403)

        return StreamingHttpResponse(
            gen_frames(camera),
            content_type="multipart/x-mixed-replace; boundary=frame"
        )

    except Camera.DoesNotExist:

        return JsonResponse({"error": "Camera not found"}, status=404)

    except Exception as e:

        print("Video feed error:", e)

        return HttpResponseServerError("Stream error")