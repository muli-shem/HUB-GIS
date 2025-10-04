from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q, Prefetch
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import Conversation, Message
from .serializers import (
    ConversationSerializer, ConversationCreateSerializer,
    MessageSerializer, MessageCreateSerializer
)
from notifications.models import Notification


class ConversationListCreateView(generics.ListCreateAPIView):
    """List conversations and create new ones"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ConversationCreateSerializer
        return ConversationSerializer
    
    def get_queryset(self):
        """Get conversations for current user"""
        return Conversation.objects.filter(
            participants=self.request.user
        ).select_related('property').prefetch_related(
            'participants',
            Prefetch('messages', queryset=Message.objects.order_by('-created_at')[:1])
        ).order_by('-updated_at')
    
    @extend_schema(
        summary="List user conversations",
        description="Get paginated list of conversations for current user",
        responses={200: ConversationSerializer(many=True)}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @extend_schema(
        summary="Create conversation",
        description="Start a new conversation about a property",
        request=ConversationCreateSerializer,
        responses={201: ConversationSerializer}
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conversation = serializer.save()
        
        # Send notification to property owner
        property_obj = conversation.property
        if property_obj.owner != request.user:
            Notification.objects.create(
                user=property_obj.owner,
                type=Notification.Type.MESSAGE_RECEIVED,
                message=f"New message about your property '{property_obj.title}'",
                payload={
                    'conversation_id': conversation.id,
                    'property_id': property_obj.id,
                    'sender_name': request.user.get_full_name()
                }
            )
        
        return Response(
            ConversationSerializer(conversation, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )


class ConversationDetailView(generics.RetrieveAPIView):
    """Get conversation details"""
    
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get conversations for current user"""
        return Conversation.objects.filter(
            participants=self.request.user
        ).select_related('property').prefetch_related('participants')
    
    @extend_schema(
        summary="Get conversation details",
        description="Retrieve detailed information about a conversation",
        responses={200: ConversationSerializer}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class ConversationMessagesView(generics.ListCreateAPIView):
    """List messages in conversation and send new messages"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return MessageCreateSerializer
        return MessageSerializer
    
    def get_queryset(self):
        """Get messages for conversation"""
        conversation_id = self.kwargs['conversation_id']
        
        # Verify user is participant
        try:
            conversation = Conversation.objects.get(
                id=conversation_id,
                participants=self.request.user
            )
            return Message.objects.filter(
                conversation=conversation
            ).select_related('sender').order_by('created_at')
        except Conversation.DoesNotExist:
            return Message.objects.none()
    
    def get_serializer_context(self):
        """Add conversation to serializer context"""
        context = super().get_serializer_context()
        conversation_id = self.kwargs['conversation_id']
        try:
            conversation = Conversation.objects.get(
                id=conversation_id,
                participants=self.request.user
            )
            context['conversation'] = conversation
        except Conversation.DoesNotExist:
            pass
        return context
    
    @extend_schema(
        summary="List conversation messages",
        description="Get paginated list of messages in a conversation",
        responses={200: MessageSerializer(many=True)}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @extend_schema(
        summary="Send message",
        description="Send a new message in the conversation",
        request=MessageCreateSerializer,
        responses={201: MessageSerializer}
    )
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        
        if response.status_code == status.HTTP_201_CREATED:
            # Send real-time notification via WebSocket
            conversation_id = self.kwargs['conversation_id']
            message_data = response.data
            
            # Import here to avoid circular imports
            from .consumers import send_message_to_conversation
            send_message_to_conversation(conversation_id, message_data, request.user.id)
            
            # Send notification to other participants
            conversation = self.get_serializer_context()['conversation']
            other_participants = conversation.participants.exclude(id=request.user.id)
            
            for participant in other_participants:
                Notification.objects.create(
                    user=participant,
                    type=Notification.Type.MESSAGE_RECEIVED,
                    message=f"New message from {request.user.get_full_name()}",
                    payload={
                        'conversation_id': conversation.id,
                        'message_id': response.data['id'],
                        'sender_name': request.user.get_full_name()
                    }
                )
        
        return response


class MarkMessagesReadView(APIView):
    """Mark messages as read"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        summary="Mark messages as read",
        description="Mark all unread messages in conversation as read",
        responses={200: {"message": "Messages marked as read", "count": "integer"}}
    )
    def post(self, request, conversation_id):
        try:
            conversation = Conversation.objects.get(
                id=conversation_id,
                participants=request.user
            )
            
            # Mark unread messages as read
            unread_messages = Message.objects.filter(
                conversation=conversation,
                read_at__isnull=True
            ).exclude(sender=request.user)
            
            count = unread_messages.count()
            unread_messages.update(read_at=timezone.now())
            
            return Response({
                "message": "Messages marked as read",
                "count": count
            })
            
        except Conversation.DoesNotExist:
            return Response(
                {"error": "Conversation not found"},
                status=status.HTTP_404_NOT_FOUND
            )


class UnreadMessagesCountView(APIView):
    """Get total unread messages count"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        summary="Get unread messages count",
        description="Get total count of unread messages for current user",
        responses={200: {"unread_count": "integer"}}
    )
    def get(self, request):
        unread_count = Message.objects.filter(
            conversation__participants=request.user,
            read_at__isnull=True
        ).exclude(sender=request.user).count()
        
        return Response({"unread_count": unread_count})
