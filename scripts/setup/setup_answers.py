from dataclasses import dataclass, field


@dataclass(frozen=True)
class SetupAnswers:
    """Everything setup asks for. The defaults are the suggestions on first use."""

    server_url: str = ""
    username: str = ""
    app_password: str = field(default="", repr=False)
    folder: str = "/Photos"
    picture_mode: str = "random"
    picture_name: str = ""
    download_directory: str = "downloads"

    def password_for(self, server_url, username):
        """The known password, but only for the server and login it belongs to."""
        same_login = (server_url, username) == (self.server_url, self.username)
        return self.app_password if same_login else ""
