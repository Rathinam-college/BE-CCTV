from rest_framework import serializers

class DateCleanupMixin:
    def to_internal_value(self, data):
        if hasattr(data, 'copy'):
            data = data.copy()
        elif isinstance(data, dict):
            data = dict(data)
            
        for field_name, field in self.fields.items():
            if isinstance(field, (serializers.DateField, serializers.DateTimeField)):
                if field_name in data and data[field_name] in ['', 'null', 'None']:
                    data[field_name] = None
        return super().to_internal_value(data)
from .models import (
    Camera, NVR, Biometric, Barrier, NetworkSwitch, ActivityLog, 
    CameraRemark, NVRRemark, BiometricRemark, SwitchRemark,
    CameraRelocation, NVRRelocation, BiometricRelocation, SwitchRelocation,
    GlobalSiteConfig,
    Rack, RackRemark, RackRelocation, Division, Brand
)
from .validators import normalize_ip, validate_unique_global_ip


class UniqueGlobalIPListSerializer(serializers.ListSerializer):
    def validate(self, attrs):
        seen = {}
        for idx, item in enumerate(attrs, start=1):
            ip = normalize_ip(item.get('ipAddress'))
            if not ip:
                continue
            key = ip.lower()
            if key in seen:
                raise serializers.ValidationError({
                    'ipAddress': (
                        f"Duplicate IP Protocol '{ip}' repeated in batch "
                        f"(items {seen[key]} and {idx}). Please enter unique IP addresses."
                    )
                })
            seen[key] = idx
        return super().validate(attrs)


class UniqueGlobalIPMixin:
    def validate_ipAddress(self, value):
        return validate_unique_global_ip(
            value,
            exclude_model=self.Meta.model,
            exclude_pk=getattr(self.instance, 'pk', None),
            current_ip=getattr(self.instance, 'ipAddress', None),
        )

class CameraRelocationSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = CameraRelocation
        fields = ['id', 'old_location', 'new_location', 'old_ip', 'new_ip', 'remark', 'userName', 'createdAt']

class CameraRemarkSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    camera_name = serializers.CharField(source='camera.name', read_only=True)
    camera_ip = serializers.CharField(source='camera.ipAddress', read_only=True)
    camera_division = serializers.CharField(source='camera.divisionName', read_only=True)
    camera_location = serializers.CharField(source='camera.siteName', read_only=True)
    class Meta:
        model = CameraRemark
        fields = ['id', 'camera', 'camera_name', 'camera_ip', 'camera_division', 'camera_location', 'remark', 'device_status', 'date', 'time', 'userName', 'createdAt']

class CameraSerializer(DateCleanupMixin, UniqueGlobalIPMixin, serializers.ModelSerializer):
    _id = serializers.IntegerField(source='id', read_only=True)
    message_history = CameraRemarkSerializer(many=True, read_only=True)
    relocations = CameraRelocationSerializer(many=True, read_only=True)
    class Meta:
        model = Camera
        fields = '__all__'
        list_serializer_class = UniqueGlobalIPListSerializer

class NVRRelocationSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = NVRRelocation
        fields = ['id', 'old_location', 'new_location', 'old_ip', 'new_ip', 'remark', 'userName', 'createdAt']

class NVRRemarkSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    nvr_name = serializers.CharField(source='nvr.nvrName', read_only=True)
    nvr_serial = serializers.CharField(source='nvr.serialNumber', read_only=True)
    nvr_ip = serializers.CharField(source='nvr.ipAddress', read_only=True)
    nvr_division = serializers.CharField(source='nvr.divisionName', read_only=True)
    nvr_block = serializers.CharField(source='nvr.block', read_only=True)
    nvr_floor = serializers.CharField(source='nvr.floor', read_only=True)
    nvr_room = serializers.CharField(source='nvr.room', read_only=True)
    class Meta:
        model = NVRRemark
        fields = ['id', 'nvr', 'nvr_name', 'nvr_serial', 'nvr_ip', 'nvr_division', 'nvr_block', 'nvr_floor', 'nvr_room', 'remark', 'device_status', 'date', 'time', 'userName', 'createdAt']

class NVRSerializer(DateCleanupMixin, UniqueGlobalIPMixin, serializers.ModelSerializer):
    _id = serializers.IntegerField(source='id', read_only=True)
    message_history = NVRRemarkSerializer(many=True, read_only=True)
    relocations = NVRRelocationSerializer(many=True, read_only=True)
    class Meta:
        model = NVR
        fields = '__all__'
        list_serializer_class = UniqueGlobalIPListSerializer

class BiometricRelocationSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = BiometricRelocation
        fields = ['id', 'old_location', 'new_location', 'old_ip', 'new_ip', 'remark', 'userName', 'createdAt']

class BiometricRemarkSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = BiometricRemark
        fields = ['id', 'remark', 'device_status', 'date', 'time', 'userName', 'createdAt']

class BiometricSerializer(DateCleanupMixin, UniqueGlobalIPMixin, serializers.ModelSerializer):
    _id = serializers.IntegerField(source='id', read_only=True)
    message_history = BiometricRemarkSerializer(many=True, read_only=True)
    relocations = BiometricRelocationSerializer(many=True, read_only=True)
    class Meta:
        model = Biometric
        fields = '__all__'
        list_serializer_class = UniqueGlobalIPListSerializer

class BarrierSerializer(serializers.ModelSerializer):
    _id = serializers.IntegerField(source='id', read_only=True)
    class Meta:
        model = Barrier
        fields = '__all__'

class SwitchRelocationSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = SwitchRelocation
        fields = ['id', 'old_location', 'new_location', 'old_ip', 'new_ip', 'remark', 'userName', 'createdAt']

class SwitchRemarkSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = SwitchRemark
        fields = ['id', 'remark', 'device_status', 'date', 'time', 'userName', 'createdAt']

class NetworkSwitchSerializer(DateCleanupMixin, UniqueGlobalIPMixin, serializers.ModelSerializer):
    _id = serializers.IntegerField(source='id', read_only=True)
    message_history = SwitchRemarkSerializer(many=True, read_only=True)
    relocations = SwitchRelocationSerializer(many=True, read_only=True)
    class Meta:
        model = NetworkSwitch
        fields = '__all__'
        list_serializer_class = UniqueGlobalIPListSerializer

class RackRelocationSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = RackRelocation
        fields = ['id', 'old_location', 'new_location', 'remark', 'userName', 'createdAt']

class RackRemarkSerializer(serializers.ModelSerializer):
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = RackRemark
        fields = ['id', 'remark', 'device_status', 'date', 'time', 'userName', 'createdAt']

class RackSerializer(DateCleanupMixin, serializers.ModelSerializer):
    _id = serializers.IntegerField(source='id', read_only=True)
    message_history = RackRemarkSerializer(many=True, read_only=True)
    relocations = RackRelocationSerializer(many=True, read_only=True)
    class Meta:
        model = Rack
        fields = '__all__'

class ActivityLogSerializer(serializers.ModelSerializer):
    userEmail = serializers.EmailField(source='user.email', read_only=True)
    userName = serializers.CharField(source='user.name', read_only=True)
    class Meta:
        model = ActivityLog
        fields = '__all__'

class GlobalSiteConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = GlobalSiteConfig
        fields = '__all__'

    def to_representation(self, instance):
        from users.serializers import UserSerializer
        response = super().to_representation(instance)
        if instance.assignedTo:
            response['assignedTo'] = UserSerializer(instance.assignedTo).data
        return response


class DivisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Division
        fields = '__all__'

class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = '__all__'
