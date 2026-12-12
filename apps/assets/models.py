from django.db import models
from django.conf import settings


class Location(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nazwa sali/pomieszczenia")
    floor = models.CharField(max_length=20, blank=True, null=True, verbose_name="Piętro")
    building = models.CharField(max_length=50, blank=True, null=True, verbose_name="Budynek")
    svg_element_id = models.CharField(max_length=100, blank=True, null=True, help_text="ID elementu na mapie SVG")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Lokalizacja"
        verbose_name_plural = "Lokalizacje"
        permissions = [
            ('can_manage_locations', 'Może zarządzać lokalizacjami'),
        ]


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nazwa kategorii")
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='children',
                               verbose_name="Kategoria nadrzędna")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Kategoria"
        verbose_name_plural = "Kategorie"
        permissions = [
            ('can_manage_categories', 'Może zarządzać kategoriami'),
        ]


class Asset(models.Model):
    STATUS_CHOICES = (
        ('operational', 'Sprawny'),
        ('damaged', 'Uszkodzony'),
        ('under_repair', 'W naprawie'),
        ('disposed', 'Zlikwidowany'),
    )

    # podstawowe informacje
    inventory_number = models.CharField(max_length=50, unique=True, blank=True, verbose_name="Numer inwentarzowy")
    name = models.CharField(max_length=200, verbose_name="Nazwa sprzętu")
    description = models.TextField(blank=True, null=True, verbose_name="Opis")

    # tech stuff
    manufacturer = models.CharField(max_length=100, blank=True, null=True, verbose_name="Producent")
    model = models.CharField(max_length=100, blank=True, null=True, verbose_name="Model")
    serial_number = models.CharField(max_length=100, blank=True, null=True, verbose_name="Numer seryjny")
    production_year = models.IntegerField(null=True, blank=True, verbose_name="Rok produkcji")

    # potem podlaczyc pod apke ksiegowa
    purchase_date = models.DateField(null=True, blank=True, verbose_name="Data zakupu")
    initial_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                        verbose_name="Wartość początkowa")
    depreciation_value = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Umorzenie")

    # status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='operational',
                              verbose_name="Stan techniczny")

    # relacje
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Kategoria")
    current_location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True,
                                         verbose_name="Aktualna lokalizacja")
    responsible_person = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='responsible_assets',
        verbose_name="Osoba odpowiedzialna"
    )

    # QR later zrobic
    qr_code_hash = models.UUIDField(unique=True, null=True, blank=True, verbose_name="Hash kodu QR")

    # timestampy
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.inventory_number or 'BRAK'} - {self.name}"

    class Meta:
        verbose_name = "Zasób"
        verbose_name_plural = "Zasoby"
        permissions = [
            ('can_view_assets', 'Może wyświetlać zasoby'),
            ('can_create_assets', 'Może tworzyć zasoby'),
            ('can_edit_assets', 'Może edytować dane zasobów'),
            ('can_delete_assets', 'Może usuwać zasoby'),
            ('can_change_asset_status', 'Może zmieniać stan techniczny zasobu'),
            ('can_change_asset_location', 'Może zmieniać lokalizację zasobu'),
            ('can_change_asset_responsible', 'Może zmieniać osobę odpowiedzialną'),
            ('can_add_asset_note', 'Może dodawać notatki do historii zasobu'),
            ('can_view_asset_financial', 'Może wyświetlać dane finansowe zasobów'),
        ]

class AssetHistory(models.Model):
    CHANGE_TYPES = (
        ('location', 'Zmiana lokalizacji'),
        ('status', 'Zmiana stanu'),
        ('responsible', 'Zmiana odpowiedzialnego'),
        ('note', 'Notatka'),
        ('name', 'Zmiana nazwy'),
        ('description', 'Zmiana opisu'),
        ('manufacturer', 'Zmiana producenta'),
        ('model', 'Zmiana modelu'),
        ('serial_number', 'Zmiana numeru seryjnego'),
        ('production_year', 'Zmiana roku produkcji'),
        ('purchase_date', 'Zmiana daty zakupu'),
        ('initial_value', 'Zmiana wartości początkowej'),
        ('depreciation_value', 'Zmiana umorzenia'),
        ('category', 'Zmiana kategorii'),
    )

    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='history')
    change_type = models.CharField(max_length=20, choices=CHANGE_TYPES, default='location')
    old_value = models.CharField(max_length=255, blank=True, null=True)
    new_value = models.CharField(max_length=255, blank=True, null=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.asset} - {self.change_type} - {self.timestamp}"

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Historia zasobu"
        verbose_name_plural = "Historie zasobów"