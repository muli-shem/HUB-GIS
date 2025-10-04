from django.urls import path
from .views import (
    StripeCheckoutView, PayPalCreateOrderView, MPesaSTKPushView,
    WalletPaymentView, WalletView, WalletTransactionsView,
    StripeWebhookView, PayPalWebhookView, MPesaWebhookView
)

app_name = 'payments'

urlpatterns = [
    # Payment creation endpoints
    path('stripe/checkout/', StripeCheckoutView.as_view(), name='stripe_checkout'),
    path('paypal/create-order/', PayPalCreateOrderView.as_view(), name='paypal_create_order'),
    path('mpesa/stk-push/', MPesaSTKPushView.as_view(), name='mpesa_stk_push'),
    path('wallet/pay/', WalletPaymentView.as_view(), name='wallet_payment'),
    
    # Wallet management
    path('wallet/', WalletView.as_view(), name='wallet_detail'),
    path('wallet/transactions/', WalletTransactionsView.as_view(), name='wallet_transactions'),
    
    # Webhook endpoints
    path('webhooks/stripe/', StripeWebhookView.as_view(), name='stripe_webhook'),
    path('webhooks/paypal/', PayPalWebhookView.as_view(), name='paypal_webhook'),
    path('webhooks/mpesa/', MPesaWebhookView.as_view(), name='mpesa_webhook'),
]
