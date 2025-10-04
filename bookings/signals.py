from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from properties.models import Booking, Commission
from notifications.models import Notification


@receiver(post_save, sender=Booking)
def booking_created_notification(sender, instance, created, **kwargs):
    """Send notification when booking is created or updated"""
    if created:
        # Notify property owner about new booking
        Notification.objects.create(
            user=instance.property.owner,
            title="New Booking Request",
            message=f"New booking request for {instance.property.title} on {instance.scheduled_datetime.strftime('%Y-%m-%d %H:%M')}",
            notification_type='booking',
            related_object_id=instance.id
        )
        
        # Notify agency agents if property belongs to agency
        if instance.property.agency:
            for agent in instance.property.agency.agents.all():
                Notification.objects.create(
                    user=agent,
                    title="New Booking Request",
                    message=f"New booking request for {instance.property.title} on {instance.scheduled_datetime.strftime('%Y-%m-%d %H:%M')}",
                    notification_type='booking',
                    related_object_id=instance.id
                )
    else:
        # Notify user about booking status change
        if instance.status in ['confirmed', 'declined']:
            Notification.objects.create(
                user=instance.user,
                title=f"Booking {instance.status.title()}",
                message=f"Your booking for {instance.property.title} has been {instance.status}",
                notification_type='booking',
                related_object_id=instance.id
            )


@receiver(pre_save, sender=Booking)
def booking_status_change(sender, instance, **kwargs):
    """Handle booking status changes"""
    if instance.pk:
        try:
            old_instance = Booking.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                # Mark as completed if status changed to completed
                if instance.status == 'completed':
                    instance.updated_at = timezone.now()
        except Booking.DoesNotExist:
            pass


@receiver(post_save, sender=Commission)
def commission_created_notification(sender, instance, created, **kwargs):
    """Send notification when commission is created or paid"""
    if created:
        # Notify agent about new commission
        Notification.objects.create(
            user=instance.contract.agent,
            title="New Commission",
            message=f"New commission of {instance.amount} {instance.currency} for {instance.contract.property.title}",
            notification_type='commission',
            related_object_id=instance.id
        )
    elif instance.status == 'paid' and instance.paid_at:
        # Notify agent when commission is paid
        Notification.objects.create(
            user=instance.contract.agent,
            title="Commission Paid",
            message=f"Commission of {instance.amount} {instance.currency} has been paid for {instance.contract.property.title}",
            notification_type='commission',
            related_object_id=instance.id
        )
