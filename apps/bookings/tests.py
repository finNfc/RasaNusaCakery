from decimal import Decimal
from datetime import date, timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.villas.models import Villa, BlockedDate
from apps.bookings.models import Booking
from apps.payments.models import Payment
from apps.reviews.models import Review
from apps.villas.services import compute_total_price, check_availability
from apps.payments.services import handle_webhook

User = get_user_model()


class BookingAvailabilityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='guest1', email='guest1@test.com', password='pass1234')
        self.host = User.objects.create_user(username='host1', email='host1@test.com', password='pass1234', role='host')
        self.villa = Villa.objects.create(
            name='Test Villa',
            slug='test-villa',
            host=self.host,
            description='Test',
            location='Canggu',
            base_price=Decimal('500000'),
            cleaning_fee=Decimal('100000'),
            service_fee_percent=Decimal('10.00'),
            capacity=4,
            bedrooms=2,
            bathrooms=2,
            min_nights=1,
            max_guests=4,
        )

    def test_check_availability_no_conflicts(self):
        check_in = date.today() + timedelta(days=10)
        check_out = check_in + timedelta(days=3)
        available = check_availability(self.villa, check_in, check_out)
        self.assertTrue(available)

    def test_check_availability_conflicts_with_booking(self):
        check_in = date.today() + timedelta(days=10)
        check_out = check_in + timedelta(days=3)
        Booking.objects.create(
            villa=self.villa,
            guest=self.user,
            check_in=check_in,
            check_out=check_out,
            guests=2,
            base_price=Decimal('1500000'),
            cleaning_fee=Decimal('100000'),
            service_fee=Decimal('160000'),
            total_price=Decimal('1760000'),
            status='confirmed',
        )
        available = check_availability(self.villa, check_in, check_out)
        self.assertFalse(available)

    def test_check_availability_conflicts_with_blocked_date(self):
        BlockedDate.objects.create(
            villa=self.villa,
            start_date=date.today() + timedelta(days=10),
            end_date=date.today() + timedelta(days=12),
            reason='Maintenance'
        )
        check_in = date.today() + timedelta(days=11)
        check_out = check_in + timedelta(days=2)
        available = check_availability(self.villa, check_in, check_out)
        self.assertFalse(available)

    def test_check_availability_adjacent_dates_ok(self):
        check_in1 = date.today() + timedelta(days=10)
        check_out1 = check_in1 + timedelta(days=3)
        Booking.objects.create(
            villa=self.villa,
            guest=self.user,
            check_in=check_in1,
            check_out=check_out1,
            guests=2,
            base_price=Decimal('1500000'),
            cleaning_fee=Decimal('100000'),
            service_fee=Decimal('160000'),
            total_price=Decimal('1760000'),
            status='confirmed',
        )
        check_in2 = check_out1
        check_out2 = check_in2 + timedelta(days=2)
        available = check_availability(self.villa, check_in2, check_out2)
        self.assertTrue(available)


class PricingTests(TestCase):
    def setUp(self):
        self.host = User.objects.create_user(username='host1', email='host1@test.com', password='pass1234', role='host')
        self.villa = Villa.objects.create(
            name='Test Villa',
            slug='test-villa',
            host=self.host,
            description='Test',
            location='Canggu',
            base_price=Decimal('500000'),
            cleaning_fee=Decimal('100000'),
            service_fee_percent=Decimal('10.00'),
            capacity=4,
            bedrooms=2,
            bathrooms=2,
            min_nights=1,
            max_guests=4,
        )

    def test_compute_total_price(self):
        total = compute_total_price(self.villa, 3)
        self.assertEqual(total, Decimal('1760000'))

    def test_compute_total_price_min_nights(self):
        total = compute_total_price(self.villa, 1)
        self.assertEqual(total, Decimal('660000'))


class PaymentWebhookTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='guest1', email='guest1@test.com', password='pass1234')
        self.host = User.objects.create_user(username='host1', email='host1@test.com', password='pass1234', role='host')
        self.villa = Villa.objects.create(
            name='Test Villa',
            slug='test-villa',
            host=self.host,
            description='Test',
            location='Canggu',
            base_price=Decimal('500000'),
            cleaning_fee=Decimal('100000'),
            service_fee_percent=Decimal('10.00'),
            capacity=4,
            bedrooms=2,
            bathrooms=2,
            min_nights=1,
            max_guests=4,
        )
        self.booking = Booking.objects.create(
            villa=self.villa,
            guest=self.user,
            check_in=date.today() + timedelta(days=10),
            check_out=date.today() + timedelta(days=13),
            guests=2,
            base_price=Decimal('1500000'),
            cleaning_fee=Decimal('100000'),
            service_fee=Decimal('160000'),
            total_price=Decimal('1760000'),
            status='pending',
        )
        self.order_id = f'BV-{self.booking.id}-{self.booking.created_at.strftime("%Y%m%d%H%M%S")}'
        Payment.objects.create(
            booking=self.booking,
            order_id=self.order_id,
            snap_token='test-token',
            gross_amount=Decimal('1760000'),
            status='pending'
        )

    def test_handle_webhook_settlement(self):
        from unittest.mock import patch
        
        with patch('apps.payments.services.MIDTRANS_SERVER_KEY', 'test-server-key'):
            import hashlib
            notification = {
                'order_id': self.order_id,
                'status_code': '200',
                'gross_amount': '1760000.00',
                'transaction_status': 'settlement',
                'transaction_id': 'txn-123',
                'payment_type': 'bank_transfer',
            }
            data = f"{notification['order_id']}{notification['status_code']}{notification['gross_amount']}test-server-key"
            notification['signature_key'] = hashlib.sha512(data.encode()).hexdigest()
            
            payment = handle_webhook(notification)
            self.assertIsNotNone(payment)
            self.booking.refresh_from_db()
            self.assertEqual(self.booking.status, 'confirmed')
            self.assertEqual(payment.status, 'paid')

    def test_handle_webhook_deny(self):
        from unittest.mock import patch
        
        with patch('apps.payments.services.MIDTRANS_SERVER_KEY', 'test-server-key'):
            import hashlib
            notification = {
                'order_id': self.order_id,
                'status_code': '200',
                'gross_amount': '1760000.00',
                'transaction_status': 'deny',
                'transaction_id': 'txn-123',
                'payment_type': 'bank_transfer',
            }
            data = f"{notification['order_id']}{notification['status_code']}{notification['gross_amount']}test-server-key"
            notification['signature_key'] = hashlib.sha512(data.encode()).hexdigest()
            
            payment = handle_webhook(notification)
            self.assertIsNotNone(payment)
            self.booking.refresh_from_db()
            self.assertEqual(self.booking.status, 'cancelled')
            self.assertEqual(payment.status, 'failed')

    def test_handle_webhook_invalid_signature(self):
        notification = {
            'order_id': self.order_id,
            'status_code': '200',
            'gross_amount': '1760000.00',
            'transaction_status': 'settlement',
            'signature_key': 'invalid-signature',
        }
        payment = handle_webhook(notification)
        self.assertIsNone(payment)


class ReviewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='guest1', email='guest1@test.com', password='pass1234')
        self.host = User.objects.create_user(username='host1', email='host1@test.com', password='pass1234', role='host')
        self.villa = Villa.objects.create(
            name='Test Villa',
            slug='test-villa',
            host=self.host,
            description='Test',
            location='Canggu',
            base_price=Decimal('500000'),
            cleaning_fee=Decimal('100000'),
            service_fee_percent=Decimal('10.00'),
            capacity=4,
            bedrooms=2,
            bathrooms=2,
            min_nights=1,
            max_guests=4,
        )
        self.booking = Booking.objects.create(
            villa=self.villa,
            guest=self.user,
            check_in=date.today() - timedelta(days=10),
            check_out=date.today() - timedelta(days=7),
            guests=2,
            base_price=Decimal('1500000'),
            cleaning_fee=Decimal('100000'),
            service_fee=Decimal('160000'),
            total_price=Decimal('1760000'),
            status='completed',
        )

    def test_create_review_on_completed_booking(self):
        review = Review.objects.create(
            booking=self.booking,
            rating=5,
            comment='Great!'
        )
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.booking, self.booking)

    def test_create_review_unique_per_booking(self):
        Review.objects.create(booking=self.booking, rating=5, comment='Great!')
        with self.assertRaises(Exception):
            Review.objects.create(booking=self.booking, rating=4, comment='Good')
