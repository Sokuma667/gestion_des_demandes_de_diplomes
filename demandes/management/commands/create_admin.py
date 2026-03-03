from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from demandes.models import User

class Command(BaseCommand):
    help = 'Creates the admin user'

    def handle(self, *args, **kwargs):
        User = get_user_model()
        
        if not User.objects.filter(username='Darga').exists():
            admin = User.objects.create_superuser(
                username='Darga',
                password='1234azer',
                is_admin=True
            )
            self.stdout.write(self.style.SUCCESS('Admin user created successfully'))
