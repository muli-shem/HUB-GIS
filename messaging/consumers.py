import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from .models import Conversation, Message

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time messaging"""
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope["user"]
        
        if not self.user.is_authenticated:
            await self.close()
            return
        
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        self.conversation_group_name = f'chat_{self.conversation_id}'
        
        # Verify user is participant in conversation
        is_participant = await self.check_conversation_participant()
        if not is_participant:
            await self.close()
            return
        
        # Join conversation group
        await self.channel_layer.group_add(
            self.conversation_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send user online status
        await self.channel_layer.group_send(
            self.conversation_group_name,
            {
                'type': 'user_status',
                'user_id': self.user.id,
                'status': 'online'
            }
        )
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'conversation_group_name'):
            # Send user offline status
            await self.channel_layer.group_send(
                self.conversation_group_name,
                {
                    'type': 'user_status',
                    'user_id': self.user.id,
                    'status': 'offline'
                }
            )
            
            # Leave conversation group
            await self.channel_layer.group_discard(
                self.conversation_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            text_data_json = json.loads(text_data)
            message_type = text_data_json.get('type')
            
            if message_type == 'chat_message':
                message_body = text_data_json.get('message', '').strip()
                
                if message_body:
                    # Save message to database
                    message = await self.save_message(message_body)
                    
                    if message:
                        # Send message to conversation group
                        await self.channel_layer.group_send(
                            self.conversation_group_name,
                            {
                                'type': 'chat_message',
                                'message': {
                                    'id': message.id,
                                    'body': message.body,
                                    'sender_id': message.sender.id,
                                    'sender_name': message.sender.get_full_name(),
                                    'created_at': message.created_at.isoformat(),
                                    'attachments': message.attachments
                                }
                            }
                        )
            
            elif message_type == 'typing':
                # Handle typing indicators
                is_typing = text_data_json.get('is_typing', False)
                await self.channel_layer.group_send(
                    self.conversation_group_name,
                    {
                        'type': 'typing_status',
                        'user_id': self.user.id,
                        'user_name': self.user.get_full_name(),
                        'is_typing': is_typing
                    }
                )
            
            elif message_type == 'mark_read':
                # Mark messages as read
                await self.mark_messages_read()
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'error': 'Invalid JSON format'
            }))
        except Exception as e:
            await self.send(text_data=json.dumps({
                'error': f'Error processing message: {str(e)}'
            }))
    
    async def chat_message(self, event):
        """Send chat message to WebSocket"""
        message = event['message']
        
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': message
        }))
    
    async def typing_status(self, event):
        """Send typing status to WebSocket"""
        # Don't send typing status to the sender
        if event['user_id'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'typing_status',
                'user_id': event['user_id'],
                'user_name': event['user_name'],
                'is_typing': event['is_typing']
            }))
    
    async def user_status(self, event):
        """Send user online/offline status to WebSocket"""
        # Don't send status to the user themselves
        if event['user_id'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'user_status',
                'user_id': event['user_id'],
                'status': event['status']
            }))
    
    @database_sync_to_async
    def check_conversation_participant(self):
        """Check if user is participant in conversation"""
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            return conversation.participants.filter(id=self.user.id).exists()
        except Conversation.DoesNotExist:
            return False
    
    @database_sync_to_async
    def save_message(self, message_body):
        """Save message to database"""
        try:
            conversation = Conversation.objects.get(
                id=self.conversation_id,
                participants=self.user
            )
            
            message = Message.objects.create(
                conversation=conversation,
                sender=self.user,
                body=message_body
            )
            
            # Update conversation timestamp
            from django.utils import timezone
            conversation.updated_at = timezone.now()
            conversation.save()
            
            return message
            
        except Conversation.DoesNotExist:
            return None
    
    @database_sync_to_async
    def mark_messages_read(self):
        """Mark unread messages as read"""
        try:
            conversation = Conversation.objects.get(
                id=self.conversation_id,
                participants=self.user
            )
            
            from django.utils import timezone
            Message.objects.filter(
                conversation=conversation,
                read_at__isnull=True
            ).exclude(sender=self.user).update(read_at=timezone.now())
            
        except Conversation.DoesNotExist:
            pass


class NotificationConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time notifications"""
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope["user"]
        
        if not self.user.is_authenticated:
            await self.close()
            return
        
        self.user_group_name = f'user_{self.user.id}'
        
        # Join user notification group
        await self.channel_layer.group_add(
            self.user_group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'user_group_name'):
            # Leave user notification group
            await self.channel_layer.group_discard(
                self.user_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            text_data_json = json.loads(text_data)
            message_type = text_data_json.get('type')
            
            if message_type == 'mark_notification_read':
                notification_id = text_data_json.get('notification_id')
                if notification_id:
                    await self.mark_notification_read(notification_id)
                    
        except json.JSONDecodeError:
            pass
    
    async def notification(self, event):
        """Send notification to WebSocket"""
        notification = event['notification']
        
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'notification': notification
        }))
    
    @database_sync_to_async
    def mark_notification_read(self, notification_id):
        """Mark notification as read"""
        try:
            from notifications.models import Notification
            Notification.objects.filter(
                id=notification_id,
                user=self.user
            ).update(is_read=True)
        except:
            pass


# Utility functions for sending messages from views
def send_message_to_conversation(conversation_id, message_data, sender_id):
    """Send message to conversation group"""
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    
    channel_layer = get_channel_layer()
    conversation_group_name = f'chat_{conversation_id}'
    
    async_to_sync(channel_layer.group_send)(
        conversation_group_name,
        {
            'type': 'chat_message',
            'message': message_data
        }
    )


def send_notification_to_user(user_id, notification_data):
    """Send notification to user"""
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    
    channel_layer = get_channel_layer()
    user_group_name = f'user_{user_id}'
    
    async_to_sync(channel_layer.group_send)(
        user_group_name,
        {
            'type': 'notification',
            'notification': notification_data
        }
    )
