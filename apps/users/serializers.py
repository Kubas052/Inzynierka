from django.contrib.auth.models import Permission
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import CustomGroup, User


class PermissionSerializer(serializers.ModelSerializer):
    app_label = serializers.CharField(source='content_type.app_label', read_only=True)

    class Meta:
        model = Permission
        fields = ['id', 'codename', 'name', 'app_label']


class GroupSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)
    users = serializers.SerializerMethodField()
    permission_ids = serializers.PrimaryKeyRelatedField(
        source='permissions', queryset=Permission.objects.all(),
        many=True, write_only=True, required=False
    )
    user_ids = serializers.PrimaryKeyRelatedField(
        source='user_set', queryset=User.objects.all(),
        many=True, write_only=True, required=False
    )

    class Meta:
        model = CustomGroup
        fields = ['id', 'name', 'is_active', 'permissions', 'permission_ids', 'users', 'user_ids']

    def get_users(self, obj):
        return [{'id': u.id, 'username': u.username} for u in obj.user_set.all()]


class UserSerializer(serializers.ModelSerializer):
    groups = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    group_ids = serializers.PrimaryKeyRelatedField(
        source='groups', queryset=CustomGroup.objects.all(),
        many=True, write_only=True, required=False
    )

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'phone', 'department', 'is_active', 'is_staff', 'is_superuser',
            'groups', 'group_ids', 'permissions',
            'date_joined', 'last_login',
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']

    def get_groups(self, obj):
        return [{'id': g.id, 'name': g.name} for g in obj.groups.all()]

    def get_permissions(self, obj):
        if obj.is_superuser:
            return PermissionSerializer(Permission.objects.all(), many=True).data
        group_ids = obj.groups.values_list('id', flat=True)
        perms = Permission.objects.filter(group__id__in=group_ids).distinct()
        return PermissionSerializer(perms, many=True).data


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    group_ids = serializers.PrimaryKeyRelatedField(
        source='groups', queryset=CustomGroup.objects.all(),
        many=True, write_only=True, required=False
    )

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'phone', 'department', 'password', 'group_ids',
        ]
        read_only_fields = ['id']

    def create(self, validated_data):
        groups = validated_data.pop('groups', [])
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        if groups:
            user.groups.set(groups)
        return user


class MeUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'phone', 'department']


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(write_only=True, required=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Stare hasło jest nieprawidłowe.')
        return value

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': 'Hasła nie są zgodne.'})
        return attrs

    def save(self):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user