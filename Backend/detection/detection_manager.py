import threading

active_threads = {}

def start_camera_thread(camera):
    """Start a detection thread for a given camera."""
    if camera.id in active_threads:
        print(f"[INFO] Thread for camera {camera.id} is already running.")
        return

    from .detection_engine import start_detection

    stop_event = threading.Event()
    thread = threading.Thread(
        target=start_detection,
        args=(camera, stop_event),
        daemon=True
    )
    thread.start()

    active_threads[camera.id] = {
        'thread': thread,
        'stop_event': stop_event
    }
    print(f"[INFO] Started detection thread for camera {camera.id}: {camera.name}")


def stop_camera_thread(camera_id):
    """Stop the detection thread for a given camera."""
    if camera_id in active_threads:
        active_threads[camera_id]['stop_event'].set()
        del active_threads[camera_id]
        print(f"[INFO] Stopped detection thread for camera {camera_id}")


def restart_camera_thread(camera):
    """Restart the detection thread for a given camera."""
    stop_camera_thread(camera.id)
    start_camera_thread(camera)
