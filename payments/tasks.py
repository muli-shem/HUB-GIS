from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .models import Payment


@shared_task
def cleanup_expired_payments():
    """Clean up expired pending payments"""
    expiry_time = timezone.now() - timedelta(hours=24)
    
    expired_payments = Payment.objects.filter(
        status=Payment.Status.PENDING,
        created_at__lt=expiry_time
    )
    
    count = expired_payments.count()
    expired_payments.update(status=Payment.Status.CANCELLED)
    
    return f"Cancelled {count} expired payments"


@shared_task
def process_commission_payouts():
    """Process pending commission payouts"""
    from properties.models import Commission
    
    pending_commissions = Commission.objects.filter(
        status=Commission.Status.PENDING
    )
    
    processed = 0
    for commission in pending_commissions:
        # Logic to process commission payout would go here
        # This could integrate with payment gateways to send money to agents
        processed += 1
    
    return f"Processed {processed} commission payouts"


@shared_task
def send_payment_reminders():
    """Send payment reminders for unpaid properties"""
    from properties.models import Property
    from notifications.models import Notification
    
    # Find properties that are approved but not paid for more than 3 days
    reminder_time = timezone.now() - timedelta(days=3)
    
    unpaid_properties = Property.objects.filter(
        status=Property.Status.APPROVED,
        is_paid=False,
        updated_at__lt=reminder_time
    )
    
    sent = 0
    for property_obj in unpaid_properties:
        # Check if reminder already sent recently
        recent_reminder = Notification.objects.filter(
            user=property_obj.owner,
            type='payment_reminder',
            created_at__gte=timezone.now() - timedelta(days=1)
        ).exists()
        
        if not recent_reminder:
            Notification.objects.create(
                user=property_obj.owner,
                type='payment_reminder',
                message=f"Payment required for your property '{property_obj.title}' to make it visible",
                payload={'property_id': property_obj.id}
            )
            sent += 1
    
    return f"Sent {sent} payment reminders"
