"""Read-only meter protocol, independent of Home Assistant."""
from .protocol import Field, Snapshot, ProtocolError, host_url
from datetime import datetime

METER_FIELDS = {
    'grid_power': Field('pac', unit='W', device_class='power', state_class='measurement'),
    'grid_import_total': Field('iet',10,unit='kWh',device_class='energy',state_class='total_increasing'),
    'grid_export_total': Field('oet',10,unit='kWh',device_class='energy',state_class='total_increasing'),
    'grid_import_today': Field('itd',100,unit='kWh',device_class='energy',state_class='total_increasing'),
    'grid_export_today': Field('otd',100,unit='kWh',device_class='energy',state_class='total_increasing'),
}

def meter_info_url(host):
    return host_url(host) + '/getdev.cgi?device=3'

def meter_data_url(host):
    return host_url(host) + '/getdevdata.cgi?device=3'

def meter_enabled(payload):
    enabled = payload.get('enb')
    if type(enabled) is not int or enabled not in (0,1):
        raise ProtocolError('Unrecognized meter enabled flag')
    return enabled == 1

def validate_meter(payload):
    tim = payload.get('tim')
    if not isinstance(tim,str) or len(tim)!=14 or not tim.isascii() or not tim.isdigit():
        raise ProtocolError('Invalid meter timestamp')
    try:
        timestamp = datetime.strptime(tim,'%Y%m%d%H%M%S')
    except ValueError as exc:
        raise ProtocolError('Invalid meter timestamp') from exc
    raw = {'tim':tim}
    for key in ('flg','pac','iet','oet','itd','otd'):
        val = payload.get(key)
        if type(val) is not int:
            raise ProtocolError(f'Invalid meter field: {key}')
        raw[key] = val
    if raw['flg'] != 1:
        raise ProtocolError('Unverified meter status')
    if any(raw[k]<0 for k in ('iet','oet','itd','otd')):
        raise ProtocolError('Negative meter counter')
    values = {name: raw[f.key] if f.divisor == 1 else round(raw[f.key]/f.divisor, 3) for name,f in METER_FIELDS.items()}
    return Snapshot(timestamp,raw,values)

def check_meter_transition(previous,current):
    if previous is None:
        return
    if current.timestamp < previous.timestamp:
        raise ProtocolError('Meter timestamp moved backwards')
    if any(current.raw[k] < previous.raw[k] for k in ('iet','oet')):
        raise ProtocolError('Meter lifetime counter decreased')
    if current.timestamp.date() == previous.timestamp.date() and any(current.raw[k] < previous.raw[k] for k in ('itd','otd')):
        raise ProtocolError('Meter daily counter decreased during device day')
