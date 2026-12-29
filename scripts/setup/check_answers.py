from dataclasses import replace
from pathlib import Path

from scripts.config.validate_config import validate_config
from scripts.errors import ConfigError
from scripts.nextcloud.create_session import create_session
from scripts.nextcloud.get_user_id import get_user_id
from scripts.nextcloud.list_files import list_files
from scripts.pictures.filter_pictures import filter_pictures
from scripts.pictures.select_picture import select_picture


def check_answers(answers, config, app_dir):
    """Try the answers on the server; return the user ID, or raise what has to be corrected.

    `config` supplies the settings that setup does not ask about.
    """
    if not answers.username.strip() or not answers.app_password:
        raise ConfigError("Sign in to Nextcloud first")
    if not answers.download_directory.strip():
        raise ConfigError("Choose a download folder")
    if answers.picture_mode == "name" and not answers.picture_name.strip():
        raise ConfigError("Enter the name of the picture to show")
    config = replace(
        config,
        server_url=answers.server_url,
        username=answers.username,
        user_id=answers.username,
        app_password=answers.app_password,
        folder=answers.folder,
        more_folders=(),
        picture_mode=answers.picture_mode,
        picture_name=answers.picture_name,
        download_dir=app_dir / Path(answers.download_directory).expanduser(),
    )
    validate_config(config)
    with create_session(config) as session:
        config = replace(config, user_id=get_user_id(session, config))
        files = list_files(session, config)
    if config.picture_mode == "name":
        select_picture(filter_pictures(files, config.extensions), "name", config.picture_name)
    return config.user_id
