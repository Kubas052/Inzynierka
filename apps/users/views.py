from django.contrib.auth.models import Permission
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CustomGroup, User
from .permissions import CanManageUsers, CanViewUsers
from .serializers import (
    ChangePasswordSerializer,
    GroupSerializer,
    MeUpdateSerializer,
    PermissionSerializer,
    UserCreateSerializer,
    UserSerializer,
)


ALLOWED_PERMISSIONS = [
    'assets.can_view_assets',
    'assets.can_create_assets',
    'assets.can_edit_assets',
    'assets.can_delete_assets',
    'assets.can_change_asset_status',
    'assets.can_change_asset_location',
    'assets.can_change_asset_responsible',
    'assets.can_add_asset_note',
    'assets.can_view_asset_financial',
    'assets.can_manage_locations',
    'assets.can_manage_categories',
    'users.can_view_users',
    'users.can_manage_users',
]


class PermissionListView(APIView):
    permission_classes = [CanManageUsers]

    def get(self, request):
        codenames = [perm.split('.')[1] for perm in ALLOWED_PERMISSIONS]
        permissions = Permission.objects.filter(codename__in=codenames).order_by('content_type__app_label', 'codename')
        serializer = PermissionSerializer(permissions, many=True)
        return Response({'message': 'Permisje wyświetlone.', 'data': serializer.data}, status=status.HTTP_200_OK)


class GroupViewSet(viewsets.ModelViewSet):
    queryset = CustomGroup.objects.all().order_by('id')
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAuthenticated, CanManageUsers]


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by('id')
    lookup_value_regex = r'\d+'

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        return UserSerializer

    def get_permissions(self):
        if self.action in ('me', 'change_password'):
            return [permissions.IsAuthenticated()]
        if self.action == 'list':
            return [permissions.IsAuthenticated(), CanViewUsers()]
        if self.action == 'retrieve':
            return [permissions.IsAuthenticated()]
        if self.action in ('create', 'update', 'partial_update', 'destroy', 'assign_groups'):
            return [permissions.IsAuthenticated(), CanManageUsers()]
        return [permissions.IsAuthenticated()]

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if request.user.id != instance.id and not CanViewUsers().has_permission(request, self):
            self.permission_denied(request)
        return super().retrieve(request, *args, **kwargs)

    @action(detail=False, methods=['get', 'patch'], url_path='me')
    def me(self, request):
        if request.method == 'GET':
            return Response(UserSerializer(request.user).data)
        serializer = MeUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)

    @action(detail=False, methods=['post'], url_path='me/change-password')
    def change_password(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Hasło zostało zmienione.'}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='assign-groups')
    def assign_groups(self, request, pk=None):
        user = self.get_object()
        group_ids = request.data.get('group_ids')
        if not isinstance(group_ids, list):
            return Response({'error': 'group_ids musi być listą.'}, status=status.HTTP_400_BAD_REQUEST)

        groups = CustomGroup.objects.filter(id__in=group_ids)
        if groups.count() != len(set(group_ids)):
            return Response({'error': 'Niektóre grupy nie istnieją.'}, status=status.HTTP_400_BAD_REQUEST)

        existing = list(user.groups.values_list('name', flat=True))
        warning = None
        if existing:
            warning = f'Użytkownik należy już do: {", ".join(existing)}.'

        user.groups.set(groups)
        return Response({
            'detail': 'Grupy zaktualizowane.',
            'warning': warning,
            'groups': [{'id': g.id, 'name': g.name} for g in user.groups.all()],
        })