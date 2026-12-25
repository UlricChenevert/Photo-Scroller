import pytest

from scripts.errors import AuthenticationError, ConfigError, NextcloudError
from scripts.setup.setup_answers import SetupAnswers
from scripts.setup.setup_terminal import ask_in_terminal

SERVER = "https://cloud.example.com"
SAVED = SetupAnswers(SERVER, "sam", "old-password", "/Photos", "newest", "", "downloads")


@pytest.fixture
def ask():
    """Run the questions with prepared replies; returns (result, prompts, checked answers)."""

    def run(start, replies, sign_in=None, check=lambda answers: None):
        replies, prompts, checked = iter(replies), [], []

        def reply(prompt):
            prompts.append(prompt)
            value = next(replies, EOFError)
            if isinstance(value, type):
                raise value
            return value

        def record(answers):
            checked.append(answers)
            check(answers)

        result = ask_in_terminal(start, sign_in, record, read=reply, read_password=reply)
        return result, prompts, checked

    return run


def test_browser_sign_in_with_defaults(ask, capsys):
    def sign_in(server_url, show_link, cancelled):
        show_link(server_url + "/login")
        return "sam", "new-password"

    result, _, _ = ask(SetupAnswers(), ["cloud.example.com", "", "", "", ""], sign_in)
    assert result == SetupAnswers(SERVER, "sam", "new-password")
    printed = capsys.readouterr().out
    assert SERVER + "/login" in printed
    assert "new-password" not in printed


def test_typed_password_and_every_answer(ask):
    replies = [SERVER, "p", "sam", "typed", "/Cats", "4", "a.png", "~/pics"]
    result, _, _ = ask(SetupAnswers(), replies)
    assert result == SetupAnswers(SERVER, "sam", "typed", "/Cats", "name", "a.png", "~/pics")


def test_empty_replies_keep_everything(ask):
    result, prompts, _ = ask(SAVED, [""] * 5)
    assert result == SAVED
    assert "old-password" not in "".join(prompts)


def test_saved_password_is_not_offered_to_another_server(ask):
    replies = ["other.example.com", "p", "", "typed", "", "", ""]
    result, prompts, _ = ask(SAVED, replies)
    assert (result.server_url, result.username) == ("https://other.example.com", "sam")
    assert result.app_password == "typed"
    assert not any("Stay signed in" in prompt for prompt in prompts)


def test_wrong_replies_are_asked_again(ask, capsys):
    replies = ["http://x.example.com", SERVER, "z", "p", "sam", "typed", "", "9", "3", ""]
    result, _, _ = ask(SetupAnswers(), replies)
    assert result.picture_mode == "newest"
    assert "https" in capsys.readouterr().out


def test_rejected_answers_can_be_corrected(ask, capsys):
    def check(answers):
        if answers.folder == "/Nope":
            raise NextcloudError("could not find '/Nope'")

    replies = ["", "", "/Nope", "", "", "", "", "/Cats", "", ""]
    result, _, checked = ask(SAVED, replies, check=check)
    assert [answers.folder for answers in checked] == ["/Nope", "/Cats"]
    assert result.folder == "/Cats"
    assert "/Nope" in capsys.readouterr().out


def test_rejected_password_is_not_kept(ask):
    def check(answers):
        if answers.app_password == "old-password":
            raise AuthenticationError("rejected")

    replies = [""] * 5 + ["", "p", "", "typed", "", "", ""]
    result, _, _ = ask(SAVED, replies, check=check)
    assert result.app_password == "typed"


def test_failed_browser_sign_in_can_be_retried(ask, capsys):
    def sign_in(*_):
        raise NextcloudError("not granted in time")

    result, _, _ = ask(SetupAnswers(), [SERVER, "b", "p", "sam", "typed", "", "", ""], sign_in)
    assert result.app_password == "typed"
    assert "not granted in time" in capsys.readouterr().out


def test_ctrl_c_cancels(ask):
    assert ask(SAVED, ["", KeyboardInterrupt])[0] is None


def test_end_of_input_is_an_error(ask):
    with pytest.raises(ConfigError, match="before setup was finished"):
        ask(SAVED, [""])
