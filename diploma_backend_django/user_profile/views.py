from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework import status
from django.db import IntegrityError, transaction
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import Group, User
from django.contrib.auth import update_session_auth_hash

from .models import UserProfile, Image
from .serializers import SingUpSerializer, SignInSerializer, ProfileUserSerializer, UserPasswordUpdateSerializer


class SignUpAPIView(APIView):
    """Регистрация пользователя."""

    def post(self, request: Request) -> Response:
        serializer = SingUpSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            name = serializer.validated_data['name']
            username = serializer.validated_data['username']
            raw_password = serializer.validated_data['password']

            # Проверяем существование пользователя
            if User.objects.filter(username=username).exists():
                return Response(
                    {"error": "Пользователь с таким логином уже существует"},
                    status=status.HTTP_409_CONFLICT
                )

            # Проверяем существование группы
            try:
                group = Group.objects.get(name='user')
            except ObjectDoesNotExist:
                return Response(
                    {"error": "Группа пользователей не настроена в системе"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            with transaction.atomic():
                # Создаем основного пользователя (передаем исходный пароль)
                user = User.objects.create_user(
                    username=username,
                    password=raw_password  # create_user сам хеширует пароль
                )

                # Добавляем пользователя в группу
                user.groups.add(group)

                # Создаем профиль пользователя
                user_profile = UserProfile.objects.create(
                    fullName=name,
                    user=user
                )

                # Аутентифицируем пользователя с исходным паролем
                user = authenticate(
                    request,
                    username=username,
                    password=raw_password  # Исходный пароль, а не хеш
                )

                if user is not None:
                    login(request, user)
                    return Response(
                        {
                            "message": "Пользователь успешно зарегистрирован",
                            "user_id": user.id,
                            "profile_id": user_profile.id
                        },
                        status=status.HTTP_201_CREATED
                    )
                else:
                    return Response(
                        {"error": "Ошибка аутентификации после регистрации"},
                        status=status.HTTP_401_UNAUTHORIZED
                    )

        except IntegrityError as e:
            return Response(
                {"error": f"Ошибка базы данных: {str(e)}"},
                status=status.HTTP_409_CONFLICT
            )
        except Exception as e:
            return Response(
                {"error": f"Внутренняя ошибка сервера: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SignInAPIView(APIView):
    """Аутентификация пользователя."""

    def post(self, request: Request) -> Response:
        serializer = SignInSerializer(data=request.data)
        if serializer.is_valid():
            try:
                username = serializer.data['username']
                password = serializer.data['password']

                user = authenticate(request, username=username, password=password)
                if user:
                    login(request, user)
                else:
                    return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            except KeyError:
                return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response(status=status.HTTP_200_OK)


class SignOutAPIView(APIView):
    """Разлогинивание."""

    def post(self, request):
        logout(request)
        return Response(status.HTTP_200_OK)


def get_profile_user(user_object: User) -> UserProfile | Response:
    """Получение профиля пользователя."""
    try:
        user_profile = UserProfile.objects.get(user=user_object)
        return user_profile
    except UserProfile.DoesNotExist:
        return Response(
            {"error": "Профиль не найден"},
            status=status.HTTP_404_NOT_FOUND
        )


class ProfileAPIView(APIView):
    """Профайл Пользователя."""

    def get(self, request: Request) -> Response:
        """Получение профиля пользователя."""

        user_profile = get_profile_user(user_object=request.user)
        if user_profile:

            serializer = ProfileUserSerializer(user_profile)
            return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request: Request) -> Response:
        """Обновление профиля пользователя."""
        try:
            user_profile = UserProfile.objects.get(user=request.user)
            serializer = ProfileUserSerializer(
                user_profile,
                data=request.data,
                partial=True  # Разрешаем частичное обновление
            )

            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except UserProfile.DoesNotExist:
            return Response(
                {"error": "Профиль не найден"},
                status=status.HTTP_404_NOT_FOUND
            )


class ProfileAvatarAPIView(APIView):
    """Обновление аватара пользователя."""

    def post(self, request: Request) -> Response:
        try:
            profile_user = UserProfile.objects.get(user=request.user)

            if 'avatar' not in request.FILES:
                return Response(
                    {"error": "Файл аватара не предоставлен"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user_avatar = request.FILES['avatar']
            alt = str(user_avatar.name).rsplit('.', 1)[0]

            # Удаляем старый аватар (django-cleanup удалит файл автоматически)
            if profile_user.avatar:
                profile_user.avatar.delete()

            # Создаем новый аватар
            new_avatar = Image.objects.create(src=user_avatar, alt=alt)
            profile_user.avatar = new_avatar
            profile_user.save()

            return Response(
                {"message": "Аватар успешно обновлен"},
                status=status.HTTP_200_OK
            )

        except UserProfile.DoesNotExist:
            return Response(
                {"error": "Профиль пользователя не найден"},
                status=status.HTTP_404_NOT_FOUND
            )


def verify_user_password(user, password):
    """
    Проверяет, является ли пароль правильным для пользователя.
    Возвращает True если пароль верный, False если нет.
    """
    # Способ 1: через authenticate (предпочтительный)
    authenticated_user = authenticate(username=user.username, password=password)
    if authenticated_user is not None:
        return True


class UserPasswordUpdateAPIView(APIView):
    """Изменение пароля пользователя."""
    def post(self, request: Request) -> Response:
        # Проверяем текущий пароль
        current_password = request.data.get('currentPassword')
        new_password = request.data.get('newPassword')

        if not current_password or not new_password:
            return Response(
                {"error": "Требуется текущий и новый пароль"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Проверяем текущий пароль
        if not verify_user_password(request.user, current_password):
            return Response(
                {"error": "Неверный текущий пароль"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Обновляем пароль
        serializer = UserPasswordUpdateSerializer(
            request.user,
            data={'newPassword': new_password},
            partial=True
        )

        if serializer.is_valid():
            serializer.save()

            # Обновляем сессию, чтобы пользователь не разлогинился
            update_session_auth_hash(request, request.user)

            return Response(
                {"message": "Пароль успешно обновлен"},
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )
