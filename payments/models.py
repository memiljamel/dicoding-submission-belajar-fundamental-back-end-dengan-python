import uuid

from django.db import models

from tickets.models import Registration


# Create your models here.
class Payment(models.Model):
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    id = models.UUIDField(default=uuid.uuid4, primary_key=True, unique=True, editable=False)
    registration = models.ForeignKey(Registration, on_delete=models.CASCADE)
    payment_method = models.CharField(max_length=255)
    payment_status = models.CharField(max_length=100, choices=PAYMENT_STATUS, default='pending')
    amount_paid = models.IntegerField()

    def __str__(self):
        return f"{self.payment_method} {self.payment_status}"

    class Meta:
        db_table = 'payments'
