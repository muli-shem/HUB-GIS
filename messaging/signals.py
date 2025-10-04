from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Message
from .consumers import send_notification_to_user


@receiver(post_save, sender=Message)
def message_created(sender, instance, created, **kwargs):
    """Send real-time notification when message is created"""
    if created:
        # Send notification to other participants
        conversation = instance.conversation
        other_participants = conversation.participants.exclude(id=instance.sender.id)
        
        for participant in other_participants:
            notification_data = {
                'id': f'msg_{instance.id}',
                'type': 'message',
                'title': 'New Message',
                'message': f'New message from {instance.sender.get_full_name()}',
                'conversation_id': conversation.id,
                'property_title': conversation.property.title,
                'created_at': instance.created_at.isoformat()
            }
            
            send_notification_to_user(participant.id, notification_data)
