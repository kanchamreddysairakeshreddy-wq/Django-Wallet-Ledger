import time
import logging

logger = logging.getLogger(__name__)

try:
    from celery import shared_task
except ImportError:
    def shared_task(func):
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        return wrapper

@shared_task
def send_email_notification(user_id, subject, message):
    logger.info(f"Sending email to user {user_id}: {subject}")
    time.sleep(0.5) 
    logger.info("Email sent.")

@shared_task
def send_sms_notification(phone_number, message):
    logger.info(f"Sending SMS to {phone_number}: {message}")
    time.sleep(0.3)
    logger.info("SMS sent.")

@shared_task
def log_analytics_event(event_type, data):
    logger.info(f"Analytics Event: {event_type} - {data}")
    time.sleep(0.1)
