from django.urls import path
from .views import (
    NotificationListView, mark_notification_read,
    mark_all_notifications_read, unread_notifications_count
)

app_name = 'notifications'

urlpatterns = [
    path('', NotificationListView.as_view(), name='notification_list'),
    path('<int:notification_id>/mark-read/', mark_notification_read, name='mark_notification_read'),
    path('mark-all-read/', mark_all_notifications_read, name='mark_all_notifications_read'),
    path('unread-count/', unread_notifications_count, name='unread_notifications_count'),
]
