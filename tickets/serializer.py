from rest_framework import serializers
from rest_framework.reverse import reverse

from core.models import User
from events.models import Event
from tickets.models import Ticket, Registration


class TicketSerializer(serializers.HyperlinkedModelSerializer):
    _links = serializers.SerializerMethodField()
    event_id = serializers.PrimaryKeyRelatedField(
        queryset=Event.objects.all(),
        write_only=True,
        source='event',
    )

    event = serializers.CharField(source='event.name', read_only=True)

    class Meta:
        model = Ticket
        fields = ['id',
                  'event_id',
                  'name',
                  'price',
                  'sales_start',
                  'sales_end',
                  'quota',
                  'event',
                  '_links']

    def get__links(self, obj):
        request = self.context.get('request')
        return [
            {
                "rel": "self",
                "href": reverse('ticket-list', request=request),
                "action": "POST",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('ticket-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "GET",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('ticket-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "PUT",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('ticket-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "DELETE",
                "types": ["application/json"]
            }
        ]


class RegistrationSerializer(serializers.HyperlinkedModelSerializer):
    _links = serializers.SerializerMethodField()
    ticket_id = serializers.PrimaryKeyRelatedField(
        queryset=Ticket.objects.all(),
        write_only=True,
        source='ticket'
    )
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        write_only=True,
        source='user'
    )

    ticket = serializers.CharField(source='ticket.name', read_only=True)
    user = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Registration
        fields = ['id',
                  'ticket_id',
                  'user_id',
                  'ticket',
                  'user',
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
