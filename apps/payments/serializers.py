from rest_framework import serializers
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    booking_id = serializers.IntegerField(source='booking.id', read_only=True)
    villa_name = serializers.CharField(source='booking.villa.name', read_only=True)
    guest_email = serializers.CharField(source='booking.guest.email', read_only=True)

    class Meta:
        model = Payment
        fields = (
            'id', 'booking_id', 'villa_name', 'guest_email', 'order_id',
            'transaction_id', 'snap_token', 'status', 'gross_amount',
            'payment_type', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'booking_id', 'villa_name', 'guest_email', 'snap_token', 'transaction_id', 'created_at', 'updated_at')
