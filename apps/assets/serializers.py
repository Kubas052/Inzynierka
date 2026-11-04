from rest_framework import serializers
from .models import Asset, Location, Category, AssetHistory
from apps.users.models import User


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ['id', 'name', 'floor', 'building', 'svg_element_id']


class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'parent', 'children']

    def get_children(self, obj):
        if obj.children.exists():
            return CategorySerializer(obj.children.all(), many=True).data
        return []


class AssetSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category', write_only=True, required=False
    )
    current_location = LocationSerializer(read_only=True)
    current_location_id = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(), source='current_location', write_only=True, required=False
    )
    responsible_person = serializers.StringRelatedField(read_only=True)
    responsible_person_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), source='responsible_person', write_only=True, required=False
    )

    class Meta:
        model = Asset
        fields = [
            'id', 'inventory_number', 'name', 'description',
            'manufacturer', 'model', 'serial_number', 'production_year',
            'purchase_date', 'initial_value', 'depreciation_value',
            'status', 'category', 'category_id', 'current_location', 'current_location_id',
            'responsible_person', 'responsible_person_id', 'qr_code_hash',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['qr_code_hash', 'created_at', 'updated_at', 'inventory_number']


class AssetHistorySerializer(serializers.ModelSerializer):
    changed_by = serializers.StringRelatedField()
    asset_name = serializers.CharField(source='asset.name', read_only=True)

    class Meta:
        model = AssetHistory
        fields = ['id', 'asset', 'asset_name', 'change_type', 'old_value', 'new_value', 'changed_by', 'timestamp']