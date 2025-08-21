from django.urls import path, include

from .views import SignUpAPIView, SignOutAPIView, SignInAPIView, ProfileAvatarAPIView, ProfileAPIView, \
    UserPasswordUpdateAPIView

app_name = 'user_profile'

urlpatterns = [
    path('sign-up', SignUpAPIView.as_view(), name='sign_up'),
    path('sign-in', SignInAPIView.as_view(), name='sign_in'),
    path('sign-out', SignOutAPIView.as_view(), name='sign_out'),
    path('profile', ProfileAPIView.as_view(), name='profile'),
    path('profile/avatar', ProfileAvatarAPIView.as_view(), name='profile_avatar'),
    path('profile/password', UserPasswordUpdateAPIView.as_view(), name='user_paasword_update')
]
