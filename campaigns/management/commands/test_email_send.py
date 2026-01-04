# campaigns/management/commands/test_email_send.py
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings


class Command(BaseCommand):
    help = 'Test email configuration by sending a test email'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'recipient',
            type=str,
            help='Email address to send test email to'
        )
    
    def handle(self, *args, **options):
        recipient = options['recipient']
        
        self.stdout.write(f'Sending test email to {recipient}...')
        
        try:
            send_mail(
                subject='Test Email from Bank Marketing System',
                message='This is a test email to verify your email configuration is working correctly.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=False,
            )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'✓ Test email sent successfully to {recipient}'
                )
            )
            self.stdout.write('\nEmail configuration is working correctly!')
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(
                    f'✗ Failed to send test email: {str(e)}'
                )
            )
            self.stdout.write('\nPlease check your email settings in settings.py:')
            self.stdout.write('  - EMAIL_HOST')
            self.stdout.write('  - EMAIL_PORT')
            self.stdout.write('  - EMAIL_HOST_USER')
            self.stdout.write('  - EMAIL_HOST_PASSWORD')
            self.stdout.write('  - DEFAULT_FROM_EMAIL')