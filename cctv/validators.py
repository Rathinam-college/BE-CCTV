from rest_framework import serializers
from .models import Camera, NVR, Biometric, NetworkSwitch

DEVICE_IP_SOURCES = (
    ('Camera', Camera, 'name'),
    ('NVR', NVR, 'nvrName'),
    ('Biometric', Biometric, 'name'),
    ('Network Switch', NetworkSwitch, 'name'),
)

DEVICE_TYPE_MODEL_MAP = {
    'camera': Camera,
    'cameras': Camera,
    'cctv': Camera,
    'nvr': NVR,
    'nvrs': NVR,
    'biometric': Biometric,
    'biometrics': Biometric,
    'switch': NetworkSwitch,
    'switches': NetworkSwitch,
    'networkswitch': NetworkSwitch,
    'network_switch': NetworkSwitch,
}


def normalize_ip(value):
    """Trim whitespace around an IP address; return empty string for blank values."""
    if value is None:
        return ''
    return str(value).strip()


def find_duplicate_ip_owner(ip_address, exclude_model=None, exclude_pk=None):
    """
    Search all IP-bearing device tables for another device using the same IP.
    Returns (device_type_label, device_name, pk) or None.
    """
    normalized = normalize_ip(ip_address)
    if not normalized:
        return None

    target_lower = normalized.lower()
    for label, model_cls, name_attr in DEVICE_IP_SOURCES:
        qs = model_cls.objects.filter(ipAddress__icontains=normalized)
        if exclude_model is model_cls and exclude_pk is not None:
            qs = qs.exclude(pk=exclude_pk)
        for obj in qs.only('pk', 'ipAddress', name_attr):
            if normalize_ip(obj.ipAddress).lower() == target_lower:
                device_name = getattr(obj, name_attr, None) or f'{label} #{obj.pk}'
                return (label, device_name, obj.pk)
    return None


def format_duplicate_ip_message(ip_address, owner):
    label, device_name, pk = owner
    return (
        f"Duplicate IP Protocol '{ip_address}' is already assigned to "
        f"{label} '{device_name}' (ID {pk}). Please enter a unique IP address."
    )


def validate_unique_global_ip(ip_address, exclude_model=None, exclude_pk=None, current_ip=None):
    """
    Validate that a non-empty IP address is not used by any other device.
    Allows preserving an existing unchanged legacy duplicate IP during unrelated edits.
    """
    normalized = normalize_ip(ip_address)
    if not normalized:
        return ''

    if exclude_pk is not None and normalize_ip(current_ip).lower() == normalized.lower():
        return normalized

    owner = find_duplicate_ip_owner(normalized, exclude_model=exclude_model, exclude_pk=exclude_pk)
    if owner:
        raise serializers.ValidationError(format_duplicate_ip_message(normalized, owner))

    return normalized


def validate_import_row_ip(ip_val, seen_ips, row_num, model_cls, existing_obj=None):
    """
    Validate IP Protocol uniqueness during Excel/CSV imports against both
    earlier rows in the file and all device tables in the database.
    """
    normalized = normalize_ip(ip_val)
    if not normalized:
        return ''

    key = normalized.lower()
    if key in seen_ips:
        raise ValueError(
            f"Row {row_num}: Duplicate IP Protocol '{normalized}' found in uploaded file "
            f"(already used in row {seen_ips[key]})."
        )

    try:
        validate_unique_global_ip(
            normalized,
            exclude_model=model_cls,
            exclude_pk=getattr(existing_obj, 'pk', None),
            current_ip=getattr(existing_obj, 'ipAddress', None),
        )
    except serializers.ValidationError as exc:
        msg = exc.detail[0] if isinstance(exc.detail, list) else str(exc.detail)
        raise ValueError(f"Row {row_num}: {msg}")

    seen_ips[key] = row_num
    return normalized
