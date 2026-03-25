import uuid

from django.db import models

from core.models import User


# Create your models here.
class Event(models.Model):
    id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True, editable=False)
    name = models.CharField(default=255)
    description = models.TextField()
    location = models.CharField(default=100)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(default=100)
    category = models.CharField(default=100)
    quota = models.IntegerField()
    organizer = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'events'
