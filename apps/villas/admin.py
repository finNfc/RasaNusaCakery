from django.contrib import admin
from .models import Villa, VillaImage, Amenity, VillaAmenity, SeasonalPrice, BlockedDate


class VillaImageInline(admin.TabularInline):
    model = VillaImage
    extra = 1


@admin.register(Villa)
class VillaAdmin(admin.ModelAdmin):
    list_display = ('name', 'host', 'location', 'base_price', 'capacity')
    list_filter = ('location',)
    prepopulated_fields = {'slug': ('name',)}
    inlines = [VillaImageInline]


admin.site.register(Amenity)
admin.site.register(SeasonalPrice)
admin.site.register(BlockedDate)
