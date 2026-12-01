"""Validated local configuration. No HA or network dependencies."""
from dataclasses import dataclass, asdict

FAST_CHOICES = (10, 15, 20, 30, 60)
NIGHT_CHOICES = (60, 90, 120)
METER_CHOICES = (10, 15, 20, 30, 60)

@dataclass(frozen=True)
class Settings:
    adaptive: bool = True
    fast_interval: int = 10
    night_interval: int = 60
    meter_enabled: bool = True
    meter_interval: int = 60
    meter_max_power_w: int = 0

    @classmethod
    def from_options(cls, options):
        defaults = asdict(cls())
        values = {k: options.get(k, v) for k, v in defaults.items()}
        for key in ('adaptive', 'meter_enabled'):
            if type(values[key]) is not bool:
                raise ValueError(key)
        for key, choices in (('fast_interval', FAST_CHOICES), ('night_interval', NIGHT_CHOICES), ('meter_interval', METER_CHOICES)):
            if type(values[key]) is not int or values[key] not in choices:
                raise ValueError(key)
        if type(values['meter_max_power_w']) is not int or not 0 <= values['meter_max_power_w'] <= 1000000:
            raise ValueError('meter_max_power_w')
        return cls(**values)

    def as_dict(self):
        return asdict(self)
