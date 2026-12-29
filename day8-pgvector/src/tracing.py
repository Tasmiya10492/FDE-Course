"""OpenTelemetry tracing configuration for the HR Policy Assistant."""

import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor


def configure_tracing() -> None:
    """Configure the application tracer and Jaeger OTLP exporter."""
    enabled = os.getenv("OTEL_ENABLED", "true").strip().lower()

    if enabled not in {"1", "true", "yes", "on"}:
        return

    provider = TracerProvider(resource=Resource.create({SERVICE_NAME: "hr-policy-assistant"}))

    exporter = OTLPSpanExporter(
        endpoint=os.getenv(
            "OTEL_EXPORTER_OTLP_ENDPOINT",
            "http://127.0.0.1:4318/v1/traces",
        )
    )

    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)


tracer = trace.get_tracer("hr-policy-assistant")
