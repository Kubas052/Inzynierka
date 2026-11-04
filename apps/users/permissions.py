from rest_framework.permissions import BasePermission


class BaseCustomPermission(BasePermission):
    permission_codename = None

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser:
            return True

        return request.user.groups.filter(
            customgroup__is_active=True,
            permissions__codename=self.permission_codename,
        ).exists()


class CanViewUsers(BaseCustomPermission):
    permission_codename = 'can_view_users'


class CanManageUsers(BaseCustomPermission):
    permission_codename = 'can_manage_users'


class CanManageLocations(BaseCustomPermission):
    permission_codename = 'can_manage_locations'


class CanManageCategories(BaseCustomPermission):
    permission_codename = 'can_manage_categories'


class CanViewAssets(BaseCustomPermission):
    permission_codename = 'can_view_assets'


class CanCreateAssets(BaseCustomPermission):
    permission_codename = 'can_create_assets'


class CanEditAssets(BaseCustomPermission):
    permission_codename = 'can_edit_assets'


class CanDeleteAssets(BaseCustomPermission):
    permission_codename = 'can_delete_assets'


class CanChangeAssetStatus(BaseCustomPermission):
    permission_codename = 'can_change_asset_status'


class CanChangeAssetLocation(BaseCustomPermission):
    permission_codename = 'can_change_asset_location'


class CanChangeAssetResponsible(BaseCustomPermission):
    permission_codename = 'can_change_asset_responsible'


class CanAddAssetNote(BaseCustomPermission):
    permission_codename = 'can_add_asset_note'


class CanViewAssetFinancial(BaseCustomPermission):
    permission_codename = 'can_view_asset_financial'