import json
import os
import tempfile

from django.core.cache import cache
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.http import Http404
from loguru import logger
from minio import Minio
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from core.permissions import IsEventOwnerOrAdminOrSuperUser
from events.models import Event
from events.serializer import EventSerializer, EventPosterSerializer


def get_minio_client():
    return Minio(
        endpoint=os.getenv('MINIO_ENDPOINT_URL'),
        access_key=os.getenv('MINIO_ACCESS_KEY'),
        secret_key=os.getenv('MINIO_SECRET_KEY'),
        secure=False
    )


bucket_name = os.getenv('MINIO_BUCKET_NAME')

CACHE_EVENT_LIST = "event_list_{}"
CACHE_EVENT_DETAIL = "event_detail_{}"


# Create your views here.
class EventListCreateView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsEventOwnerOrAdminOrSuperUser()]
        return [IsAuthenticated()]

    def get(self, request):
        page_number = request.query_params.get('page', 1)
        page_size = 10

        events = cache.get(CACHE_EVENT_LIST.format(page_number))

        if not events:
            data = Event.objects.all().order_by('name')
            paginator = Paginator(data, page_size)

            try:
                page_obj = paginator.page(page_number)
            except PageNotAnInteger:
                page_obj = paginator.page(1)
            except EmptyPage:
                page_obj = paginator.page(paginator.num_pages)

            serializer = EventSerializer(page_obj, many=True)
            events_data = json.dumps({
                'events': serializer.data,
                'pagination': {
                    'page': page_obj.number,
                    'pages': paginator.num_pages,
                    'per_page': page_size,
                    'total': paginator.count,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous(),
                }
            })

            cache.set(CACHE_EVENT_LIST.format(page_number), events_data, timeout=60 * 60)

            response = Response(json.loads(events_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(events))
        response['X-Data-Source'] = 'cache'
        return response

    def post(self, request):
        serializer = EventSerializer(data=request.data)
        if serializer.is_valid():
            event = serializer.save()

            cache.delete_pattern(CACHE_EVENT_LIST.format('*'))
            logger.info(f"Event {event.id} created by {request.user.username}")

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class EventDetailView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method != 'GET':
            return [IsAuthenticated(), IsEventOwnerOrAdminOrSuperUser()]
        return [IsAuthenticated()]

    def get_object(self, pk):
        try:
            event = Event.objects.get(pk=pk)
            self.check_object_permissions(self.request, event)
            return event
        except Event.DoesNotExist:
            logger.info(f"Event with ID {pk} not found")
            raise Http404

    def get(self, request, pk):
        event = cache.get(CACHE_EVENT_DETAIL.format(pk))

        if not event:
            event = self.get_object(pk)
            serializer = EventSerializer(event)
            event_data = json.dumps(serializer.data)

            cache.set(CACHE_EVENT_DETAIL.format(pk), event_data, timeout=60 * 60)

            response = Response(json.loads(event_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(event))
        response['X-Data-Source'] = 'cache'
        return response

    def put(self, request, pk):
        event = self.get_object(pk)
        serializer = EventSerializer(event, data=request.data)
        if serializer.is_valid():
            serializer.save()

            cache.delete_pattern(CACHE_EVENT_LIST.format('*'))
            cache.delete(CACHE_EVENT_DETAIL.format(pk))
            logger.info(f"Event {event.id} updated by {request.user.username}")

            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        event = self.get_object(pk)
        event.delete()

        cache.delete_pattern(CACHE_EVENT_LIST.format('*'))
        cache.delete(CACHE_EVENT_DETAIL.format(pk))
        logger.info(f"Event {event.id} deleted by {request.user.username}")

        return Response(status=status.HTTP_204_NO_CONTENT)


CACHE_EVENT_POSTER_LIST = "event_poster_list"


class EventPosterView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsEventOwnerOrAdminOrSuperUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = EventPosterSerializer(data=request.data)
        image = request.data.get('image')

        if serializer.is_valid():
            serializer.save()

            cache.delete(CACHE_EVENT_POSTER_LIST)

            with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                for chunk in image.chunks():
                    temp_file.write(chunk)
                temp_file_path = temp_file.name

            try:
                object_name = f"{serializer.instance.image.name}"
                client = get_minio_client()
                client.fput_object(bucket_name, object_name, temp_file_path, content_type=image.content_type)
                logger.info(f"Event poster {serializer.data['event']} created by {request.user.username}")
            except Exception as e:
                logger.error(f"Upload to Minio failed: {str(e)}")
                return Response(
                    {"error": f"Upload to Minio failed: {str(e)}"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )
            finally:
                os.remove(temp_file_path)

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class EventPosterDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        event = cache.get(CACHE_EVENT_POSTER_LIST)

        if not event:
            data = get_object_or_404(Event, pk=pk)
            images = data.eventposter_set.all()

            client = get_minio_client()

            serialized_images = []
            for image in images:
                presigned_url = client.presigned_get_object(
                    bucket_name,
                    image.image.name,
                    response_headers={"response-content-type": image.content_type}
                )
                serialized_images.append({"id": image.id, "url": presigned_url})

            event_data = json.dumps(serialized_images)

            cache.set(CACHE_EVENT_POSTER_LIST, event_data, timeout=60 * 60)

            response = Response(json.loads(event_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(event))
        response['X-Data-Source'] = 'cache'
        return response
