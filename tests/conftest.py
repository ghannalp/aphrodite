import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
ASSETS = ROOT / "app" / "assets"


@pytest.fixture(scope="session", autouse=True)
def qapp():
    from PySide6.QtWidgets import QApplication  # QGuiApplication'ın alt sınıfı; pencere testleri için gerekli
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def assets_dir() -> Path:
    return ASSETS
