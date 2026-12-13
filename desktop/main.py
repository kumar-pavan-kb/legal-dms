import sys

from PySide6.QtWidgets import QApplication

if __package__:
    from .src.ui.main_window import MainWindow
    from .src.views.login_dialog import LoginDialog
else:
    from src.ui.main_window import MainWindow

    from src.views.login_dialog import LoginDialog


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Legal DMS")

    login_dialog = LoginDialog()
    login_state = {"succeeded": False}
    main_window: MainWindow | None = None

    def on_login_success(_user: dict[str, object]) -> None:
        login_state["succeeded"] = True

    def on_login_finished(_result: int) -> None:
        nonlocal main_window
        if not login_state["succeeded"]:
            app.quit()
            return

        main_window = MainWindow()
        main_window.show()

    login_dialog.login_success.connect(on_login_success)
    login_dialog.finished.connect(on_login_finished)
    login_dialog.show()

    exit_code = app.exec()
    return 0 if login_state["succeeded"] else exit_code


if __name__ == "__main__":
    raise SystemExit(main())
