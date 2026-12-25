from unittest.mock import MagicMock

from scripts.display import show_error as module


def test_shows_message(monkeypatch):
    tk, messagebox = MagicMock(), MagicMock()
    tk.TclError = RuntimeError
    monkeypatch.setattr(module, "tk", tk)
    monkeypatch.setattr(module, "messagebox", messagebox)
    assert module.show_error("it broke") is False
    assert "it broke" in messagebox.showerror.call_args.args
    tk.Tk.return_value.destroy.assert_called_once()


def test_offers_setup(monkeypatch):
    tk, messagebox = MagicMock(), MagicMock()
    tk.TclError = RuntimeError
    messagebox.askyesno.return_value = True
    monkeypatch.setattr(module, "tk", tk)
    monkeypatch.setattr(module, "messagebox", messagebox)
    assert module.show_error("it broke", offer_setup=True) is True
    assert "it broke" in messagebox.askyesno.call_args.args[1]
    tk.Tk.return_value.destroy.assert_called_once()


def test_no_desktop_is_ignored(monkeypatch):
    tk = MagicMock()
    tk.TclError = RuntimeError
    tk.Tk.side_effect = RuntimeError("no display")
    monkeypatch.setattr(module, "tk", tk)
    module.show_error("it broke")
