from rest_framework import serializers


class LoginInput(serializers.Serializer[object]):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=4096, trim_whitespace=False, write_only=True)


class SessionUser(serializers.Serializer[object]):
    id = serializers.UUIDField()
    username = serializers.CharField()
    is_platform_admin = serializers.BooleanField()


class CSRFToken(serializers.Serializer[object]):
    csrf_token = serializers.CharField()
