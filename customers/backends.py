# customers/backends.py - FIXED VERSION
from django.contrib.auth.backends import BaseBackend
from .models import Customer
import logging

logger = logging.getLogger(__name__)


class CustomerAuthBackend(BaseBackend):
    """
    Custom authentication backend for Customer model
    Authenticates using email instead of username
    """
    
    def authenticate(self, request, email=None, password=None, **kwargs):
        """
        Authenticate a customer using email and password
        """
        logger.info(f"Attempting to authenticate customer with email: {email}")
        
        if email is None or password is None:
            logger.warning("Email or password not provided")
            return None
        
        try:
            # Try to get customer by email
            customer = Customer.objects.get(email=email)
            logger.info(f"Customer found: {customer.email}")
            
            # Check if password is correct
            if customer.check_password(password):
                logger.info(f"Password correct for customer: {customer.email}")
                
                # Check if customer is active
                if customer.is_active:
                    logger.info(f"Customer is active: {customer.email}")
                    return customer
                else:
                    logger.warning(f"Customer is inactive: {customer.email}")
                    return None
            else:
                logger.warning(f"Incorrect password for customer: {email}")
                return None
                
        except Customer.DoesNotExist:
            logger.warning(f"Customer does not exist with email: {email}")
            return None
        except Exception as e:
            logger.error(f"Error during authentication: {str(e)}")
            return None
    
    def get_user(self, user_id):
        """
        Get a customer by their ID
        """
        try:
            return Customer.objects.get(pk=user_id)
        except Customer.DoesNotExist:
            return None