from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Payment
from notifications.models import Notification


@receiver(post_save, sender=Payment)
def payment_status_changed(sender, instance, created, **kwargs):
    """Send notifications when payment status changes"""
    if not created and instance.status == Payment.Status.COMPLETED:
        # Notify user of successful payment
        Notification.objects.create(
            user=instance.user,
            type=Notification.Type.PAYMENT_COMPLETED,
            message=f"Payment of {instance.amount} {instance.currency} completed successfully",
            payload={
                'payment_id': instance.id,
                'payment_type': instance.payment_type,
                'amount': str(instance.amount),
                'currency': instance.currency
            }
        )
        
        # If property payment, activate property
        if instance.property and instance.payment_type in ['advertising', 'featured']:
            instance.property.is_paid = True
            if instance.payment_type == 'featured':
                instance.property.is_featured = True
            instance.property.save()
