from rest_framework import serializers
from django.db.models import Q
from .models import Conversation, Message
from accounts.serializers import UserProfileSerializer
from properties.serializers import PropertyListSerializer


class MessageSerializer(serializers.ModelSerializer):
    """Serializer for messages"""
    
    sender_name = serializers.CharField(source='sender.get_full_name', read_only=True)
    sender_email = serializers.CharField(source='sender.email', read_only=True)
    is_own_message = serializers.SerializerMethodField()
    
    class Meta:
        model = Message
        fields = [
            'id', 'conversation', 'sender', 'sender_name', 'sender_email',
            'body', 'attachments', 'read_at', 'created_at', 'is_own_message'
        ]
        read_only_fields = ['id', 'sender', 'created_at']
    
    def get_is_own_message(self, obj):
        """Check if message belongs to current user"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.sender == request.user
        return False
    
    def validate_body(self, value):
        """Validate message body"""
        if not value or not value.strip():
            raise serializers.ValidationError("Message body cannot be empty")
        if len(value) > 5000:
            raise serializers.ValidationError("Message body is too long (max 5000 characters)")
        return value.strip()


class ConversationSerializer(serializers.ModelSerializer):
    """Serializer for conversations"""
    
    property_details = PropertyListSerializer(source='property', read_only=True)
    participants_details = UserProfileSerializer(source='participants', many=True, read_only=True)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    other_participant = serializers.SerializerMethodField()
    
    class Meta:
        model = Conversation
        fields = [
            'id', 'property', 'property_details', 'participants', 'participants_details',
            'last_message', 'unread_count', 'other_participant', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_last_message(self, obj):
        """Get the last message in conversation"""
        last_message = obj.messages.order_by('-created_at').first()
        if last_message:
            return {
                'id': last_message.id,
                'body': last_message.body,
                'sender_name': last_message.sender.get_full_name(),
                'created_at': last_message.created_at,
                'read_at': last_message.read_at
            }
        return None
    
    def get_unread_count(self, obj):
        """Get unread message count for current user"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.messages.filter(
                read_at__isnull=True
            ).exclude(sender=request.user).count()
        return 0
    
    def get_other_participant(self, obj):
        """Get the other participant in conversation (not current user)"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            other_participants = obj.participants.exclude(id=request.user.id)
            if other_participants.exists():
                participant = other_participants.first()
                return {
                    'id': participant.id,
                    'name': participant.get_full_name(),
                    'email': participant.email,
                    'role': participant.role
                }
        return None


class ConversationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating conversations"""
    
    property_id = serializers.IntegerField(write_only=True)
    initial_message = serializers.CharField(write_only=True, max_length=5000)
    
    class Meta:
        model = Conversation
        fields = ['property_id', 'initial_message']
    
    def validate_property_id(self, value):
        """Validate property exists and is visible"""
        from properties.models import Property
        try:
            property_obj = Property.objects.get(id=value)
            if not property_obj.is_visible:
                raise serializers.ValidationError("Property is not available for messaging")
            return value
        except Property.DoesNotExist:
            raise serializers.ValidationError("Property not found")
    
    def validate_initial_message(self, value):
        """Validate initial message"""
        if not value or not value.strip():
            raise serializers.ValidationError("Initial message cannot be empty")
        return value.strip()
    
    def create(self, validated_data):
        """Create conversation with initial message"""
        from properties.models import Property
        
        property_id = validated_data['property_id']
        initial_message = validated_data['initial_message']
        user = self.context['request'].user
        
        property_obj = Property.objects.get(id=property_id)
        
        # Check if conversation already exists between these users for this property
        existing_conversation = Conversation.objects.filter(
            property=property_obj,
            participants=user
        ).filter(
            participants=property_obj.owner
        ).first()
        
        if existing_conversation:
            # Add initial message to existing conversation
            Message.objects.create(
                conversation=existing_conversation,
                sender=user,
                body=initial_message
            )
            existing_conversation.updated_at = timezone.now()
            existing_conversation.save()
            return existing_conversation
        
        # Create new conversation
        conversation = Conversation.objects.create(property=property_obj)
        conversation.participants.add(user, property_obj.owner)
        
        # Create initial message
        Message.objects.create(
            conversation=conversation,
            sender=user,
            body=initial_message
        )
        
        return conversation


class MessageCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating messages"""
    
    class Meta:
        model = Message
        fields = ['body', 'attachments']
    
    def validate_body(self, value):
        """Validate message body"""
        if not value or not value.strip():
            raise serializers.ValidationError("Message body cannot be empty")
        if len(value) > 5000:
            raise serializers.ValidationError("Message body is too long (max 5000 characters)")
        return value.strip()
    
    def create(self, validated_data):
        """Create message in conversation"""
        conversation = self.context['conversation']
        sender = self.context['request'].user
        
        # Verify user is participant in conversation
        if not conversation.participants.filter(id=sender.id).exists():
            raise serializers.ValidationError("You are not a participant in this conversation")
        
        message = Message.objects.create(
            conversation=conversation,
            sender=sender,
            **validated_data
        )
        
        # Update conversation timestamp
        from django.utils import timezone
        conversation.updated_at = timezone.now()
        conversation.save()
        
        return message
