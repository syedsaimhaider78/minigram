from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile

User = get_user_model()


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Automatically creates a Profile whenever a new User is saved."""
    if created and not kwargs.get('raw', False):
        Profile.objects.get_or_create(user=instance)
