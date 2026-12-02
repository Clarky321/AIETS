from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from apps.audit.models import Action
from apps.audit.services import record
from config.api import PrivateAPIView, actor

from .models import User
from .serializers import CSRFToken, LoginInput, SessionUser


class CSRFView(PrivateAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses=CSRFToken)
    def get(self, request: Request) -> Response:
        return Response({"csrf_token": get_token(request._request)})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(PrivateAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=LoginInput, responses={200: SessionUser})
    def post(self, request: Request) -> Response:
        data = LoginInput(data=request.data)
        data.is_valid(raise_exception=True)
        user = authenticate(request._request, **data.validated_data)
        if not isinstance(user, User) or not user.is_active:
            record(Action.LOGIN_FAILED, actor=None)
            return Response(
                {"detail": "Invalid username or password."}, status=status.HTTP_400_BAD_REQUEST
            )
        login(request._request, user)
        record(Action.LOGIN, actor=user, target_id=user.id)
        return Response(SessionUser(user).data)


class CurrentUserView(PrivateAPIView):
    @extend_schema(responses=SessionUser)
    def get(self, request: Request) -> Response:
        return Response(SessionUser(actor(request)).data)


class LogoutView(PrivateAPIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request) -> Response:
        user = actor(request)
        logout(request._request)
        record(Action.LOGOUT, actor=user, target_id=user.id)
        return Response(status=status.HTTP_204_NO_CONTENT)
