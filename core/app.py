"""Entry point for the experimental local M0 workspace."""
from pathlib import Path
from uuid import uuid4
from core.application.workspace import Workspace


def create_workspace(tool_root):
    root = Path(tool_root).resolve()
    projects = root / 'projects'
    projects.mkdir(parents=True, exist_ok=True)
    return Workspace(projects / str(uuid4()), root / 'exports')


def main(tool_root=None):
    from PySide6.QtWidgets import QApplication
    from core.ui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])
    workspace = create_workspace(tool_root or Path(__file__).resolve().parent.parent)
    window = MainWindow(workspace)
    app.aboutToQuit.connect(workspace.close)
    window.show()
    return app.exec()

if __name__ == '__main__':
    raise SystemExit(main())
