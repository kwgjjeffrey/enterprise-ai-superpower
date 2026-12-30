"""Opt-in trace context for run_sql, with no SQL or results in spans."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit

ENTRY = 'ats.skill.run_sql'
_tracer = None
_registry = None
_trace_api = None


def _attributes(name):
    item = next(entry for entry in _registry['operations'] + _registry['spans'] if entry['id'] == name)
    return {'trace.operation.id': name, 'trace.entry.id': ENTRY,
            'code.file.path': item['source']['path'], 'code.function.name': item['source']['function'],
            'code.revision': os.environ.get('ATS_CODE_REVISION', 'development'),
            'trace.clock.quality': 'uncalibrated'}


@contextmanager
def operation():
    global _tracer, _registry, _trace_api
    endpoint = os.environ.get('ATS_SQL_TRACE_ENDPOINT')
    if not endpoint:
        yield None
        return
    setup_started = time.monotonic_ns()
    target = urlsplit(endpoint)
    if target.scheme != 'http' or target.hostname != '127.0.0.1' or target.username:
        raise ValueError('SQL tracing requires a loopback OTLP collector.')
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    _registry = json.loads((Path(__file__).resolve().parents[1] / 'tracing/registry.json').read_text())
    provider = TracerProvider(resource=Resource.create({'service.name': 'ats-skill'}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint, timeout=3)))
    _trace_api, _tracer = trace, provider.get_tracer('ats.skill.sql')
    setup_ms = (time.monotonic_ns() - setup_started) / 1e6
    try:
        with step(ENTRY) as root:
            yield root
        print(f'Trace ID: {root.get_span_context().trace_id:032x}', file=sys.stderr, flush=True)
    finally:
        flush_started = time.monotonic_ns()
        provider.shutdown()
        _tracer = None
        flush_ms = (time.monotonic_ns() - flush_started) / 1e6
        print(f'Trace setup: {setup_ms:.3f} ms; export flush: {flush_ms:.3f} ms', file=sys.stderr, flush=True)


@contextmanager
def step(name):
    if _tracer is None:
        yield None
        return
    started, epoch = time.monotonic_ns(), time.time_ns()
    span = _tracer.start_span(name, start_time=epoch, attributes=_attributes(name))
    try:
        with _trace_api.use_span(span, end_on_exit=False):
            yield span
    finally:
        span.end(end_time=epoch + time.monotonic_ns() - started)


def traceparent():
    if _tracer is None:
        return None
    context = _trace_api.get_current_span().get_span_context()
    if context.is_valid:
        return f'00-{context.trace_id:032x}-{context.span_id:016x}-{int(context.trace_flags):02x}'
    return None
