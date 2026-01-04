# utils/email_utils.py
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
import random
import string

def generate_otp(length=6):
    """Generate a random OTP"""
    return ''.join(random.choices(string.digits, k=length))

def send_otp_email(user_email, otp, purpose='login'):
    """Send OTP via email"""
    subject = f'Your Verification Code - {purpose.title()}'
    
    context = {
        'otp': otp,
        'purpose': purpose,
        'validity': '10 minutes'
    }
    
    html_message = render_to_string('emails/otp_email.html', context)
    plain_message = strip_tags(html_message)
    
    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user_email],
        html_message=html_message,
        fail_silently=False,
    )

def send_verification_email(user_email, verification_token, user_name):
    """Send email verification link"""
    verification_url = f"{settings.SITE_URL}/verify-email/{verification_token}/"
    
    subject = 'Verify Your Email Address'
    
    context = {
        'user_name': user_name,
        'verification_url': verification_url,
    }
    
    html_message = render_to_string('emails/verification_email.html', context)
    plain_message = strip_tags(html_message)
    
    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user_email],
        html_message=html_message,
        fail_silently=False,
    )