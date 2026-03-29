from rest_framework import serializers
from rest_framework.reverse import reverse

from core.models import User
from events.models import Event, EventPoster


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


class EventPosterSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventPoster
        fields = ['id', 'event', 'image']

    def validate_image(self, value):
        max_size = 500 * 1024  # 500KB
        if value.size > max_size:
            raise serializers.ValidationError(
                f"Image size cannot exceed 500KB. Current size: {value.size / 1024:.1f}KB"
            )

        allowed_types = ['image/apng',
                         'image/avif',
                         'image/gif',
                         'image/jpeg',
                         'image/png',
                         'image/svg+xml',
                         'image/webp']
        if value.content_type not in allowed_types:
            raise serializers.ValidationError(
                f"Invalid image type. Allowed types: {', '.join(allowed_types)}"
            )

        return value
