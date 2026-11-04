from django.contrib import admin
from .models import Asset, Location, Category, AssetHistory

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'floor', 'building', 'id')
    search_fields = ('name', 'building')

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'id')
    search_fields = ('name',)

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ('inventory_number', 'name', 'current_location', 'status', 'responsible_person', 'id')
    list_filter = ('status', 'category', 'current_location')
    search_fields = ('name', 'inventory_number', 'serial_number')
    readonly_fields = ('qr_code_hash', 'created_at', 'updated_at')

@admin.register(AssetHistory)
class AssetHistoryAdmin(admin.ModelAdmin):
    list_display = ('asset', 'change_type', 'new_value', 'changed_by', 'timestamp', 'id')
    list_filter = ('change_type', 'timestamp')
    search_fields = ('asset__name',)