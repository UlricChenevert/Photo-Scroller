import getpass
import sys
import threading
from dataclasses import replace

from scripts.errors import AuthenticationError, ConfigError, PhotoScrollerError
from scripts.setup.normalize_server_url import normalize_server_url
from scripts.setup.picture_choices import PICTURE_CHOICES


def read_hidden(prompt):
    """Read a password without showing it. Piped input has no screen to hide it from."""
    return getpass.getpass(prompt) if sys.stdin.isatty() else input(prompt)


def ask_in_terminal(start, sign_in, check, read=input, read_password=read_hidden):
    """Ask for all settings as text; return the checked answers, or None after Ctrl+C."""
    print("Photo Scroller setup. Press Enter to accept the value in [brackets].")
    answers = start
    try:
        while True:
            answers = _ask_login(answers, sign_in, read, read_password)
            answers = _ask_pictures(answers, read)
            print("Checking with the server ...", flush=True)
            try:
                check(answers)
                return answers
            except PhotoScrollerError as error:
                print(f"\n{error}. Please correct it:")
                if isinstance(error, AuthenticationError):
                    answers = replace(answers, app_password="")
    except KeyboardInterrupt:
        print()
        return None
    except EOFError:
        raise ConfigError("The input ended before setup was finished; nothing was saved") from None


def _ask_login(answers, sign_in, read, read_password):
    while True:
        try:
            server = normalize_server_url(_ask(read, "Nextcloud address", answers.server_url))
            break
        except ConfigError as error:
            print(error)
    username = answers.username
    if answers.password_for(server, username):
        if _choose(read, f"Stay signed in as {username}? (y/n)", ("y", "n"), "y") == "y":
            return replace(answers, server_url=server)
    while True:
        method = _choose(read, "Sign in with your (b)rowser or an app (p)assword?", ("b", "p"), "b")
        if method == "p":
            print("Create an app password in Nextcloud under Settings > Security.")
            username = _ask(read, "Login name", username)
            password = read_password("App password (not shown): ").strip()
            break
        try:
            result = sign_in(server, _print_link, threading.Event())
        except PhotoScrollerError as error:
            print(error)
            continue
        if result:
            username, password = result
            print(f"Signed in as {username}.")
            break
    return replace(answers, server_url=server, username=username, app_password=password)


def _ask_pictures(answers, read):
    folder = _ask(read, "Photo folder on Nextcloud", answers.folder)
    modes = list(PICTURE_CHOICES)
    for number, text in enumerate(PICTURE_CHOICES.values(), 1):
        print(f"  {number}. {text}")
    numbers = [str(number) for number in range(1, len(modes) + 1)]
    current = numbers[modes.index(answers.picture_mode)]
    mode = modes[int(_choose(read, "What to show", numbers, current)) - 1]
    name = answers.picture_name
    if mode == "name":
        name = _ask(read, "Exact name of the picture", name)
    directory = _ask(read, "Download folder on this computer", answers.download_directory)
    return replace(
        answers, folder=folder, picture_mode=mode, picture_name=name, download_directory=directory
    )


def _print_link(url):
    print(f"Click Grant access in your browser. If it did not open, go to:\n  {url}", flush=True)


def _ask(read, question, default):
    suggestion = f" [{default}]" if default else ""
    return read(f"{question}{suggestion}: ").strip() or default


def _choose(read, question, options, default):
    while True:
        reply = _ask(read, question, default).lower()
        if reply in options:
            return reply
        print(f"Please enter one of: {', '.join(options)}")
