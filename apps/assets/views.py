import uuid
from io import BytesIO

import qrcode
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.users.permissions import (
    CanAddAssetNote,
    CanChangeAssetLocation,
    CanChangeAssetResponsible,
    CanChangeAssetStatus,
    CanCreateAssets,
    CanDeleteAssets,
    CanEditAssets,
    CanManageCategories,
    CanManageLocations,
    CanViewAssets,
)

from .models import Asset, AssetHistory, Category, Location
from .serializers import (
    AssetHistorySerializer,
    AssetSerializer,
    CategorySerializer,
    LocationSerializer,
)


class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['name', 'building']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), CanManageLocations()]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['name']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), CanManageCategories()]


class AssetViewSet(viewsets.ModelViewSet):
    queryset = Asset.objects.all()
    serializer_class = AssetSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'category', 'current_location', 'responsible_person']
    search_fields = ['name', 'inventory_number', 'serial_number']
    ordering_fields = ['purchase_date', 'initial_value', 'created_at']

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'history', 'qr'):
            return [permissions.IsAuthenticated(), CanViewAssets()]
        if self.action == 'create':
            return [permissions.IsAuthenticated(), CanCreateAssets()]
        if self.action in ('update', 'partial_update'):
            return [permissions.IsAuthenticated(), CanEditAssets()]
        if self.action == 'destroy':
            return [permissions.IsAuthenticated(), CanDeleteAssets()]
        if self.action == 'scan':
            return [permissions.IsAuthenticated(), CanChangeAssetLocation()]
        if self.action == 'status':
            return [permissions.IsAuthenticated(), CanChangeAssetStatus()]
        if self.action == 'note':
            return [permissions.IsAuthenticated(), CanAddAssetNote()]
        if self.action == 'responsible':
            return [permissions.IsAuthenticated(), CanChangeAssetResponsible()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        # numer inwentarzowy generowany automatycznie przy tworzeniu zasobu
        year = serializer.validated_data.get('purchase_date', None)
        year_str = str(year.year) if year else 'XXXX'
        last_asset = Asset.objects.order_by('-id').first()
        seq = (last_asset.id + 1) if last_asset else 1
        inventory_number = f"INV-{year_str}-{seq:04d}"
        serializer.save(inventory_number=inventory_number, qr_code_hash=uuid.uuid4())

    def perform_update(self, serializer):
        # porównujemy stan przed i po zapisie, żeby zalogować zmiany w historii
        instance = self.get_object()
        before = {field: getattr(instance, field) for field in serializer.validated_data.keys()}

        # dla pól relacyjnych z sufiksem _id sprawdzamy też wartości nazw
        if 'current_location' in serializer.validated_data:
            before['current_location_name'] = str(instance.current_location) if instance.current_location else ''
        if 'responsible_person' in serializer.validated_data:
            before['responsible_person_name'] = instance.responsible_person.username if instance.responsible_person else ''
        if 'category' in serializer.validated_data:
            before['category_name'] = instance.category.name if instance.category else ''

        asset = serializer.save()

        for field, old_value in before.items():
            if field.endswith('_name'):
                continue
            if field == 'current_location':
                new_value = str(asset.current_location) if asset.current_location else ''
            elif field == 'responsible_person':
                new_value = asset.responsible_person.username if asset.responsible_person else ''
            elif field == 'category':
                new_value = asset.category.name if asset.category else ''
            else:
                new_value = getattr(asset, field)

            old_str = str(old_value) if old_value is not None else ''
            new_str = str(new_value) if new_value is not None else ''

            if old_str == new_str:
                continue

            AssetHistory.objects.create(
                asset=asset,
                change_type='location' if field == 'current_location' else
                            'responsible' if field == 'responsible_person' else
                            'category' if field == 'category' else
                            field,
                old_value=old_str[:255],
                new_value=new_str[:255],
                changed_by=self.request.user,
            )

    @action(detail=True, methods=['post'])
    def scan(self, request, pk=None):
        """
        Endpoint do skanowania kodu QR – zmienia lokalizację zasobu.
        Oczekuje: {'new_location_id': <id>}
        """
        asset = self.get_object()
        location_id = request.data.get('new_location_id')
        if not location_id:
            return Response({'error': 'Brak new_location_id'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            new_location = Location.objects.get(pk=location_id)
        except Location.DoesNotExist:
            return Response({'error': 'Lokalizacja nie istnieje'}, status=status.HTTP_404_NOT_FOUND)

        AssetHistory.objects.create(
            asset=asset, change_type='location',
            old_value=str(asset.current_location) if asset.current_location else '',
            new_value=str(new_location),
            changed_by=request.user,
        )
        asset.current_location = new_location
        asset.save()
        return Response({'status': 'Lokalizacja zaktualizowana', 'new_location': str(new_location)})

    @action(detail=True, methods=['post'])
    def status(self, request, pk=None):
        """
        Endpoint do zmiany stanu technicznego zasobu.
        Oczekuje: {'status': 'operational' | 'damaged' | 'under_repair' | 'disposed'}
        """
        asset = self.get_object()
        new_status = request.data.get('status')
        allowed = dict(Asset.STATUS_CHOICES)
        if new_status not in allowed:
            return Response({'error': 'Nieprawidłowy status.'}, status=status.HTTP_400_BAD_REQUEST)
        if new_status == asset.status:
            return Response({'detail': 'Status bez zmian.'})

        AssetHistory.objects.create(
            asset=asset, change_type='status',
            old_value=asset.status, new_value=new_status,
            changed_by=request.user,
        )
        asset.status = new_status
        asset.save()
        return Response(AssetSerializer(asset).data)

    @action(detail=True, methods=['post'])
    def responsible(self, request, pk=None):
        """
        Endpoint do zmiany osoby odpowiedzialnej za zasób.
        Oczekuje: {'responsible_person_id': <id>} lub {'responsible_person_id': null}
        """
        asset = self.get_object()
        user_id = request.data.get('responsible_person_id')
        if user_id is None:
            return Response({'error': 'Brak responsible_person_id.'}, status=status.HTTP_400_BAD_REQUEST)

        from apps.users.models import User
        try:
            new_person = User.objects.get(pk=user_id) if user_id else None
        except User.DoesNotExist:
            return Response({'error': 'Użytkownik nie istnieje.'}, status=status.HTTP_404_NOT_FOUND)

        AssetHistory.objects.create(
            asset=asset, change_type='responsible',
            old_value=asset.responsible_person.username if asset.responsible_person else '',
            new_value=new_person.username if new_person else '',
            changed_by=request.user,
        )
        asset.responsible_person = new_person
        asset.save()
        return Response(AssetSerializer(asset).data)

    @action(detail=True, methods=['post'])
    def note(self, request, pk=None):
        """
        Dodaje notatkę do historii zasobu (np. zgłoszenie usterki przez nauczyciela).
        Oczekuje: {'text': '<treść notatki>'}
        """
        asset = self.get_object()
        text = (request.data.get('text') or '').strip()
        if not text:
            return Response({'error': 'Pusta notatka.'}, status=status.HTTP_400_BAD_REQUEST)

        AssetHistory.objects.create(
            asset=asset, change_type='note',
            new_value=text[:255],
            changed_by=request.user,
        )
        return Response({'detail': 'Notatka dodana.'})

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        """
        Zwraca historię zmian dla danego zasobu.
        """
        asset = self.get_object()
        history = asset.history.all()[:50]
        return Response(AssetHistorySerializer(history, many=True).data)

    @action(detail=True, methods=['get'])
    def qr(self, request, pk=None):
        """
        Generuje kod QR dla zasobu.
        """
        asset = self.get_object()
        qr_data = f"https://TODO/asset/{asset.id}/{asset.qr_code_hash}"
        img = qrcode.make(qr_data)
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        return HttpResponse(buffer.getvalue(), content_type='image/png')
