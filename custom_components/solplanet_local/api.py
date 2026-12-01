"""Serialized asynchronous HTTP transport. No write endpoints."""
import asyncio
from collections import deque
from datetime import UTC, datetime
from time import monotonic
import aiohttp
from .protocol import MAX_BODY, ProtocolError, decode, discover, info_url, data_url, validate, check_transition, channel_shape, apply_counter_holds, apply_counter_rejections, FIELDS

from .meter import meter_info_url, meter_data_url, meter_enabled, validate_meter, check_meter_transition, METER_FIELDS

class Api:
    def __init__(self, host, session, *, inverter_guard=None, meter_guard=None):
        self.inverter_guard = inverter_guard
        self.meter_guard = meter_guard
        self.host = host
        self.session = session
        self.lock = asyncio.Lock()
        self.requests = 0
        self.request_counts = {key: 0 for key in ('inverter_info', 'inverter_data', 'meter_info', 'meter_data')}
        self.errors = 0
        self.recent_errors = deque(maxlen=20)
        self.recent_counter_anomalies = deque(maxlen=20)
        self.last_latency_ms = None
        self.last_success = None
        self.previous = None
        self.last_advance = None
        self.info = None
        self.meter_status = 'not_probed'
        self.meter_requests = 0
        self.meter_errors = 0
        self.meter_previous = None
        self.meter_last_advance = None
        self.meter_last_success = None
        self.meter_last_latency_ms = None

    def _record_error(self, endpoint, exc):
        """Bounded, redacted in-memory error history. Never expose URLs or exceptions."""
        self.errors += 1
        if endpoint.startswith('meter_'):
            self.meter_errors += 1
        if isinstance(exc, TimeoutError):
            reason = 'timeout'
        elif isinstance(exc, aiohttp.ClientError):
            reason = 'transport'
        else:
            message = str(exc)
            if message.startswith('HTTP ') and message[5:].isdigit():
                reason = 'http_' + message[5:] if 100 <= int(message[5:]) <= 599 else 'protocol'
            elif message.startswith('Protected counter decreased: '):
                reason = 'counter_decrease'
            elif message.startswith('Implausible energy increase: '):
                reason = 'counter_jump'
            elif message == 'Counter baseline storage unavailable or invalid':
                reason = 'counter_storage'
            elif any(word in message.lower() for word in ('timestamp', 'freshness', 'device day', 'predates')):
                reason = 'device_clock'
            else:
                reason = 'protocol'
        event = {'at': datetime.now(UTC).isoformat(), 'endpoint': endpoint, 'reason': reason}
        if reason in ('counter_decrease', 'counter_jump'):
            key = message.rsplit(': ', 1)[-1]
            if key in ('eto', 'etd', 'iet', 'oet', 'itd', 'otd'):
                event['counter'] = key
        self.recent_errors.append(event)

    def _counter_anomalies(self, endpoint, previous, current):
        before = previous.counter_rejections if previous else {}
        for key, reason in current.counter_rejections.items():
            if before.get(key) != reason:
                self.recent_counter_anomalies.append({'at': datetime.now(UTC).isoformat(),
                    'endpoint': endpoint, 'counter': key, 'reason': reason})

    async def _get(self, url, *, endpoint):
        meter = endpoint.startswith('meter_')
        self.request_counts[endpoint] += 1
        self.requests += 1
        if meter:
            self.meter_requests += 1
        start = monotonic()
        try:
            async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=10), allow_redirects=False) as response:
                if response.status != 200:
                    raise ProtocolError(f'HTTP {response.status}')
                body = bytearray()
                async for chunk in response.content.iter_chunked(8192):
                    body.extend(chunk)
                    if len(body)>MAX_BODY:
                        raise ProtocolError('Response too large')
                return decode(body)
        finally:
            latency = round((monotonic()-start)*1000,1)
            if meter:
                self.meter_last_latency_ms = latency
            else:
                self.last_latency_ms = latency

    async def identify(self):
        async with self.lock:
            try:
                self.info = discover(await self._get(info_url(self.host), endpoint='inverter_info'))
                return self.info
            except (ProtocolError, aiohttp.ClientError, TimeoutError) as exc:
                self._record_error("inverter_info", exc)
                raise

    async def sample(self, serial):
        async with self.lock:
            try:
                snapshot = validate(await self._get(data_url(self.host,serial), endpoint='inverter_data'))
                if self.previous is not None and channel_shape(self.previous.raw) != channel_shape(snapshot.raw):
                    raise ProtocolError('Channel shape changed during runtime')
                if self.inverter_guard is not None:
                    rate = (self.info or {}).get(serial, {}).get('rate')
                    self.inverter_guard.rated_w = rate if type(rate) is int and rate > 0 else None
                    holds = await self.inverter_guard.accept(snapshot)
                    snapshot = apply_counter_holds(snapshot, holds)
                    snapshot = apply_counter_rejections(snapshot, self.inverter_guard.rejections, FIELDS)
                else:
                    check_transition(self.previous,snapshot)
                now = monotonic()
                if self.inverter_guard is not None or self.previous is None or snapshot.timestamp > self.previous.timestamp:
                    self.last_advance = now
                elif self.last_advance is not None and now-self.last_advance > 180:
                    raise ProtocolError('Device timestamp stopped advancing')
                self._counter_anomalies("inverter_data", self.previous, snapshot)
                self.previous = snapshot
                self.last_success = datetime.now(UTC)
                return snapshot
            except (ProtocolError, aiohttp.ClientError, TimeoutError) as exc:
                self._record_error("inverter_data", exc)
                raise

    async def probe_meter(self):
        """One discovery attempt per setup. No dynamic polling if absent/unknown."""
        async with self.lock:
            try:
                enabled = meter_enabled(await self._get(meter_info_url(self.host), endpoint='meter_info'))
                self.meter_status = 'enabled' if enabled else 'disabled'
                return enabled
            except (ProtocolError, aiohttp.ClientError, TimeoutError) as exc:
                if isinstance(exc, ProtocolError) and str(exc) == 'HTTP 404':
                    self.meter_status = 'endpoint_not_found'
                else:
                    self.meter_status = 'probe_failed'
                    self._record_error("meter_info", exc)
                return False

    async def sample_meter(self):
        async with self.lock:
            try:
                snapshot = validate_meter(await self._get(meter_data_url(self.host), endpoint='meter_data'))
                if self.meter_guard is not None:
                    await self.meter_guard.accept(snapshot)
                    snapshot = apply_counter_rejections(snapshot, self.meter_guard.rejections, METER_FIELDS)
                else:
                    check_meter_transition(self.meter_previous, snapshot)
                now = monotonic()
                if self.meter_guard is not None or self.meter_previous is None or snapshot.timestamp > self.meter_previous.timestamp:
                    self.meter_last_advance = now
                elif self.meter_last_advance is not None and now-self.meter_last_advance > 180:
                    raise ProtocolError('Meter timestamp stopped advancing')
                self._counter_anomalies("meter_data", self.meter_previous, snapshot)
                self.meter_previous = snapshot
                self.meter_last_success = datetime.now(UTC)
                return snapshot
            except (ProtocolError, aiohttp.ClientError, TimeoutError) as exc:
                self._record_error("meter_data", exc)
                raise
