from django.urls import path
from .views import WalletBalanceView, DepositView, PaymentView, TransactionHistoryView, UserListView, TransferView

urlpatterns = [
    path('wallet/balance/', WalletBalanceView.as_view(), name='wallet-balance'),
    path('deposit/', DepositView.as_view(), name='deposit'),
    path('pay/', PaymentView.as_view(), name='pay'),
    path('transfer/', TransferView.as_view(), name='transfer'),
    path('users/', UserListView.as_view(), name='user-list'),
    path('transactions/', TransactionHistoryView.as_view(), name='transaction-history'),
]
