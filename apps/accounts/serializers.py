from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.villas.models import Villa
from apps.bookings.models import Booking

User = get_user_model()


class VillaDashboardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Villa
        fields = ('id', 'name', 'slug', 'base_price', 'capacity', 'created_at')


class BookingDashboardSerializer(serializers.ModelSerializer):
    villa_name = serializers.CharField(source='villa.name', read_only=True)
    guest_email = serializers.CharField(source='guest.email', read_only=True)

    class Meta:
        model = Booking
        fields = ('id', 'villa_name', 'guest_email', 'check_in', 'check_out', 'total_price', 'status', 'created_at')


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'role')
