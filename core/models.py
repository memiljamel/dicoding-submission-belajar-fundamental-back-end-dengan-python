import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


# Create your models here.
class User(AbstractUser):
    id = models.UUIDField(default=uuid.uuid4, primary_key=True, unique=True, editable=False)
    email = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return self.username

    class Meta:
        db_table = 'users'
