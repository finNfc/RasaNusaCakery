import json
import hashlib
import base64
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from decouple import config
from .models import Payment


MIDTRANS_SERVER_KEY = config('MIDTRANS_SERVER_KEY', default='')
MIDTRANS_CLIENT_KEY = config('MIDTRANS_CLIENT_KEY', default='')
MIDTRANS_IS_SANDBOX = config('MIDTRANS_IS_SANDBOX', default=True, cast=bool)

BASE_URL = 'https://api.sandbox.midtrans.com/v2' if MIDTRANS_IS_SANDBOX else 'https://api.midtrans.com/v2'


def _post(url, headers, payload):
    data = json.dumps(payload).encode()
    req = Request(url, data=data, headers=headers, method='POST')
    try:
        with urlopen(req) as resp:
            return resp.status, resp.read().decode()
    except HTTPError as e:
        return e.code, e.read().decode()


def create_snap_token(booking):
    """Create Midtrans Snap token for booking payment."""
    order_id = f'BV-{booking.id}-{booking.created_at.strftime("%Y%m%d%H%M%S")}'

    payload = {
        'transaction_details': {
            'order_id': order_id,
            'gross_amount': float(booking.total_price)
        },
        'customer_details': {
            'email': booking.guest.email,
            'first_name': booking.guest.username
        },
        'item_details': [{
            'id': str(booking.villa.id),
            'price': float(booking.base_price),
            'quantity': (booking.check_out - booking.check_in).days,
            'name': booking.villa.name
        }, {
            'id': 'cleaning-fee',
            'price': float(booking.cleaning_fee),
            'quantity': 1,
            'name': 'Cleaning Fee'
        }, {
            'id': 'service-fee',
            'price': float(booking.service_fee),
            'quantity': 1,
            'name': 'Service Fee'
        }]
    }

    auth_string = base64.b64encode(f'{MIDTRANS_SERVER_KEY}:'.encode()).decode()
    headers = {
        'Authorization': f'Basic {auth_string}',
        'Content-Type': 'application/json'
    }

    status, body = _post(f'{BASE_URL}/charge', headers, payload)
    if status == 201:
        data = json.loads(body)
        payment, created = Payment.objects.update_or_create(
            booking=booking,
            defaults={
                'order_id': order_id,
                'snap_token': data.get('token'),
                'gross_amount': booking.total_price,
                'status': 'pending'
            }
        )
        return payment
    return None


def verify_webhook_signature(notification):
    """Verify Midtrans webhook signature."""
    server_key = MIDTRANS_SERVER_KEY
    signature_key = notification.get('signature_key', '')

    data = f"{notification.get('order_id')}{notification.get('status_code')}{notification.get('gross_amount')}{server_key}"
    expected_signature = hashlib.sha512(data.encode()).hexdigest()

    return signature_key == expected_signature


def handle_webhook(notification):
    """Handle Midtrans webhook notification."""
    order_id = notification.get('order_id')
    transaction_status = notification.get('transaction_status')
    fraud_status = notification.get('fraud_status', 'accept')

    try:
        payment = Payment.objects.get(order_id=order_id)
    except Payment.DoesNotExist:
        return None

    if not verify_webhook_signature(notification):
        return None

    payment.transaction_id = notification.get('transaction_id')
    payment.payment_type = notification.get('payment_type')
    payment.raw_response = notification
    payment.save()

    if transaction_status == 'capture':
        if fraud_status == 'accept':
            payment.status = 'paid'
            payment.booking.status = 'confirmed'
    elif transaction_status == 'settlement':
        payment.status = 'paid'
        payment.booking.status = 'confirmed'
    elif transaction_status in ['deny', 'cancel', 'expire']:
        payment.status = 'failed'
        payment.booking.status = 'cancelled'
    elif transaction_status == 'pending':
        payment.status = 'pending'

    payment.save()
    payment.booking.save()

    return payment
