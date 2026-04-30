from django.urls import path

from .views import ProfileView, AvatarUploadView

urlpatterns = [
    path("me/", ProfileView.as_view(), name="profile"),
    path("me/avatar/", AvatarUploadView.as_view(), name="avatar-upload"),
]
