from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Villa, VillaImage, SeasonalPrice, BlockedDate, Amenity, VillaAmenity, Wishlist
from apps.reviews.models import Review

User = get_user_model()


class AmenitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Amenity
        fields = ('id', 'name', 'icon')


class VillaImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = VillaImage
        fields = ('id', 'image', 'is_cover')


class SeasonalPriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeasonalPrice
        fields = ('id', 'start_date', 'end_date', 'price')


class BlockedDateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlockedDate
        fields = ('id', 'start_date', 'end_date', 'reason')


class ReviewMiniSerializer(serializers.ModelSerializer):
    guest_name = serializers.CharField(source='guest.username', read_only=True)

    class Meta:
        model = Review
        fields = ('id', 'rating', 'comment', 'guest_name', 'created_at')


class VillaSerializer(serializers.ModelSerializer):
    images = VillaImageSerializer(many=True, read_only=True)
    amenities = AmenitySerializer(many=True, read_only=True)
    host_name = serializers.CharField(source='host.username', read_only=True)
    total_price = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    is_wishlisted = serializers.SerializerMethodField()

    class Meta:
        model = Villa
        fields = (
            'id', 'name', 'slug', 'description', 'location', 'latitude', 'longitude',
            'base_price', 'cleaning_fee', 'service_fee_percent', 'capacity', 'bedrooms',
            'bathrooms', 'min_nights', 'max_guests', 'host', 'host_name', 'images',
            'amenities', 'total_price', 'reviews', 'average_rating', 'review_count',
            'is_wishlisted'
        )

    def get_total_price(self, obj):
        request = self.context.get('request')
        if request and request.query_params.get('nights'):
            try:
                nights = int(request.query_params['nights'])
                from .services import compute_total_price
                return compute_total_price(obj, nights)
            except (ValueError, TypeError):
                return None
        return None

    def get_reviews(self, obj):
        reviews = obj.reviews.all()[:10]
        return ReviewMiniSerializer(reviews, many=True).data

    def get_average_rating(self, obj):
        reviews = obj.reviews.all()
        if reviews.exists():
            return round(sum(r.rating for r in reviews) / reviews.count(), 1)
        return None

    def get_review_count(self, obj):
        return obj.reviews.count()

    def get_is_wishlisted(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.wishlist.filter(user=request.user).exists()
        return False


class VillaSearchSerializer(serializers.Serializer):
    location = serializers.CharField(required=False)
    min_price = serializers.DecimalField(required=False, max_digits=12, decimal_places=2)
    max_price = serializers.DecimalField(required=False, max_digits=12, decimal_places=2)
    min_capacity = serializers.IntegerField(required=False)
    min_nights = serializers.IntegerField(required=False)
    check_in = serializers.DateField(required=False)
    check_out = serializers.DateField(required=False)
