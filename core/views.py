import json

from django.contrib.auth.models import Group
from django.core.cache import cache
from django.http import Http404
from loguru import logger
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from core.models import User
from core.permissions import IsAdminOrSuperUser, IsOwnerOrAdminOrSuperUser, IsSuperUser
from core.serializer import UserSerializer, GroupSerializer, AssignRoleSerializer

CACHE_USER_LIST = "user_list"
CACHE_USER_DETAIL = "user_detail_{}"


# Create your views here.
class UserListCreateView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsAuthenticated(), IsAdminOrSuperUser()]
        return []

    def get(self, request):
        users = cache.get(CACHE_USER_LIST)

        if not users:
            data = User.objects.all().order_by('username')[:10]
            serializer = UserSerializer(data, many=True)
            users_data = json.dumps({'users': serializer.data})

            cache.set(CACHE_USER_LIST, users_data, timeout=60 * 60)

            response = Response(json.loads(users_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(users))
        response['X-Data-Source'] = 'cache'
        return response

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()

            cache.delete(CACHE_USER_LIST)
            logger.info(f"User {user.id} created by {request.user.username}")

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserDetailView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method == 'DELETE':
            return [IsAuthenticated(), IsAdminOrSuperUser()]
        return [IsAuthenticated(), IsOwnerOrAdminOrSuperUser()]

    def get_object(self, pk):
        try:
            user = User.objects.get(pk=pk)
            self.check_object_permissions(self.request, user)
            return user
        except User.DoesNotExist:
            logger.info(f"User with ID {pk} not found")
            raise Http404

    def get(self, request, pk):
        user = cache.get(CACHE_USER_DETAIL.format(pk))

        if not user:
            data = self.get_object(pk)
            serializer = UserSerializer(data)
            user_data = json.dumps(serializer.data)

            cache.set(CACHE_USER_DETAIL.format(pk), user_data, timeout=60 * 60)

            response = Response(json.loads(user_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(user))
        response['X-Data-Source'] = 'cache'
        return response

    def put(self, request, pk):
        user = self.get_object(pk)
        serializer = UserSerializer(user, data=request.data)
        if serializer.is_valid():
            serializer.save()

            cache.delete(CACHE_USER_LIST)
            cache.delete(CACHE_USER_DETAIL.format(pk))
            logger.info(f"User {user.id} updated by {request.user.username}")

            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        user = self.get_object(pk)
        user.delete()

        cache.delete(CACHE_USER_LIST)
        cache.delete(CACHE_USER_DETAIL.format(pk))
        logger.info(f"User {user.id} deleted by {request.user.username}")

        return Response(status=status.HTTP_204_NO_CONTENT)


CACHE_GROUP_LIST = "group_list"
CACHE_GROUP_DETAIL = "group_detail_{}"


class GroupListCreateView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsSuperUser]

    def get(self, request):
        groups = cache.get(CACHE_GROUP_LIST)

        if not groups:
            data = Group.objects.all().order_by('name')[:10]
            serializer = GroupSerializer(data, many=True)
            groups_data = json.dumps({'groups': serializer.data})

            cache.set(CACHE_GROUP_LIST, groups_data, timeout=60 * 60)

            response = Response(json.loads(groups_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(groups))
        response['X-Data-Source'] = 'cache'
        return response

    def post(self, request):
        serializer = GroupSerializer(data=request.data)
        if serializer.is_valid():
            group = serializer.save()

            cache.delete(CACHE_GROUP_LIST)
            logger.info(f"Group {group.id} created by {request.user.username}")

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class GroupDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsSuperUser]

    def get_object(self, pk):
        try:
            group = Group.objects.get(pk=pk)
            self.check_object_permissions(self.request, group)
            return group
        except Group.DoesNotExist:
            logger.info(f"Group with ID {pk} not found")
            raise Http404

    def get(self, request, pk):
        group = cache.get(CACHE_GROUP_DETAIL.format(pk))

        if not group:
            data = self.get_object(pk)
            serializer = GroupSerializer(data)
            group_data = json.dumps(serializer.data)

            cache.set(CACHE_GROUP_DETAIL.format(pk), group_data, timeout=60 * 60)

            response = Response(json.loads(group_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(group))
        response['X-Data-Source'] = 'cache'
        return response

    def put(self, request, pk):
        group = self.get_object(pk)
        serializer = GroupSerializer(group, data=request.data)
        if serializer.is_valid():
            serializer.save()

            cache.delete(CACHE_GROUP_LIST)
            cache.delete(CACHE_GROUP_DETAIL.format(pk))
            logger.info(f"Group {group.id} updated by {request.user.username}")

            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        group = self.get_object(pk)
        group.delete()

        cache.delete(CACHE_GROUP_LIST)
        cache.delete(CACHE_GROUP_DETAIL.format(pk))
        logger.info(f"Group {group.id} deleted by {request.user.username}")

        return Response(status=status.HTTP_204_NO_CONTENT)


class AssignRoleView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsSuperUser]

    def post(self, request):
        serializer = AssignRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = get_object_or_404(User, pk=serializer.validated_data['user_id'])
        group = get_object_or_404(Group, pk=serializer.validated_data['group_id'])

        user.groups.add(group)
        logger.info(f"Assigned group {group.name} to user {user.username} by {request.user.username}")
        return Response(serializer.data, status=status.HTTP_201_CREATED)
