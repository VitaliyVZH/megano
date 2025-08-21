import json
from rest_framework import serializers
from django.http import QueryDict
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password

from .models import Image, UserProfile


class SingUpSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=True)
    username = serializers.CharField(max_length=100, required=True)
    password = serializers.CharField(max_length=128, required=True)

    def to_internal_value(self, data):
        """Конвертация данных из json в dict."""
        if type(data) is not QueryDict:
            cleaned_data = data.copy()
        else:
            cleaned_data = json.loads(list(data)[0])
        return cleaned_data


class SignInSerializer(serializers.ModelSerializer):
    """Сериализатор для аутентификации пользователя."""

    class Meta:
        model = User
        fields = 'username', 'password'

    def to_internal_value(self, data):
        try:
            if data:
                key = next(iter(data))
                return json.loads(key)
            return {}
        except (json.JSONDecodeError, TypeError):
            raise serializers.ValidationError('Невалидные данные')


class UserAvatarSerializer(serializers.ModelSerializer):
    """Сериализатор обрабатывает данные модели UserAvatar (аватарки пользователя)."""

    src = serializers.CharField(source='get_absolute_url')

    class Meta:
        model = Image
        fields = "src", "alt"


class ProfileUserSerializer(serializers.ModelSerializer):
    """Сериализатор данных профиля пользователя."""

    avatar = UserAvatarSerializer(required=False, allow_null=True)

    class Meta:
        model = UserProfile
        fields = 'fullName', 'email', 'phone', 'avatar'

    def update(self, instance, validated_data):
        """Обновление профиля пользователя с вложенным аватаром."""
        # Извлекаем данные аватара если они есть
        avatar_data = validated_data.pop('avatar', None)

        # Обновляем основные поля
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        # Обрабатываем аватар
        if avatar_data is not None:
            if instance.avatar:
                # Обновляем существующий аватар
                avatar_serializer = UserAvatarSerializer(
                    instance.avatar,
                    data=avatar_data,
                    partial=True
                )
                if avatar_serializer.is_valid():
                    avatar_serializer.save()
                else:
                    # Пробрасываем ошибки валидации аватара
                    raise serializers.ValidationError({
                        'avatar': avatar_serializer.errors
                    })
            else:
                # Создаем новый аватар
                avatar = Image.objects.create(**avatar_data)
                instance.avatar = avatar

        instance.save()
        return instance


class UserPasswordUpdateSerializer(serializers.ModelSerializer):
    newPassword = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('newPassword',)

    def update(self, instance, validated_data):
        """Хеширует и сохраняет новый пароль."""
        new_password = validated_data.get('newPassword')
        if new_password:
            instance.password = make_password(new_password)
            instance.save()
        return instance

    def create(self, validated_data):
        # Этот метод не используется для обновления, но должен быть реализован
        pass
