import json
from datetime import timedelta

from django.core.cache import cache
from django.http import Http404
from django.utils.timezone import now
from loguru import logger
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from core.permissions import IsAdminOrSuperUser, IsAdminOrOrganizerOrSuperUser
from tickets.models import Ticket, Registration
from tickets.serializer import TicketSerializer, RegistrationSerializer
from tickets.tasks import send_ticket_email, send_reminder_email

CACHE_TICKET_LIST = "ticket_list"
CACHE_TICKET_DETAIL = "ticket_detail_{}"


# Create your views here.
class TicketListCreateView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsAdminOrOrganizerOrSuperUser()]
        return [IsAuthenticated()]

    def get(self, request):
        tickets = cache.get(CACHE_TICKET_LIST)

        if not tickets:
            data = Ticket.objects.all().order_by('name')[:10]
            serializer = TicketSerializer(data, many=True)
            tickets_data = json.dumps({'tickets': serializer.data})

            cache.set(CACHE_TICKET_LIST, tickets_data, timeout=60 * 60)

            response = Response(json.loads(tickets_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(tickets))
        response['X-Data-Source'] = 'cache'
        return response

    def post(self, request):
        serializer = TicketSerializer(data=request.data)
        if serializer.is_valid():
            ticket = serializer.save()

            cache.delete(CACHE_TICKET_LIST)
            logger.info(f"Ticket {ticket.id} created by {request.user.username}")

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TicketDetailView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method != 'GET':
            return [IsAuthenticated(), IsAdminOrSuperUser()]
        return [IsAuthenticated()]

    def get_object(self, pk):
        try:
            ticket = Ticket.objects.get(pk=pk)
            self.check_object_permissions(self.request, ticket)
            return ticket
        except Ticket.DoesNotExist:
            logger.info(f"Ticket with ID {pk} not found")
            raise Http404

    def get(self, request, pk):
        ticket = cache.get(CACHE_TICKET_DETAIL.format(pk))

        if not ticket:
            data = self.get_object(pk)
            serializer = TicketSerializer(data)
            ticket_data = json.dumps(serializer.data)

            cache.set(CACHE_TICKET_DETAIL.format(pk), ticket_data, timeout=60 * 60)

            response = Response(json.loads(ticket_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(ticket))
        response['X-Data-Source'] = 'cache'
        return response

    def put(self, request, pk):
        ticket = self.get_object(pk)
        serializer = TicketSerializer(ticket, data=request.data)
        if serializer.is_valid():
            serializer.save()

            cache.delete(CACHE_TICKET_LIST)
            cache.delete(CACHE_TICKET_DETAIL.format(pk))
            logger.info(f"Ticket {ticket.id} updated by {request.user.username}")

            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        ticket = self.get_object(pk)
        ticket.delete()

        cache.delete(CACHE_TICKET_LIST)
        cache.delete(CACHE_TICKET_DETAIL.format(pk))
        logger.info(f"Ticket {ticket.id} deleted by {request.user.username}")

        return Response(status=status.HTTP_204_NO_CONTENT)


CACHE_REGISTRATION_LIST = "registration_list"
CACHE_REGISTRATION_DETAIL = "registration_detail_{}"


class RegistrationListCreateView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsAdminOrSuperUser()]

    def get(self, request):
        registrations = cache.get(CACHE_REGISTRATION_LIST)

        if not registrations:
            data = Registration.objects.select_related('ticket', 'user').all().order_by('user__username')[:10]
            serializer = RegistrationSerializer(data, many=True)
            registrations_data = json.dumps({'registrations': serializer.data})

            cache.set(CACHE_REGISTRATION_LIST, registrations_data, timeout=60 * 60)

            response = Response(json.loads(registrations_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(registrations))
        response['X-Data-Source'] = 'cache'
        return response

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        if serializer.is_valid():
            registration = serializer.save()

            cache.delete(CACHE_REGISTRATION_LIST)
            logger.info(f"Registration {registration.id} created by {request.user.username}")

            send_ticket_email.delay(
                registration.user.email,
                registration.user.username,
                registration.id,
            )
            logger.info(f"Sending ticket email to {request.user.email} for registration {registration.id}")

            event_time = registration.ticket.event.start_time
            reminder_time = event_time - timedelta(hours=2)
            if reminder_time > now():
                send_reminder_email.apply_async(
                    args=[registration.user.email,
                          registration.user.username,
                          registration.ticket.event.name,
                          str(event_time)],
                    eta=reminder_time,
                )
                logger.info(f"Sending reminder email to {request.user.email} for registration {registration.id}")

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RegistrationDetailView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method != 'GET':
            return [IsAuthenticated(), IsAdminOrSuperUser()]
        return [IsAuthenticated()]

    def get_object(self, pk):
        try:
            registration = Registration.objects.get(pk=pk)
            self.check_object_permissions(self.request, registration)
            return registration
        except Registration.DoesNotExist:
            logger.info(f"Registration with ID {pk} not found")
            raise Http404

    def get(self, request, pk):
        registration = cache.get(CACHE_REGISTRATION_DETAIL.format(pk))

        if not registration:
            data = self.get_object(pk)
            serializer = RegistrationSerializer(data)
            registration_data = json.dumps(serializer.data)

            cache.set(CACHE_REGISTRATION_DETAIL.format(pk), registration_data, timeout=60 * 60)

            response = Response(json.loads(registration_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(registration))
        response['X-Data-Source'] = 'cache'
        return response

    def put(self, request, pk):
        registration = self.get_object(pk)
        serializer = RegistrationSerializer(registration, data=request.data)
        if serializer.is_valid():
            serializer.save()

            cache.delete(CACHE_REGISTRATION_LIST)
            cache.delete(CACHE_REGISTRATION_DETAIL.format(pk))
            logger.info(f"Registration {registration.id} updated by {request.user.username}")

            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        registration = self.get_object(pk)
        registration.delete()

        cache.delete(CACHE_REGISTRATION_LIST)
        cache.delete(CACHE_REGISTRATION_DETAIL.format(pk))
        logger.info(f"Registration {registration.id} deleted by {request.user.username}")

        return Response(status=status.HTTP_204_NO_CONTENT)
