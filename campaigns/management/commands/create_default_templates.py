# campaigns/management/commands/create_default_templates.py
from django.core.management.base import BaseCommand
from campaigns.services.email_service import EmailTemplateService


class Command(BaseCommand):
    help = 'Create default email templates for campaigns'
    
    def handle(self, *args, **options):
        self.stdout.write('Creating default email templates...')
        
        try:
            created_count = EmailTemplateService.create_default_templates()
            
            if created_count > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Successfully created {created_count} email template(s)'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        'All templates already exist. No new templates created.'
                    )
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Error creating templates: {str(e)}')
            )
