"""Adaptive inverter polling; separate fixed-rate meter coordinator."""
import logging
from datetime import timedelta
import aiohttp
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.util import dt as dt_util
from .polling import choose_interval
from .options import Settings
from .protocol import ProtocolError
from .resilience import backoff_seconds

class Coordinator(DataUpdateCoordinator):
    def __init__(self,hass,entry,api):
        self.settings = Settings.from_options(entry.options)
        super().__init__(hass,logging.getLogger(__name__),name='solplanet_local',config_entry=entry,update_interval=timedelta(seconds=self.settings.fast_interval))
        self.api = api
        self.serial = entry.data['serial']
        self.meter = None
        self.poll_reason = "initial_fast"
        self.failures = 0
        self.normal_interval = self.settings.fast_interval

    async def _async_setup(self):
        try:
            if self.serial not in await self.api.identify():
                raise ProtocolError('Configured serial not found')
        except (ProtocolError,aiohttp.ClientError,TimeoutError) as exc:
            raise UpdateFailed(str(exc)) from exc

    async def _async_update_data(self):
        try:
            sample = await self.api.sample(self.serial)
        except (ProtocolError,aiohttp.ClientError,TimeoutError) as exc:
            self.failures += 1
            self.update_interval = timedelta(seconds=backoff_seconds(self.normal_interval, self.failures))
            self.poll_reason = 'communication_backoff'
            raise UpdateFailed(str(exc)) from exc
        now = dt_util.now()
        try:
            sunrise = get_astral_event_date(self.hass, 'sunrise', now.date())
            sunset = get_astral_event_date(self.hass, 'sunset', now.date())
        except (ValueError, TypeError, OverflowError):
            sunrise = sunset = None
        seconds, self.poll_reason = choose_interval(now, sunrise, sunset, sample.raw['pac'], fast=self.settings.fast_interval, night=self.settings.night_interval, adaptive=self.settings.adaptive)
        self.failures = 0
        self.normal_interval = seconds
        self.update_interval = timedelta(seconds=seconds)
        return sample


class MeterCoordinator(DataUpdateCoordinator):
    """Independent availability; shared serialized HTTP transport."""
    def __init__(self,hass,entry,api):
        super().__init__(hass,logging.getLogger(__name__),name='solplanet_local_meter',config_entry=entry,update_interval=timedelta(seconds=Settings.from_options(entry.options).meter_interval))
        self.api = api
        self.serial = entry.data['serial']
        self.normal_interval = Settings.from_options(entry.options).meter_interval
        self.failures = 0

    async def _async_update_data(self):
        try:
            sample = await self.api.sample_meter()
        except (ProtocolError,aiohttp.ClientError,TimeoutError) as exc:
            self.failures += 1
            self.update_interval = timedelta(seconds=backoff_seconds(self.normal_interval, self.failures))
            raise UpdateFailed(str(exc)) from exc
        self.failures = 0
        self.update_interval = timedelta(seconds=self.normal_interval)
        return sample
