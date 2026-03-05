from rest_framework import serializers
from .models import Alert, Camera


# ==============================
# ALERT SERIALIZER
# ==============================

class AlertSerializer(serializers.ModelSerializer):
    formatted_message = serializers.SerializerMethodField()
    snapshot_url = serializers.SerializerMethodField()

    class Meta:
        model = Alert
        fields = [
            'id',
            'camera_name',
            'weapon_type',
            'confidence',
            'snapshot_url',
            'timestamp',
            'formatted_message'
        ]

    def get_formatted_message(self, obj):
        return f"{obj.weapon_type} detected in {obj.camera_name}"

    def get_snapshot_url(self, obj):
        request = self.context.get('request')
        if obj.snapshot and request:
            return request.build_absolute_uri(obj.snapshot.url)
        return None


# ==============================
# CAMERA SERIALIZER
# ==============================

class CameraSerializer(serializers.ModelSerializer):
    class Meta:
        model = Camera
        fields = [
            'id',
            'name',
            'source_url',
            'camera_type',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']