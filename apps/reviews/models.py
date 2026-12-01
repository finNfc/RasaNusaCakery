from django.db import models
from django.conf import settings


class Review(models.Model):
    booking = models.ForeignKey('bookings.Booking', on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=5), name='rating_range'),
            models.UniqueConstraint(fields=['booking'], name='unique_booking_review'),
        ]

    def __str__(self):
        return f"Review on {self.booking} - {self.rating} stars"