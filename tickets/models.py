import uuid

from django.db import models

from core.models import User
from events.models import Event


# Create your models here.
class Ticket(models.Model):
    id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    price = models.IntegerField()
    sales_start = models.DateTimeField()
    sales_end = models.DateTimeField()
    quota = models.IntegerField()

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'tickets'


class Registration(models.Model):
    id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True, editable=False)
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.ticket.name} {self.user.username}"

    class Meta:
        db_table = 'registrations'
        unique_together = ('ticket', 'user')
