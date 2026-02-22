import os
import django
import sys
import uuid
import json
from django.test import Client
from django.contrib.auth.models import User

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'wallet_project.settings')
django.setup()

from payments.models import Wallet

class WalletCLI:
    def __init__(self):
        self.client = Client()
        self.current_user = None
        self._bootstrap()

    def _bootstrap(self):
        # Initial data setup
        users = ['alice', 'bob', 'charlie']
        for username in users:
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password('password')
                user.save()
                Wallet.objects.create(user=user)
                self.login(username)
                self.deposit(1000)

    def login(self, username):
        try:
            user = User.objects.get(username=username)
            self.client.force_login(user)
            self.current_user = user
            return True
        except User.DoesNotExist:
            return False

    def deposit(self, amount):
        response = self.client.post('/api/deposit/', 
            {'amount': amount, 'reference_id': 'CLI_DEP', 'idempotency_key': str(uuid.uuid4())},
            content_type='application/json'
        )
        return response.status_code == 200

    def get_balance(self):
        response = self.client.get('/api/wallet/balance/')
        if response.status_code == 200:
            data = response.json()
            print(f"\n[Balance] {data['balance']} {data['currency']}")
        else:
            print("Error: Could not fetch balance")

    def list_users(self):
        response = self.client.get('/api/users/')
        if response.status_code == 200:
            users = response.json()
            print("\nAvailable Users:")
            for u in users:
                print(f"- {u['username']}")
        else:
            print("Error: Could not fetch users")

    def send_money(self):
        recipient = input("Recipient username: ")
        try:
            amount = float(input("Amount: "))
        except ValueError:
            print("Invalid amount")
            return

        response = self.client.post('/api/transfer/', 
            {
                'recipient': recipient, 
                'amount': amount, 
                'idempotency_key': str(uuid.uuid4())
            },
            content_type='application/json'
        )
        
        if response.status_code == 200:
            print(f"Success. ID: {response.json().get('txn_id')}")
        else:
            print(f"Failed: {response.json().get('error', 'Unknown error')}")

    def auth_loop(self):
        print("\n--- Wallet Auth ---")
        users = User.objects.all()
        for u in users:
            print(f"[{u.id}] {u.username}")

        while True:
            val = input("\nEnter Username/ID (or 'q'): ")
            if val.lower() == 'q':
                sys.exit()
            
            user = None
            if val.isdigit():
                user = User.objects.filter(id=int(val)).first()
            else:
                user = User.objects.filter(username=val).first()

            if user and self.login(user.username):
                print(f"Logged in as {user.username}")
                return
            else:
                print("Auth failed.")

    def run(self):
        print("Wallet CLI v1.0")
        while True:
            if not self.current_user:
                self.auth_loop()

            print(f"\nDashboard: {self.current_user.username}")
            print("1. Balance\n2. Users\n3. Transfer\n4. History\n5. Logout\n6. Exit")
            
            choice = input("> ")
            if choice == '1': self.get_balance()
            elif choice == '2': self.list_users()
            elif choice == '3': self.send_money()
            elif choice == '4': self.view_history()
            elif choice == '5':
                self.current_user = None
                print("Logged out.")
            elif choice == '6': sys.exit()
            else: print("Invalid choice")

    def view_history(self):
        response = self.client.get('/api/transactions/')
        if response.status_code == 200:
            data = response.json()
            results = data.get('results', data)
            print("\nTransaction History:")
            if not results:
                print("None found.")
            for t in results:
                cp = t.get('counterparty')
                name = cp.get('username') if cp else 'Self'
                
                prefix = "[D]" if t['type'] == 'DEPOSIT' else "[-]" if t['type'] == 'TRANSFER_OUT' else "[+]"
                print(f"{prefix} {t['amount']} | {t['type']} | {name} | {t['status']}")
        else:
            print("Error: Could not retrieve history")

if __name__ == "__main__":
    WalletCLI().run()
