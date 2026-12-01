"""Read-only protocol and legacy compatibility contract, independent of HA."""
from dataclasses import dataclass, field as dataclass_field, replace
from datetime import datetime
import ipaddress
import json
from urllib.parse import urlencode

MAX_BODY = 256 * 1024
ATTRS = ('flg','tim','pac','etd','hto','eto','vac','tmp','iac','vpv','ipv','fac','err')

class ProtocolError(ValueError):
    pass

def host_url(host):
    try:
        ip = ipaddress.IPv4Address(host.strip())
    except (AttributeError, ValueError) as exc:
        raise ProtocolError('Expected local IPv4 address') from exc
    if not (ip.is_private and not (ip.is_loopback or ip.is_unspecified or ip.is_link_local)):
        raise ProtocolError('Expected private LAN address')
    return f'http://{ip}:8484'

def info_url(host):
    return host_url(host) + '/getdev.cgi?device=2'

def data_url(host, serial):
    if not isinstance(serial, str) or not serial.strip():
        raise ProtocolError('Missing serial')
    return host_url(host) + '/getdevdata.cgi?' + urlencode({'device':2,'sn':serial})

def decode(body):
    if len(body) > MAX_BODY:
        raise ProtocolError('Response too large')
    def pairs(items):
        out = {}
        for k,v in items:
            if k in out:
                raise ProtocolError('Duplicate JSON key')
            out[k] = v
        return out
    def bad_constant(_):
        raise ProtocolError('Non-finite JSON value')
    try:
        result = json.loads(body, object_pairs_hook=pairs, parse_constant=bad_constant)
    except (ValueError, UnicodeError) as exc:
        raise ProtocolError('Invalid JSON') from exc
    if not isinstance(result, dict):
        raise ProtocolError('Expected JSON object')
    return result

def discover(payload):
    inv = payload.get('inv')
    if not isinstance(inv,list) or not inv:
        raise ProtocolError('Missing inverter list')
    found = {}
    for item in inv:
        if not isinstance(item,dict):
            raise ProtocolError('Invalid inverter item')
        serial = item.get('isn')
        if not isinstance(serial,str) or not serial.strip() or serial in found:
            raise ProtocolError('Missing or duplicate inverter serial')
        found[serial] = {k:item[k] for k in ('isn','model','msw','ssw','tsw','cmv','mty','Isw','rate') if k in item}
    return found

@dataclass(frozen=True)
class Field:
    key: str
    divisor: int = 1
    index: int | None = None
    unit: str | None = None
    device_class: str | None = None
    state_class: str | None = None
    legacy_unique_id: str | None = None

# The 15 exact production mappings. No invented classes for old sensors.
FIELDS = {
    'falownik': Field('flg'),
    'falownik_moc': Field('pac',1000,unit='kW',device_class='power',state_class='measurement'),
    'falownik_suma': Field('eto',10,unit='kWh',device_class='energy',state_class='total_increasing'),
    'falownik_dzisiaj': Field('etd',10,unit='kWh',device_class='energy',state_class='total_increasing'),
    'falownik_temperatura': Field('tmp',10,unit='°C'),
    **{f'falownik_acf{i+1}_v':Field('vac',10,i,'V',legacy_unique_id=f'falownik_vac{i+1}') for i in range(3)},
    **{f'falownik_acf{i+1}_a':Field('iac',10,i,'A',legacy_unique_id=f'falownik_iac{i+1}') for i in range(3)},
    'falownik_pv1_v':Field('vpv',10,0,'V',legacy_unique_id='falownik_vpv1'),
    'falownik_pv1_a':Field('ipv',100,0,'A',legacy_unique_id='falownik_ipv1'),
    'falownik_czas_pracy':Field('hto',10,unit='h',legacy_unique_id='falownik_hto'),
    'falownik_awaria':Field('err',legacy_unique_id='falownik_err'),
}

