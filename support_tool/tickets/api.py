"""JSON API for tickets. HTTP only — logic lives in tickets/services.py."""

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from orders.api import CustomerSerializer
from tickets import services


class LatestOrderSerializer(serializers.Serializer):
    order_id = serializers.CharField()
    status = serializers.CharField()


class OpenTicketSerializer(serializers.Serializer):
    ticket_id = serializers.CharField(source="ticket.ticket_id")
    customer = CustomerSerializer(source="ticket.customer")
    channel = serializers.CharField(source="ticket.channel")
    created_at = serializers.DateTimeField(source="ticket.created_at")
    message = serializers.CharField(source="ticket.message")
    latest_order = LatestOrderSerializer(allow_null=True)
    template = serializers.CharField(source="template_key")
    suggested_reply = serializers.CharField()
    flags = serializers.ListField(child=serializers.CharField())


class RepeatCustomerSerializer(serializers.Serializer):
    customer = CustomerSerializer()
    open_tickets = serializers.IntegerField()
    ticket_ids = serializers.ListField(child=serializers.CharField())


class PolishResponseSerializer(serializers.Serializer):
    polished_reply = serializers.CharField(source="text")
    used_ai = serializers.BooleanField()
    note = serializers.CharField()
    model = serializers.CharField(allow_null=True)
    input_tokens = serializers.IntegerField()
    output_tokens = serializers.IntegerField()


class ReplyRequestSerializer(serializers.Serializer):
    final_text = serializers.CharField(max_length=2000, trim_whitespace=True)
    used_ai = serializers.BooleanField(default=False)


def _not_found(ticket_id: str) -> Response:
    return Response({"detail": f"No open ticket {ticket_id}."}, status=404)


class OpenTicketsView(APIView):
    @extend_schema(responses=OpenTicketSerializer(many=True))
    def get(self, request):
        return Response(OpenTicketSerializer(services.open_ticket_views(), many=True).data)


class RepeatCustomersView(APIView):
    @extend_schema(responses=RepeatCustomerSerializer(many=True))
    def get(self, request):
        return Response(RepeatCustomerSerializer(services.repeat_customers(), many=True).data)


class PolishView(APIView):
    @extend_schema(request=None, responses=PolishResponseSerializer)
    def post(self, request, ticket_id: str):
        view = services.get_open_ticket_view(ticket_id)
        if view is None:
            return _not_found(ticket_id)
        return Response(PolishResponseSerializer(services.polish_reply(view)).data)


class ReplyView(APIView):
    @extend_schema(request=ReplyRequestSerializer, responses={201: None})
    def post(self, request, ticket_id: str):
        view = services.get_open_ticket_view(ticket_id)
        if view is None:
            return _not_found(ticket_id)
        body = ReplyRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        reply = services.send_reply(view, body.validated_data["final_text"],
                                    body.validated_data["used_ai"])
        return Response({"reply_id": reply.id, "ticket_id": ticket_id, "status": "replied"},
                        status=201)
