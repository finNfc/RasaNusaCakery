from django.db import models
from django.conf import settings


class Villa(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, limit_choices_to={'role': 'host'})
    description = models.TextField()
    location = models.CharField(max_length=100)  # Canggu, Ubud, Seminyak, Uluwatu
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)  # Per malam
    cleaning_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    service_fee_percent = models.DecimalField(max_digits=4, decimal_places=2, default=10.00)
    capacity = models.PositiveIntegerField()
    bedrooms = models.PositiveIntegerField()
    bathrooms = models.PositiveIntegerField()
    min_nights = models.PositiveIntegerField(default=1)
    max_guests = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Wishlist: users who saved this villa to their wishlist
    wishlist = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='Wishlist',
        related_name='wishlist_villas',
        blank=True
    )

    def __str__(self):
        return self.name


class VillaImage(models.Model):
    villa = models.ForeignKey(Villa, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='villas/%Y/%m/%d/')
    is_cover = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-is_cover', 'uploaded_at']


class Amenity(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=50, blank=True)  # CSS class or icon name
    
    class Meta:
        verbose_name_plural = 'Amenities'
    
    def __str__(self):
        return self.name


class VillaAmenity(models.Model):
    villa = models.ForeignKey(Villa, on_delete=models.CASCADE, related_name='villa_amenities')
    amenity = models.ForeignKey(Amenity, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('villa', 'amenity')


class Wishlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    villa = models.ForeignKey(Villa, on_delete=models.CASCADE, related_name='wishlist_entries')
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'villa')
        ordering = ['-added_at']

    def __str__(self):
        return f"{self.user.username} -> {self.villa.name}"


class SeasonalPrice(models.Model):
    villa = models.ForeignKey(Villa, on_delete=models.CASCADE, related_name='seasonal_prices')
    start_date = models.DateField()
    end_date = models.DateField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        ordering = ['start_date']
    
    def __str__(self):
        return f"{self.villa.name}: {self.start_date} - {self.end_date}"


class BlockedDate(models.Model):
    villa = models.ForeignKey(Villa, on_delete=models.CASCADE, related_name='blocked_dates')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.CharField(max_length=200, blank=True)
    
    class Meta:
        ordering = ['start_date']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F('start_date')),
                name='blocked_end_after_start'
            )
        ]
    
    def __str__(self):
        return f"{self.villa.name} blocked: {self.start_date} - {self.end_date}"
