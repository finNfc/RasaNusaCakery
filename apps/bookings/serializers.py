from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Booking
from apps.villas.models import Villa
from apps.villas.services import check_availability, compute_total_price
from datetime import datetime, timedelta

User = get_user_model()


class BookingCreateSerializer(serializers.Serializer):
    villa_slug = serializers.SlugField(write_only=True)
    check_in = serializers.DateField()
    check_out = serializers.DateField()
    guests = serializers.IntegerField(min_value=1)
    special_requests = serializers.CharField(required=False, allow_blank=True)

    def validate(self, data):
        villa_slug = data.get('villa_slug')
        check_in = data.get('check_in')
        check_out = data.get('check_out')

        try:
            villa = Villa.objects.get(slug=villa_slug)
        except Villa.DoesNotExist:
            raise serializers.ValidationError({'villa_slug': 'Villa not found'})

        if check_in >= check_out:
            raise serializers.ValidationError({'check_out': 'Check-out must be after check-in'})

        if check_in < datetime.now().date():
            raise serializers.ValidationError({'check_in': 'Check-in must be in future'})

        if data['guests'] > villa.capacity:
            raise serializers.ValidationError({'guests': f'Max capacity is {villa.capacity}'})

        if not check_availability(villa, check_in, check_out):
            raise serializers.ValidationError({'availability': 'Villa not available for dates'})

        data['villa'] = villa
        return data

    def create(self, validated_data):
        user = self.context['request'].user
        villa = validated_data['villa']
        check_in = validated_data['check_in']
        check_out = validated_data['check_out']
        nights = (check_out - check_in).days
        total = compute_total_price(villa, nights)

        booking = Booking.objects.create(
            guest=user,
            villa=villa,
            check_in=check_in,
            check_out=check_out,
            guests=validated_data['guests'],
            base_price=villa.base_price,
            cleaning_fee=villa.cleaning_fee,
            service_fee=float(total) - float(villa.base_price) * nights - float(villa.cleaning_fee),
            total_price=total,
            special_requests=validated_data.get('special_requests', ''),
            status='pending'
        )
        return booking


class BookingSerializer(serializers.ModelSerializer):
    villa_name = serializers.CharField(source='villa.name', read_only=True)
    villa_slug = serializers.CharField(source='villa.slug', read_only=True)
    guest_email = serializers.CharField(source='guest.email', read_only=True)

    class Meta:
        model = Booking
        fields = (
            'id', 'guest', 'guest_email', 'villa', 'villa_name', 'villa_slug',
            'check_in', 'check_out', 'guests', 'status', 'base_price', 'cleaning_fee',
            'service_fee', 'total_price', 'special_requests', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'guest', 'guest_email', 'base_price', 'cleaning_fee', 'service_fee', 'total_price', 'created_at', 'updated_at')
