"""S3 File Uploader."""

from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.const import CONF_REGION
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.typing import ConfigType

from .const import (
    AWS_BUCKET,
    AWS_ENDPOINT_URL,
    AWS_ACCESS_KEY,
    AWS_SECRET_ACCESS_KEY,
    AWS_REGION,
    DELETE_AFTER,
    LOCAL_FOLDER,
    DOMAIN,
)
from .sensor import async_upload_files


_LOGGER = logging.getLogger(__name__)


CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Required(AWS_ENDPOINT_URL): str,
                vol.Required(AWS_ACCESS_KEY): str,
                vol.Required(AWS_SECRET_ACCESS_KEY): str,
                vol.Required(LOCAL_FOLDER, default=""): str,
                vol.Required(AWS_BUCKET, default=""): str,
                vol.Optional(AWS_REGION, default="eu-west-3"): str,
                vol.Optional(DELETE_AFTER, default=True): bool,
            }
        )
    },
    extra=vol.ALLOW_EXTRA,
)


async def async_setup(
    hass: HomeAssistant,
    config: ConfigType,
) -> bool:
    """Initialiser l'intégration."""

    conf = config.get(DOMAIN)

    if not conf:
        return True

    endpoint = conf[AWS_ENDPOINT_URL]
    access_key = conf[AWS_ACCESS_KEY]
    secret_key = conf[AWS_SECRET_ACCESS_KEY]
    folder = conf[LOCAL_FOLDER]
    bucket = conf[AWS_BUCKET]
    region = conf[AWS_REGION]
    delete_local = conf[DELETE_AFTER]

    async def async_run_upload():

        _LOGGER.info(
            "Début de la vérification du dossier %s",
            folder,
        )

        uploaded, failed = await async_upload_files(
            hass=hass,
            aws_endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            folder=folder,
            bucket=bucket,
            region=region,
            delete_local=delete_local,
        )

        _LOGGER.info(
            "Upload terminé : %s réussi(s), %s erreur(s)",
            uploaded,
            failed,
        )

    async def handle_upload_service(
        call: ServiceCall,
    ) -> None:
        """Lancer manuellement l'upload."""

        await async_run_upload()

    # Action Home Assistant :
    # s3_file_uploader.upload
    hass.services.async_register(
        DOMAIN,
        "upload",
        handle_upload_service,
    )

    _LOGGER.info(
        "S3 File Uploader initialisé.",
    )

    return True
