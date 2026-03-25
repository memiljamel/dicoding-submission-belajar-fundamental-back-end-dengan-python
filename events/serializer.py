from rest_framework import serializers
from rest_framework.reverse import reverse

from core.models import User
from events.models import Event


class EventSerializer(serializers.HyperlinkedModelSerializer):
    _links = serializers.SerializerMethodField()
    organizer_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        write_only=True,
        source='organizer'
    )

    organizer = serializers.CharField(source='organizer.username', read_only=True)

    class Meta:
        model = Event
        fields = ['id',
                  'name',
                  'description',
                  'location',
                  'start_time',
                  'end_time',
                  'status',
                  'category',
                  'quota',
                  'organizer_id',
                  'organizer',
                  '_links']

    def get__links(self, obj):
        request = self.context.get('request')
        return [
            {
                "rel": "self",
                "href": reverse('event-list', request=request),
                "action": "POST",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('event-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "GET",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('event-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "PUT",
                "types": ["application/json"]
            },
            {
                "rel": "self",
                "href": reverse('event-detail', kwargs={'pk': obj.pk}, request=request),
                "action": "DELETE",
                "types": ["application/json"]
            }
        ]
