import json

from django.core.cache import cache
from django.http import Http404
from loguru import logger
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from core.permissions import IsAdminOrSuperUser
from payments.models import Payment
from payments.serializer import PaymentSerializer

CACHE_PAYMENT_LIST = "payment_list"
CACHE_PAYMENT_DETAIL = "payment_detail_{}"


# Create your views here.
class PaymentListCreateView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsAdminOrSuperUser()]

    def get(self, request):
        payments = cache.get(CACHE_PAYMENT_LIST)

        if not payments:
            data = Payment.objects.all().order_by('payment_method')[:10]
            serializer = PaymentSerializer(data, many=True)
            payments_data = json.dumps({'payments': serializer.data})

            cache.set(CACHE_PAYMENT_LIST, payments_data, timeout=60 * 60)

            response = Response(json.loads(payments_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(payments))
        response['X-Data-Source'] = 'cache'
        return response

    def post(self, request):
        serializer = PaymentSerializer(data=request.data)
        if serializer.is_valid():
            payment = serializer.save()

            cache.delete(CACHE_PAYMENT_LIST)
            logger.info(f"Payment {payment.id} created by {request.user.username}")

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PaymentDetailView(APIView):
    authentication_classes = [JWTAuthentication]

    def get_permissions(self):
        if self.request.method != 'GET':
            return [IsAuthenticated(), IsAdminOrSuperUser()]
        return [IsAuthenticated()]

    def get_object(self, pk):
        try:
            payment = Payment.objects.get(pk=pk)
            self.check_object_permissions(self.request, payment)
            return payment
        except Payment.DoesNotExist:
            logger.info(f"Payment with ID {pk} not found")
            raise Http404

    def get(self, request, pk):
        payment = cache.get(CACHE_PAYMENT_DETAIL.format(pk))

        if not payment:
            data = self.get_object(pk)
            serializer = PaymentSerializer(data)
            payment_data = json.dumps(serializer.data)

            cache.set(CACHE_PAYMENT_DETAIL.format(pk), payment_data, timeout=60 * 60)

            response = Response(json.loads(payment_data))
            response['X-Data-Source'] = 'database'
            return response

        response = Response(json.loads(payment))
        response['X-Data-Source'] = 'cache'
        return response

    def put(self, request, pk):
        payment = self.get_object(pk)
        serializer = PaymentSerializer(payment, data=request.data)
        if serializer.is_valid():
            serializer.save()

            cache.delete(CACHE_PAYMENT_LIST)
            cache.delete(CACHE_PAYMENT_DETAIL.format(pk))
            logger.info(f"Payment {payment.id} updated by {request.user.username}")

            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        payment = self.get_object(pk)
        payment.delete()

        cache.delete(CACHE_PAYMENT_LIST)
        cache.delete(CACHE_PAYMENT_DETAIL.format(pk))
        logger.info(f"Payment {payment.id} deleted by {request.user.username}")

        return Response(status=status.HTTP_204_NO_CONTENT)
