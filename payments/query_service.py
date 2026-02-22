from .models import Wallet, Transaction, LedgerEntry
from .payment_service import LedgerService
from django.core.cache import cache
from django.conf import settings

class QueryService:
    @staticmethod
    def get_balance(user):
        cache_key = f"wallet_balance_{user.id}"
        cached_balance = cache.get(cache_key)
        if cached_balance is not None:
            return cached_balance

        balance = LedgerService.get_wallet_balance(user.id)
        cache.set(cache_key, balance, timeout=30)
        return balance

    @staticmethod
    def get_transactions(user, page=1, page_size=20):
        offset = (page - 1) * page_size
        limit = offset + page_size
        qs = Transaction.objects.filter(wallet__user=user).order_by('-created_at')
        return qs[offset:limit]

    @staticmethod
    def get_user_profile(user_id):
        cache_key = f"user_profile_{user_id}"
        data = cache.get(cache_key)
        if not data:
             data = {"user_id": user_id, "kyc_status": "VERIFIED"} 
             cache.set(cache_key, data, timeout=300)
        return data
