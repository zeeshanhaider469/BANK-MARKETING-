# accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import timedelta
import uuid

class User(AbstractUser):
    """Custom User model with role-based access and 2FA support"""
    
    ROLE_CHOICES = [
        ('marketing_manager', 'Marketing Manager'),
        ('marketing_analyst', 'Marketing Analyst'),
        ('campaign_coordinator', 'Campaign Coordinator'),
        ('it_admin', 'IT Administrator'),
    ]
    
    # Role and Department
    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES,
        default='campaign_coordinator'
    )
    phone = models.CharField(max_length=15, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    profile_picture = models.ImageField(
        upload_to='profiles/',
        blank=True,
        null=True
    )
    
    # 2FA and Verification fields
    two_factor_enabled = models.BooleanField(default=False)
    otp_code = models.CharField(max_length=6, blank=True, null=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)
    
    email_verification_token = models.UUIDField(default=uuid.uuid4, editable=False)
    email_verification_sent_at = models.DateTimeField(null=True, blank=True)
    email_verified = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Fix the reverse accessor clash
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='custom_user_set',
        blank=True,
        help_text='The groups this user belongs to.',
        verbose_name='groups',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='custom_user_set',
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='user permissions',
    )
    
    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"
    
    class Meta:
        ordering = ['-created_at']
    
    def generate_otp(self):
        """Generate and save OTP"""
        from utils.email_utils import generate_otp
        self.otp_code = generate_otp()
        self.otp_created_at = timezone.now()
        self.save(update_fields=['otp_code', 'otp_created_at'])
        return self.otp_code
    
    def verify_otp(self, otp):
        """Verify OTP code"""
        if not self.otp_code or not self.otp_created_at:
            return False
        
        # Check if OTP has expired (10 minutes)
        expiry_time = self.otp_created_at + timedelta(minutes=10)
        if timezone.now() > expiry_time:
            return False
        
        return self.otp_code == otp
    
    def clear_otp(self):
        """Clear OTP after verification"""
        self.otp_code = None
        self.otp_created_at = None
        self.save(update_fields=['otp_code', 'otp_created_at'])
    
    def send_verification_email(self):
        """Send email verification link"""
        from utils.email_utils import send_verification_email
        self.email_verification_token = uuid.uuid4()
        self.email_verification_sent_at = timezone.now()
        self.save(update_fields=['email_verification_token', 'email_verification_sent_at'])
        send_verification_email(self.email, str(self.email_verification_token), self.first_name)