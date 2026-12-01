from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('order_id', 'booking', 'status', 'gross_amount', 'created_at')
    list_filter = ('status',)
    search_fields = ('order_id', 'transaction_id')