def available_fields(raw):
    """Only measured channels; legacy identifiers remain stable."""
    fields = {name: f for name, f in FIELDS.items()
              if f.index is None or f.index < len(raw[f.key])}
    for i in range(1, len(raw['vpv'])):
        fields[f'falownik_pv{i+1}_v'] = Field('vpv',10,i,'V')
        fields[f'falownik_pv{i+1}_a'] = Field('ipv',100,i,'A')
    return fields


def channel_shape(raw):
    return tuple(len(raw[k]) for k in ('vac','iac','vpv','ipv'))


@dataclass(frozen=True)
class Snapshot:
    timestamp: datetime
    raw: dict
    values: dict
    counter_holds: dict = dataclass_field(default_factory=dict)
    counter_rejections: dict = dataclass_field(default_factory=dict)

def apply_counter_holds(snapshot, holds):
    """Keep raw API data intact; expose only an explicitly verified one-tick hold."""
    if not holds:
        return snapshot
    keys = {'eto': 'falownik_suma', 'etd': 'falownik_dzisiaj'}
    if not set(holds) <= set(keys) or any(
            type(value) is not int or value != snapshot.raw[key] + 1
            for key, value in holds.items()):
        raise ProtocolError('Invalid counter hold')
    return replace(snapshot, values={**snapshot.values, **{keys[key]: value/10 for key, value in holds.items()}},
                   counter_holds=dict(holds))

def validate(payload):
    tim = payload.get('tim')
    if not isinstance(tim,str) or len(tim)!=14 or not tim.isascii() or not tim.isdigit():
        raise ProtocolError('Invalid tim')
    try:
        timestamp = datetime.strptime(tim,'%Y%m%d%H%M%S')
    except ValueError as exc:
        raise ProtocolError('Invalid tim') from exc
    raw = {'tim':tim}
    for key in ATTRS:
        if key == 'tim':
            continue
        value = payload.get(key)
        if key in ('vac','iac','vpv','ipv'):
            if not isinstance(value,list) or not (1 <= len(value) <= 16) or any(type(x) is not int for x in value):
                raise ProtocolError(f'Invalid array: {key}')
            raw[key] = list(value)
        elif type(value) is not int:
            raise ProtocolError(f'Invalid scalar: {key}')
        else:
            raw[key] = value
    if len(raw['vac']) not in (1, 3) or len(raw['vac']) != len(raw['iac']) or len(raw['vpv']) != len(raw['ipv']):
        raise ProtocolError('Inconsistent channel shape')
    if any(raw[k]<0 for k in ('eto','etd','hto')) or raw['etd']>raw['eto']:
        raise ProtocolError('Invalid cumulative counters')
    values = {}
    for name, field in available_fields(raw).items():
        value = raw[field.key]
        if field.index is not None:
            value = value[field.index]
        values[name] = value if field.divisor == 1 else round(value/field.divisor,3)
    return Snapshot(timestamp, raw, values)

def check_transition(previous, current):
    if previous is None:
        return
    if current.timestamp < previous.timestamp:
        raise ProtocolError('Timestamp moved backwards')
    if current.raw['eto'] < previous.raw['eto']:
        raise ProtocolError('Lifetime energy decreased')
    if current.timestamp.date() == previous.timestamp.date() and current.raw['etd'] < previous.raw['etd']:
        raise ProtocolError('Daily energy decreased during device day')


def apply_counter_rejections(snapshot, rejections, fields):
    """Suppress only rejected cumulative readings; preserve original raw payload."""
    if not rejections:
        return snapshot
    keys = {f.key: name for name, f in fields.items() if f.state_class == 'total_increasing'}
    if not set(rejections) <= set(keys) or any(v not in ('counter_decrease', 'counter_jump') for v in rejections.values()):
        raise ProtocolError('Invalid counter rejection')
    return replace(snapshot, values={**snapshot.values, **{keys[k]: None for k in rejections}},
                   counter_rejections=dict(rejections))
