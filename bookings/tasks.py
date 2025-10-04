from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from properties.models import Booking, Commission
from notifications.models import Notification


@shared_task
def send_booking_reminders():
    """Send reminders for upcoming bookings"""
    tomorrow = timezone.now() + timedelta(days=1)
    start_of_tomorrow = tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_tomorrow = tomorrow.replace(hour=23, minute=59, second=59, microsecond=999999)
    
    upcoming_bookings = Booking.objects.filter(
        scheduled_datetime__range=(start_of_tomorrow, end_of_tomorrow),
        status='confirmed'
    ).select_related('property', 'user')
    
    for booking in upcoming_bookings:
        # Remind user about upcoming booking
        Notification.objects.create(
            user=booking.user,
            title="Booking Reminder",
            message=f"You have a property viewing tomorrow at {booking.scheduled_datetime.strftime('%H:%M')} for {booking.property.title}",
            notification_type='booking',
            related_object_id=booking.id
        )
        
        # Remind property owner
        Notification.objects.create(
            user=booking.property.owner,
            title="Booking Reminder",
            message=f"You have a property viewing tomorrow at {booking.scheduled_datetime.strftime('%H:%M')} for {booking.property.title}",
            notification_type='booking',
            related_object_id=booking.id
        )


@shared_task
def cleanup_expired_bookings():
    """Mark past bookings as completed or cancelled"""
    past_bookings = Booking.objects.filter(
        scheduled_datetime__lt=timezone.now() - timedelta(hours=2),
        status__in=['pending', 'confirmed']
    )
    
    for booking in past_bookings:
        if booking.status == 'confirmed':
            booking.status = 'completed'
        else:
            booking.status = 'cancelled'
        booking.save()


@shared_task
def process_pending_commissions():
    """Process pending commissions for completed transactions"""
    # This would integrate with payment processing
    # For now, just log pending commissions
    pending_commissions = Commission.objects.filter(status='pending')
    
    for commission in pending_commissions:
        # Here you would integrate with payment gateway
        # to actually process the commission payment
        pass
