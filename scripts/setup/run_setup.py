import sys

from scripts.config.load_config import PASSWORD_VARIABLE
from scripts.config.save_config import save_config
from scripts.config.save_password import save_password
from scripts.errors import ConfigError, DisplayError
from scripts.setup.check_answers import check_answers
from scripts.setup.current_answers import current_answers
from scripts.setup.setup_terminal import ask_in_terminal
from scripts.setup.setup_window import ask_in_window
from scripts.setup.sign_in_with_browser import sign_in_with_browser


def run_setup(app_dir, template_dir, env, use_window, explicit):
    """Ask for the settings, check them on the server and save them. False if cancelled.

    `explicit` means the user asked for setup, so the answers may also be piped in.
    """
    start, config = current_answers(app_dir, template_dir, env)
    user_ids = []

    def sign_in(server_url, show_link, cancelled):
        return sign_in_with_browser(config, server_url, show_link, cancelled)

    def check(answers):
        user_ids.append(check_answers(answers, config, app_dir))

    answers = _ask(start, sign_in, check, use_window, explicit)
    if answers is None:
        return False
    if answers.app_password != start.app_password:
        save_password(app_dir, answers.app_password)
    # Setup asks for one folder; keep any others that were chosen in the slideshow.
    unchanged = answers.folder == start.folder and config.more_folders
    folder = list(config.folders) if unchanged else answers.folder
    save_config(app_dir, template_dir, _settings(answers, user_ids[-1], folder))
    if env.get(PASSWORD_VARIABLE, answers.app_password) != answers.app_password:
        print(f"Warning: {PASSWORD_VARIABLE} is set and overrides the new password", file=sys.stderr)
    print(f"Settings saved in {app_dir}", flush=True)
    return True


def _ask(start, sign_in, check, use_window, explicit):
    if use_window:
        try:
            return ask_in_window(start, sign_in, check)
        except DisplayError:
            pass  # no desktop, so ask in the terminal
    if sys.stdin is None or not (explicit or sys.stdin.isatty()):
        raise ConfigError(
            "Photo Scroller is not set up yet. Run it with --setup in a terminal or on a desktop"
        )
    return ask_in_terminal(start, sign_in, check)


def _settings(answers, user_id, folder):
    return {
        "nextcloud": {
            "server_url": answers.server_url,
            "username": answers.username,
            "user_id": "" if user_id == answers.username else user_id,
            "folder": folder,
        },
        "picture": {"mode": answers.picture_mode, "name": answers.picture_name},
        "download": {"directory": answers.download_directory},
    }
