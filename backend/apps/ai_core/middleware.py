"""Server-generated correlation only; never log a request body or bearer token."""
import uuid
from .common.execution_audit import correlation_id


class AITraceMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        trace_id = str(uuid.uuid4())
        token = correlation_id.set(trace_id)
        try:
            response = self.get_response(request)
            response['X-Request-ID'] = trace_id
            return response
        finally:
            correlation_id.reset(token)
