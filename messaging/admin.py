from django.contrib import admin
from .models import Conversation, Message


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    """Conversation admin"""
    
    list_display = ['id', 'property', 'get_participants', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['property__title', 'participants__email']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-updated_at']
    
    def get_participants(self, obj):
        """Get participant names"""
        return ", ".join([p.get_full_name() for p in obj.participants.all()])
    get_participants.short_description = 'Participants'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """Message admin"""
    
    list_display = ['id', 'conversation', 'sender', 'body_preview', 'read_at', 'created_at']
    list_filter = ['read_at', 'created_at']
    search_fields = ['body', 'sender__email', 'conversation__property__title']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    
    def body_preview(self, obj):
        """Show message body preview"""
        return obj.body[:50] + "..." if len(obj.body) > 50 else obj.body
    body_preview.short_description = 'Message Preview'
