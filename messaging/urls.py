from django.urls import path
from .views import (
    ConversationListCreateView, ConversationDetailView,
    ConversationMessagesView, MarkMessagesReadView,
    UnreadMessagesCountView
)

app_name = 'messaging'

urlpatterns = [
    # Conversations
    path('conversations/', ConversationListCreateView.as_view(), name='conversation_list_create'),
    path('conversations/<int:pk>/', ConversationDetailView.as_view(), name='conversation_detail'),
    
    # Messages
    path('conversations/<int:conversation_id>/messages/', ConversationMessagesView.as_view(), name='conversation_messages'),
    path('conversations/<int:conversation_id>/mark-read/', MarkMessagesReadView.as_view(), name='mark_messages_read'),
    
    # Utilities
    path('unread-count/', UnreadMessagesCountView.as_view(), name='unread_messages_count'),
]
