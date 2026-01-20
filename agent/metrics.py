"""
Prometheus metrics for the Terminology Agent.
"""

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST


# Request metrics
map_requests_total = Counter(
    "map_requests_total",
    "Total number of mapping requests",
    ["concept", "status"],
)

map_errors_total = Counter(
    "map_errors_total",
    "Total number of mapping errors",
    ["error_type"],
)

# UMLS API metrics
umls_api_calls_total = Counter(
    "umls_api_calls_total",
    "Total UMLS API calls",
    ["status"],
)

# Latency metrics
map_latency_seconds = Histogram(
    "map_latency_seconds",
    "Mapping request latency in seconds",
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# Cache metrics
cache_hits_total = Counter(
    "cache_hits_total",
    "Total cache hits",
)

cache_misses_total = Counter(
    "cache_misses_total",
    "Total cache misses",
)

cache_size = Gauge(
    "cache_size",
    "Current cache size",
)

# Database metrics
db_queries_total = Counter(
    "db_queries_total",
    "Total database queries",
    ["status"],
)


def get_metrics() -> bytes:
    """Generate Prometheus metrics output."""
    return generate_latest()


def get_metrics_content_type() -> str:
    """Get the content type for Prometheus metrics."""
    return CONTENT_TYPE_LATEST
