from rest_framework import viewsets, permissions, filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import Asset, Location, Category
from .serializers import AssetSerializer, LocationSerializer, CategorySerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
import qrcode
from io import BytesIO
from django.core.files.base import ContentFile
import uuid


class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['name', 'building']


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['name']


class AssetViewSet(viewsets.ModelViewSet):
    queryset = Asset.objects.all()
    serializer_class = AssetSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'category', 'current_location', 'responsible_person']
    search_fields = ['name', 'inventory_number', 'serial_number']
    ordering_fields = ['purchase_date', 'initial_value', 'created_at']

    def perform_create(self, serializer):
        year = serializer.validated_data.get('purchase_date', None)
        if year:
            year_str = str(year.year)
        else:
            year_str = 'XXXX'
        last_asset = Asset.objects.order_by('-id').first()
        if last_asset:
            seq = last_asset.id + 1
        else:
            seq = 1
        inventory_number = f"INV-{year_str}-{seq:04d}"

        qr_hash = uuid.uuid4()

        serializer.save(inventory_number=inventory_number, qr_code_hash=qr_hash)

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

        from .models import AssetHistory
        AssetHistory.objects.create(
            asset=asset,
            change_type='location',
            old_value=str(asset.current_location) if asset.current_location else 'brak',
            new_value=str(new_location),
            changed_by=request.user,
        )

        asset.current_location = new_location
        asset.save()
        return Response({
            'status': 'Lokalizacja zaktualizowana',
            'new_location': str(new_location)
        })

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        """
        Zwraca historię zmian dla danego zasobu.
        """
        asset = self.get_object()
        history = asset.history.all()[:50]
        from .serializers import AssetHistorySerializer
        serializer = AssetHistorySerializer(history, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def qr(self, request, pk=None):
        """
        Generuje kod QR dla zasobu.
        """
        import qrcode
        from io import BytesIO
        from django.http import HttpResponse

        asset = self.get_object()

        qr_data = f"https://TODO/asset/{asset.id}/{asset.qr_code_hash}"

        img = qrcode.make(qr_data)
        buffer = BytesIO()
        img.save(buffer, format='PNG')

        return HttpResponse(buffer.getvalue(), content_type='image/png')

