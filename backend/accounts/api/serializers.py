from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class SetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(max_length=128, trim_whitespace=False)
    current_password = serializers.CharField(
        max_length=128, trim_whitespace=False, required=False, allow_blank=True
    )


class ForgotPasswordSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)


class ResetPasswordSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    code = serializers.CharField(max_length=6)
    new_password = serializers.CharField(max_length=128, trim_whitespace=False)
