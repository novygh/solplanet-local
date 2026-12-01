"""Initial single-inverter setup flow."""
import aiohttp
import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlowWithReload
from homeassistant.core import callback
from .options import Settings, FAST_CHOICES, NIGHT_CHOICES, METER_CHOICES
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .api import Api
from .protocol import ProtocolError

class SolplanetLocalFlow(ConfigFlow, domain='solplanet_local'):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return SolplanetOptionsFlow()
    async def async_step_user(self,user_input=None):
        errors = {}
        if user_input is not None:
            host = user_input['host'].strip()
            api = Api(host,async_get_clientsession(self.hass))
            try:
                info = await api.identify()
                if len(info)!=1:
                    raise ProtocolError('Multiple inverters: unsupported')
                serial = next(iter(info))
                await api.sample(serial)
            except (ProtocolError,aiohttp.ClientError,TimeoutError):
                errors['base']='cannot_connect'
            else:
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title='Solplanet Local',data={'host':host,'serial':serial})
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('host'):str}),errors=errors)


class SolplanetOptionsFlow(OptionsFlowWithReload):
    """Store options and reload only this config entry."""
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                settings = Settings.from_options(user_input)
            except ValueError:
                errors['base'] = 'invalid_options'
            else:
                return self.async_create_entry(title='', data=settings.as_dict())
        current = Settings.from_options(self.config_entry.options).as_dict()
        if user_input is not None:
            current.update(user_input)
        schema = vol.Schema({
            vol.Required('adaptive', default=current['adaptive']): bool,
            vol.Required('fast_interval', default=current['fast_interval']): vol.In(FAST_CHOICES),
            vol.Required('night_interval', default=current['night_interval']): vol.In(NIGHT_CHOICES),
            vol.Required('meter_enabled', default=current['meter_enabled']): bool,
            vol.Required('meter_interval', default=current['meter_interval']): vol.In(METER_CHOICES),
            vol.Required('meter_max_power_w', default=current['meter_max_power_w']): vol.All(int, vol.Range(min=0, max=1000000)),
        })
        return self.async_show_form(step_id='init', data_schema=schema, errors=errors)
