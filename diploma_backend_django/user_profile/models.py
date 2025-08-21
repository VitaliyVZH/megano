from django.db import models
from django.contrib.auth.models import User
from django.conf import settings
import re


def image_upload_path(instance, filename):
    """
    Универсальная функция для генерации путей загрузки изображений.
    Определяет путь в зависимости от типа связанного объекта.
    """
    if hasattr(instance, 'userprofile'):
        # Для изображений пользователя
        clean_name = re.sub(r'[^\w.-]', '_', instance.userprofile.fullName)
        return f'images/users/{clean_name}/{filename}'
    elif hasattr(instance, 'product'):
        # Для изображений товаров
        clean_name = re.sub(r'[^\w.-]', '_', instance.product.name)
        return f'images/products/{clean_name}/{filename}'
    else:
        # Запасной путь для непривязанных изображений
        return f'images/unattached/{filename}'


class UserProfile(models.Model):
    """Модель профайла пользователя."""

    fullName = models.CharField(
        max_length=100,
        null=False,
        blank=False,
        verbose_name='Полное имя',
        help_text='Введите имя'
    )

    email = models.EmailField(
        blank=True,
        null=True,
        unique=True
    )

    phone = models.CharField(
        max_length=20,
        null=False,
        blank=True,
        verbose_name='Телефон',
        help_text='Введите ноьер телефона в формате +9(999)999-99-99'
    )

    avatar = models.OneToOneField(
        'Image',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='profile',
        verbose_name='Аватар'
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='user_profile'
    )

    class Meta:
        db_table = 'user_profile'
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'

    def __str__(self):
        return self.fullName

    def update_avatar(self, avatar_file):
        """Обновляет аватар пользователя с удалением старого."""
        if self.avatar:
            # Удаляем старый аватар
            self.avatar.delete()

        # Создаем новый аватар
        alt = str(avatar_file.name).rsplit('.', 1)[0]
        new_avatar = Image.objects.create(src=avatar_file, alt=alt)
        self.avatar = new_avatar
        self.save()

        return new_avatar


class Image(models.Model):
    """Модель фотографии."""

    src = models.ImageField(
        upload_to=image_upload_path,
        verbose_name='Путь к изображению',
    )
    alt = models.CharField(
        max_length=50,
        default='Описание изображения',
        verbose_name='Описание изображения'
    )

    def __str__(self):
        """Автоматическое определение типа изображения"""
        if hasattr(self, 'userprofile'):
            return f'Аватар пользователя {self.userprofile.fullName}'
        # elif hasattr(self, 'main_product'):
        #     return f'Главное изображение товара {self.main_product.name}'
        # elif self.product:
        #     return f'Доп. изображение товара {self.product.name}'
        return 'Непривязанное изображение'

    def get_absolute_url(self, domain=None):
        """Универсальный метод получения абсолютного URL."""
        if not self.src:
            return None

        if domain:
            return f"{domain}{self.src.url}"
        elif hasattr(settings, 'BASE_URL'):
            return f"{settings.BASE_URL}{self.src.url}"
        else:
            # Возвращаем относительный путь
            return self.src.url

    class Meta:
        db_table = 'image'
        verbose_name = 'Изображение'
        verbose_name_plural = 'Изображения'
