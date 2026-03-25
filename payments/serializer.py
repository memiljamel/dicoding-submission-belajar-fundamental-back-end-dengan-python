from rest_framework import serializers
from rest_framework.reverse import reverse

from payments.models import Payment
from tickets.models import Registration


class PaymentSerializer(serializers.HyperlinkedModelSerializer):
    _links = serializers.SerializerMethodField()
    registration_id = serializers.PrimaryKeyRelatedField(
        queryset=Registration.objects.all(),
        write_only=True,
        source='registration',
    )

    registration = serializers.CharField(source='registration.user.username', read_only=True)

    class Meta:
        model = Payment
        fields = ['id',
                  'registration_id',
                  'payment_method',
                  'payment_status',
                  'amount_paid',
                  'registration',
                  '_links']

    def get__links(self, obj):
        request = self.context.get('request')
        return [
            {
                "rel": "self",
                "href": reverse('registration-list', request=request),
                "action": "POST",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('registration-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "GET",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('registration-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "PUT",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('registration-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "DELETE",
                "types": ["application/json"]
            }
        ]

    def to_representation(self, instance):
        """Convert `payment_status` to display label."""
        ret = super().to_representation(instance)
        ret['payment_status'] = instance.get_payment_status_display()
        return ret
