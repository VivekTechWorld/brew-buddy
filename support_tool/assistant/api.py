"""JSON API for the Brew Buddy chat page. HTTP only — logic lives in assistant/services.py."""

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from assistant import services


class AskRequestSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=services.MAX_QUESTION_CHARS, trim_whitespace=True)


class AskResponseSerializer(serializers.Serializer):
    answer = serializers.CharField()
    route = serializers.CharField(help_text="rule:order-status, cache, llm:small, llm:large or fallback:*")
    model = serializers.CharField(allow_null=True)
    served_model = serializers.CharField(allow_null=True)
    reason = serializers.CharField(allow_blank=True)
    retrieved_ids = serializers.ListField(child=serializers.CharField())
    input_tokens = serializers.IntegerField()
    output_tokens = serializers.IntegerField()
    latency_s = serializers.FloatField()
    cost_inr = serializers.FloatField()
    redacted = serializers.BooleanField(help_text="True if personal data was removed before the AI saw it")


class AskView(APIView):
    @extend_schema(request=AskRequestSerializer, responses=AskResponseSerializer)
    def post(self, request):
        body = AskRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        try:
            return Response(services.ask(body.validated_data["question"]))
        except services.AssistantUnavailable as e:
            return Response({"detail": str(e)}, status=503)
