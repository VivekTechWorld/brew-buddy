"""JSON API for orders. HTTP only — logic lives in orders/services.py."""

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from core.clock import as_of
from orders import services
from orders.models import Customer, Order


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["phone", "name"]


class OrderSerializer(serializers.ModelSerializer):
    stuck = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["order_id", "status", "created_at", "shipped_at", "delivered_at", "courier",
                  "awb", "pincode", "items", "total", "stuck"]

    def get_stuck(self, order: Order) -> bool:
        return services.is_stuck(order, self.context["as_of"])


class SearchResponseSerializer(serializers.Serializer):
    match_type = serializers.CharField()
    customer = CustomerSerializer()
    orders = OrderSerializer(many=True)


class StuckOrderSerializer(OrderSerializer):
    customer = CustomerSerializer()

    class Meta(OrderSerializer.Meta):
        fields = OrderSerializer.Meta.fields + ["customer"]


class SearchView(APIView):
    @extend_schema(
        parameters=[OpenApiParameter("q", str, required=True,
                                     description="Phone (10 digits), order ID (DB10231) or AWB (DL883201)")],
        responses=SearchResponseSerializer,
    )
    def get(self, request):
        query = request.query_params.get("q", "")
        try:
            result = services.search(query)
        except services.InvalidQuery as e:
            return Response({"detail": str(e)}, status=400)
        if result is None:
            return Response({"detail": "No customer or order found."}, status=404)
        return Response(SearchResponseSerializer(
            {"match_type": result.match_type, "customer": result.customer,
             "orders": result.orders}, context={"as_of": as_of()}).data)


class StuckShipmentsView(APIView):
    @extend_schema(responses=StuckOrderSerializer(many=True))
    def get(self, request):
        return Response(StuckOrderSerializer(services.stuck_shipments(), many=True,
                                             context={"as_of": as_of()}).data)
