from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail


@shared_task
def send_ticket_email(user_email, username, registration_id):
    subject = f"Ticket Booking Confirmation #{registration_id}"
    message = f"""Hi {username},
    
    Your ticket has been successfully booked. Thank you for your order!
    
        Registration ID : #{registration_id}
        Status          : Confirmed
    
    Please keep this email and show it at the entrance on the day of the event.
    
    Thank you,
    DicoEvent Team
    
    This is an automated message. Please do not reply to this email.
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[user_email],
        fail_silently=False,
    )

    return f"Email sent to {user_email}"


@shared_task
def send_reminder_email(user_email, username, event_name, event_time):
    subject = f"Reminder: {event_name} Starts in 2 Hours"
    message = f"""Hi {username},

    This is a reminder that the event you registered for will start in 2 hours.
    
        Event Name  : {event_name}
        Start Time  : {event_time}
    
    Please arrive on time and bring this email as your proof of registration.
    
    Thank you,
    DicoEvent Team
    
    This is an automated message. Please do not reply to this email.
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[user_email],
        fail_silently=False,
    )

    return f"Email sent to {user_email}"
