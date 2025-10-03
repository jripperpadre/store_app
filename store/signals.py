# store/signals.py
from django.db.models.signals import post_save
from django.contrib.auth.models import User
from django.dispatch import receiver
from .models import StaffProfile

@receiver(post_save, sender=User)
def create_staff_profile(sender, instance, created, **kwargs):
    """
    Automatically create a StaffProfile when a new User is created.
    """
    if created:
        StaffProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_staff_profile(sender, instance, **kwargs):
    """
    Ensure StaffProfile is always saved when User is saved.
    """
    if hasattr(instance, 'staffprofile'):
        instance.staffprofile.save()
