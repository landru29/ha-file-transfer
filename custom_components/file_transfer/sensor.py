"""Gestion de l'envoi des fichiers vers S3."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from boto3.exceptions import S3UploadFailedError

_LOGGER = logging.getLogger(__name__)


def _upload_files(
    aws_endpoint_url: str,
    aws_access_key_id: str,
    aws_secret_access_key: str,
    folder: str,
    bucket: str,
    region: str,
    delete_local: bool,
) -> tuple[int, int]:
    """Envoie les fichiers du dossier vers S3."""

    uploaded = 0
    failed = 0

    _LOGGER.info(
        "Folder: %s, Bucket: %s",
        folder,
        bucket,
    )

    source_folder = Path(folder)

    if not source_folder.exists():
        _LOGGER.error("Le dossier %s n'existe pas", source_folder)
        return uploaded, failed

    if not source_folder.is_dir():
        _LOGGER.error("%s n'est pas un dossier", source_folder)
        return uploaded, failed

    client = boto3.client(
        service_name='s3',
        endpoint_url=aws_endpoint_url,
        aws_access_key_id=aws_access_key_id,
        aws_secret_access_key=aws_secret_access_key,
        region_name=region
    ) if region != "" else boto3.client(
        service_name='s3',
        endpoint_url=aws_endpoint_url,
        aws_access_key_id=aws_access_key_id,
        aws_secret_access_key=aws_secret_access_key
    )

    if not Path(folder).is_absolute():
        _LOGGER.error("Chemin absolu requis : %r", folder)
        return 0, 0

    # Parcourt récursivement tous les fichiers
    for file_path in source_folder.rglob("*"):

        if not file_path.is_file():
            continue

        try:
            # Conserve l'arborescence des sous-dossiers
            relative_path = file_path.relative_to(source_folder)

            s3_key = relative_path.as_posix()

            _LOGGER.info(
                "Upload de %s vers s3://%s/%s",
                file_path,
                bucket,
                s3_key,
            )

            # Upload
            client.upload_file(
                str(file_path),
                bucket,
                s3_key,
            )

            uploaded += 1

            # Suppression UNIQUEMENT après succès
            if delete_local:
                file_path.unlink()
                _LOGGER.info(
                    "Fichier local supprimé : %s",
                    file_path,
                )

        except (
            BotoCoreError,
            ClientError,
            S3UploadFailedError,
            OSError,
        ) as err:

            failed += 1

            _LOGGER.error(
                "Erreur lors du traitement de %s : %s",
                file_path,
                err,
            )

    return uploaded, failed


async def async_upload_files(
    hass,
    aws_endpoint_url: str,
    aws_access_key_id: str,
    aws_secret_access_key: str,
    folder: str,
    bucket: str,
    region: str,
    delete_local: bool,
) -> tuple[int, int]:
    """Exécute l'upload dans un thread."""

    return await hass.async_add_executor_job(
        _upload_files,
        aws_endpoint_url,
        aws_access_key_id,
        aws_secret_access_key,
        folder,
        bucket,
        region,
        delete_local,
    )