from rest_framework import serializers
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    booking_id = serializers.IntegerField(source='booking.id', read_only=True)
    villa_name = serializers.CharField(source='booking.villa.name', read_only=True)
    guest_name = serializers.CharField(source='booking.guest.username', read_only=True)

    class Meta:
        model = Review
        fields = (
            'id', 'booking_id', 'villa_name', 'guest_name', 'rating',
            'comment', 'created_at'
        )
        read_only_fields = ('id', 'booking_id', 'villa_name', 'guest_name', 'created_at')


class ReviewCreateSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(required=False, allow_blank=True)

    def validate_booking_id(self, value):
        from apps.bookings.models import Booking
        try:
            booking = Booking.objects.get(id=value)
            if booking.status != 'completed':
                raise serializers.ValidationError('Booking must be completed to review')
            return booking
        except Booking.DoesNotExist:
            raise serializers.ValidationError('Booking not found')

    def create(self, validated_data):
        booking = validated_data['booking_id']
        review = Review.objects.create(
            booking=booking,
            rating=validated_data['rating'],
            comment=validated_data.get('comment', '')
        )
        return review
