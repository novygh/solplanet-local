"""Conservative, persistent counter guard and clock validation (no HA dependency)."""
from datetime import UTC, datetime, date
import math
from pathlib import Path
import json
import os
import tempfile
from .protocol import ProtocolError

COUNTERS = {'inverter': ('eto', 'etd'), 'meter': ('iet', 'oet', 'itd', 'otd')}
TOTALS = {'inverter': ('eto',), 'meter': ('iet', 'oet')}
MAX_AGE = 180
MAX_FUTURE = 30


def device_instant(local, now, tz):
    """Resolve ambiguous autumn hour against current UTC; reject nonexistent times."""
    candidates = set()
    for fold in (0, 1):
        instant = local.replace(tzinfo=tz, fold=fold).astimezone(UTC)
        if instant.astimezone(tz).replace(tzinfo=None) == local:
            candidates.add(instant)
    now = now.astimezone(UTC)
    valid = [x for x in candidates if -MAX_FUTURE <= (now-x).total_seconds() <= MAX_AGE]
    if not valid:
        raise ProtocolError('Device time outside freshness window (check timezone/clock)')
    return min(valid, key=lambda x: abs((now-x).total_seconds()))


def backoff_seconds(base, failures):
    return min(300, base * (2 ** min(max(failures, 0), 5)))


class CounterGuard:
    """One source per file; commit before publishing changed energy counters."""
    def __init__(self, path, source, tz, run_io, clock=lambda: datetime.now(UTC), *, isolate=False):
        self.path = Path(path)
        self.source = source
        self.tz = tz
        self.run_io = run_io
        self.clock = clock
        self.baseline = None
        self.instant = None
        self.loaded = False
        self.writes = 0
        self.rated_w = None
        self.isolate = isolate
        self.rejections = {}

    def _load(self):
        try:
            with self.path.open(encoding='utf-8') as f:
                data = json.load(f)
        except FileNotFoundError:
            return None
        if (not isinstance(data, dict) or data.get('version') != 1
                or data.get('source') != self.source):
            raise ValueError('Invalid counter baseline')
        date.fromisoformat(data['day'])
        if 'counter_at' in data:
            stamp = datetime.fromisoformat(data['counter_at'])
            if stamp.tzinfo is None:
                raise ValueError('Missing baseline timezone')
        if 'counter_times' in data:
            times = data['counter_times']
            if not isinstance(times, dict) or set(times) != set(COUNTERS[self.source]):
                raise ValueError('Invalid counter timestamps')
            for value in times.values():
                if datetime.fromisoformat(value).tzinfo is None:
                    raise ValueError('Missing counter timezone')
        if set(data['counters']) != set(COUNTERS[self.source]) or any(type(v) is not int or v < 0 for v in data['counters'].values()):
            raise ValueError('Invalid counters')
        return data

    def _save(self, data):
        # Atomic replacement and fsync; errors propagate. Own file only.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=self.path.name+'.', dir=self.path.parent)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(data, f, separators=(',', ':'))
                f.flush()
                os.fsync(f.fileno())
            os.replace(name, self.path)
            dir_fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    async def accept(self, snapshot):
        try:
            if not self.loaded:
                self.baseline = await self.run_io(self._load)
                self.loaded = True
            instant = device_instant(snapshot.timestamp, self.clock(), self.tz)
            if self.instant is not None and instant < self.instant:
                raise ProtocolError('Device timestamp moved backwards in UTC')
            current = {'version': 1, 'source': self.source, 'day': snapshot.timestamp.date().isoformat(),
                       'counters': {k: snapshot.raw[k] for k in COUNTERS[self.source]}}
            holds, rejected = {}, {}
            times = {}
            if self.baseline is not None:
                previous = self.baseline
                if current['day'] < previous['day']:
                    raise ProtocolError('Device day moved backwards')
                times = dict(previous.get('counter_times', {}))
                fallback = previous.get('counter_at')
                if fallback is not None and instant < datetime.fromisoformat(fallback):
                    raise ProtocolError('Counter sample predates durable baseline')
                for k in COUNTERS[self.source]:
                    old = previous['counters'][k]
                    new = current['counters'][k]
                    same_period = k in TOTALS[self.source] or current['day'] == previous['day']
                    stamp = times.get(k, fallback)
                    elapsed = (instant - datetime.fromisoformat(stamp)).total_seconds() if stamp else None
                    if elapsed is not None and elapsed < 0:
                        raise ProtocolError('Counter sample predates durable baseline')
                    reason = None
                    if same_period and new < old:
                        if self.source == 'inverter' and k in ('eto', 'etd') and old-new == 1:
                            holds[k] = old
                            current['counters'][k] = old
                        else:
                            reason = 'counter_decrease'
                    elif same_period and self.rated_w and elapsed is not None:
                        divisor = 100 if k in ('itd', 'otd') else 10
                        limit = math.ceil(2*self.rated_w*(elapsed + MAX_AGE)*divisor/3600000) + 2
                        if new-old > limit:
                            reason = 'counter_jump'
                    if reason:
                        if not self.isolate:
                            message = 'Protected counter decreased' if reason == 'counter_decrease' else 'Implausible energy increase'
                            raise ProtocolError(f'{message}: {k}')
                        rejected[k] = reason
                        current['counters'][k] = old
                    if stamp and same_period and current['counters'][k] == old:
                        times[k] = stamp
                    else:
                        times[k] = instant.isoformat()
            else:
                times = {k: instant.isoformat() for k in COUNTERS[self.source]}
            changed = (self.baseline is None or 'counter_at' not in self.baseline
                       or current['day'] != self.baseline['day']
                       or current['counters'] != self.baseline['counters'])
            if changed:
                current['counter_at'] = instant.isoformat()
                current['counter_times'] = times
                await self.run_io(self._save, current)
                self.baseline = current
                self.writes += 1
            self.rejections = rejected
            self.instant = instant
            return holds
        except ProtocolError:
            raise
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ProtocolError('Counter baseline storage unavailable or invalid') from exc
