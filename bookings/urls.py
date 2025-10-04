from django.urls import path
from . import views

app_name = 'bookings'

urlpatterns = [
    # Booking URLs
    path('bookings/', views.BookingListCreateView.as_view(), name='booking-list-create'),
    path('bookings/<int:pk>/', views.BookingDetailView.as_view(), name='booking-detail'),
    path('bookings/<int:booking_id>/confirm/', views.confirm_booking, name='confirm-booking'),
    path('bookings/<int:booking_id>/decline/', views.decline_booking, name='decline-booking'),
    
    # Contract URLs
    path('contracts/', views.ContractListCreateView.as_view(), name='contract-list-create'),
    path('contracts/<int:pk>/', views.ContractDetailView.as_view(), name='contract-detail'),
    path('contracts/<int:contract_id>/activate/', views.activate_contract, name='activate-contract'),
    
    # Commission URLs
    path('commissions/', views.CommissionListCreateView.as_view(), name='commission-list-create'),
    path('commissions/<int:pk>/', views.CommissionDetailView.as_view(), name='commission-detail'),
    path('commissions/<int:commission_id>/mark-paid/', views.mark_commission_paid, name='mark-commission-paid'),
]
