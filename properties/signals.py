from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver
from .models import Property, MediaAsset
from notifications.models import Notification


@receiver(post_save, sender=Property)
def property_status_changed(sender, instance, created, **kwargs):
    """Send notifications when property status changes"""
    if not created:
        # Check if status changed to approved
        if instance.status == Property.Status.APPROVED and instance.is_published:
            Notification.objects.create(
                user=instance.owner,
                type=Notification.Type.PROPERTY_APPROVED,
                message=f"Your property '{instance.title}' has been approved and published!",
                payload={'property_id': instance.id}
            )
        elif instance.status == Property.Status.REJECTED:
            Notification.objects.create(
                user=instance.owner,
                type=Notification.Type.PROPERTY_REJECTED,
                message=f"Your property '{instance.title}' has been rejected. Please review and resubmit.",
                payload={'property_id': instance.id}
            )


@receiver(pre_delete, sender=MediaAsset)
def cleanup_media_asset(sender, instance, **kwargs):
    """Clean up media files when MediaAsset is deleted"""
    # This would integrate with Cloudinary to delete the actual file
    # For now, we'll just log it
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"MediaAsset deleted: {instance.url}")
