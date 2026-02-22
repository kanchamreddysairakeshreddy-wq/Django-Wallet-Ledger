t# Digital Wallet System

A robust, ledger-based digital wallet system built with Django and PostgreSQL. This project implements a double-entry accounting system to ensure financial integrity and data auditability.

## Features

- **Ledger-Based Accounting**: Every transaction is recorded using double-entry principles (Debit/Credit).
- **Concurrency Safety**: Row-level locking (`select_for_update`) prevents race conditions and double-spending.
- **Idempotency**: Prevents duplicate transactions caused by network retries or accidental double-clicks.
- **Wallet Operations**: Supports Deposits, Payments, and Peer-to-Peer Transfers.
- **Caching**: Optimized balance retrieval using Redis/Cache layer with smart TTL.
- **CLI Interface**: Interactive command-line tool for managing wallets and transactions.

## Tech Stack

- **Backend**: Python 3.x, Django 6.x
- **API**: Django REST Framework (DRF)
- **Database**: PostgreSQL (for ACID compliance)
- **Task Queue**: Celery (Mocked for easy setup)
- **Security**: Environment-based configuration, Throttling, and Row Locking.

## Getting Started

### Prerequisites

- Python 3.10+
- PostgreSQL
- Virtual Environment (recommended)

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/wallet-project.git
   cd wallet-project
   ```

2. **Setup Environment**:
   Create a `.env` file in the root directory:
   ```env
   DEBUG=True
   SECRET_KEY=your-secret-key
   DB_NAME=wallet_db
   DB_USER=postgres
   DB_PASSWORD=your-password
   DB_HOST=localhost
   DB_PORT=5432
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize Database**:
   ```bash
   python manage.py migrate
   ```

5. **Run the CLI**:
   ```bash
   python run_wallet_cli.py
   ```

## Architecture

The system uses a **Service Layer** pattern to separate business logic from API views:
- `LedgerService`: Handles low-level accounting entries.
- `PaymentService`: Orchestrates financial transactions, ensuring atomicity.
- `QueryService`: Managed data retrieval with caching strategies.

## Safety & Integrity

The core of the system is designed for fintech-grade reliability:
- **Atomicity**: All multi-step transactions are wrapped in `transaction.atomic`.
- **Idempotency**: Requests include a unique key to ensure they are processed exactly once.
- **Ledger Integrity**: Balances are derived from the ledger rather than just stored on the User object, making the system auditable.
