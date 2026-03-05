from django.apps import AppConfig
import threading
import os


class DetectionConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'detection'

    def ready(self):
        # Prevent double execution (important for Django runserver)
        if os.environ.get('RUN_MAIN') != 'true':
            return

        from .models import Camera
        from .detection_manager import start_camera_thread

        cameras = Camera.objects.all()

        if cameras.exists():
            print(f"[INFO] Starting detection threads for {cameras.count()} cameras...")
            for camera in cameras:
                start_camera_thread(camera)
        else:
            print("[WARNING] No camera found. Detection not started.")