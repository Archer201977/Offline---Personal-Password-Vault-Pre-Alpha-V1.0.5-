from pathlib import Path
import sys
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QLockFile
from PySide6.QtGui import QIcon
from vault_app.window import VaultWindow

app = QApplication(sys.argv)
resource_base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
app.setWindowIcon(QIcon(str(resource_base / 'vault_icon.png')))
app.setQuitOnLastWindowClosed(True)

# A hidden-to-tray instance still owns this lock, preventing duplicate vault
# windows and multiple background tray processes for the same Windows user.
app_dir = Path.home() / ".personal_password_vault"
app_dir.mkdir(parents=True, exist_ok=True)
instance_lock = QLockFile(str(app_dir / "application.lock"))
instance_lock.setStaleLockTime(0)
if not instance_lock.tryLock(100):
    QMessageBox.information(
        None,
        "Personal Password Vault is already running",
        "The vault is already open, possibly in the Windows system tray. "
        "Use its tray icon to reopen it, or choose Exit before starting another instance."
    )
    sys.exit(0)

window = VaultWindow()
window.show()
sys.exit(app.exec())
