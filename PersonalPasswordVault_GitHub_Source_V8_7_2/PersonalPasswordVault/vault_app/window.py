from pathlib import Path
import os, sys
import json, shutil, secrets, string
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import *
from PySide6.QtWidgets import QSystemTrayIcon
from .store import create, load, save, VaultError, setup_recovery, recover, change_password

VAULT=Path.home()/'.personal_password_vault'/'vault.pvlt'
DEFAULT_CATEGORIES=['General','Work','Personal','Finance','Social','Gaming','Other']
CATEGORIES=['All accounts']+DEFAULT_CATEGORIES
ACCENTS={'Blue':'#7187ed','Purple':'#a78bfa','Teal':'#2dd4bf','Green':'#4ade80','Orange':'#fb923c','Pink':'#f472b6'}

def make_password(length=20):
    alphabet=string.ascii_letters+string.digits+'!@#$%^&*()-_=+[]{}:,.?'
    chars=[secrets.choice(string.ascii_lowercase),secrets.choice(string.ascii_uppercase),secrets.choice(string.digits),secrets.choice('!@#$%^&*()-_=+[]{}:,.?')]
    chars += [secrets.choice(alphabet) for _ in range(max(0,length-len(chars)))]
    secrets.SystemRandom().shuffle(chars); return ''.join(chars)

class EntryDialog(QDialog):
    def __init__(self,parent=None,entry=None,categories=None):
        super().__init__(parent); self.setWindowTitle('Account details'); self.setMinimumWidth(500); entry=entry or {}
        form=QFormLayout(self); self.fields={}
        for key,label,placeholder in [('title','Account name','e.g. Facebook'),('url','Website','https://example.com'),('username','Username / Email','Login username or email'),('password','Password','Account password')]:
            w=QLineEdit(entry.get(key,'')); w.setPlaceholderText(placeholder)
            if key=='password': w.setEchoMode(QLineEdit.Password)
            self.fields[key]=w; form.addRow(label,w)
        self.category=QComboBox(); self.category.addItems(categories or DEFAULT_CATEGORIES); current=entry.get('category','General');
        if self.category.findText(current)<0: self.category.addItem(current)
        self.category.setCurrentText(current); form.addRow('Category',self.category)
        tools=QHBoxLayout(); show=QCheckBox('Show password'); show.toggled.connect(lambda v:self.fields['password'].setEchoMode(QLineEdit.Normal if v else QLineEdit.Password)); gen=QPushButton('Generate password'); gen.clicked.connect(lambda:(self.fields['password'].setText(make_password()),self.fields['password'].setEchoMode(QLineEdit.Normal))); tools.addWidget(show); tools.addStretch(); tools.addWidget(gen); form.addRow('',tools)
        self.notes=QTextEdit(entry.get('notes','')); self.notes.setMaximumHeight(100); form.addRow('Notes',self.notes)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)
    def data(self): return {**{k:(v.text().strip() if k!='password' else v.text()) for k,v in self.fields.items()},'category':self.category.currentText(),'notes':self.notes.toPlainText()}

class SettingsDialog(QDialog):
    def __init__(self,parent,settings):
        super().__init__(parent); self.setWindowTitle('Vault settings'); self.setMinimumWidth(430); self.settings=settings.copy(); form=QFormLayout(self)
        self.name=QLineEdit(settings.get('vault_name','Personal Password Vault')); form.addRow('Vault name',self.name)
        self.subtitle=QLineEdit(settings.get('subtitle','Your private space for account credentials')); form.addRow('Subtitle',self.subtitle)
        self.theme=QComboBox(); self.theme.addItems(['Dark','Light']); self.theme.setCurrentText(settings.get('theme','Dark')); form.addRow('Theme',self.theme)
        self.accent=QComboBox(); self.accent.addItems(ACCENTS.keys()); current=settings.get('accent','#7187ed'); self.accent.setCurrentText(next((k for k,v in ACCENTS.items() if v==current),'Blue')); form.addRow('Accent color',self.accent)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)
    def data(self): return {**self.settings,'vault_name':self.name.text().strip() or 'Personal Password Vault','subtitle':self.subtitle.text().strip(),'theme':self.theme.currentText(),'accent':ACCENTS[self.accent.currentText()]}

class CategoryManagerDialog(QDialog):
    def __init__(self, parent, categories):
        super().__init__(parent); self.setWindowTitle('Manage categories'); self.setMinimumWidth(440)
        self.categories=list(categories); self.renames={}; self.transfers={}; layout=QVBoxLayout(self)
        layout.addWidget(QLabel('Create, rename, or delete categories. Saved accounts are preserved when categories change.'))
        self.list=QListWidget(); self.list.addItems(self.categories); self.list.setFocusPolicy(Qt.StrongFocus); self.list.setStyleSheet('QListWidget { outline: 0; } QListWidget::item { border: none; outline: 0; } QListWidget::item:selected { border: none; outline: 0; } QListWidget::item:focus { border: none; outline: 0; }'); layout.addWidget(self.list)
        row=QHBoxLayout(); add=QPushButton('Add'); rename=QPushButton('Rename'); delete=QPushButton('Delete')
        add.clicked.connect(self.add_category); rename.clicked.connect(self.rename_category); delete.clicked.connect(self.delete_category)
        row.addWidget(add); row.addWidget(rename); row.addWidget(delete); layout.addLayout(row)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addWidget(buttons)
    def add_category(self):
        name,ok=QInputDialog.getText(self,'Add category','Category name:'); name=name.strip()
        if not ok:return
        if not name: QMessageBox.warning(self,'Invalid name','Enter a category name.'); return
        if any(x.casefold()==name.casefold() for x in self.categories): QMessageBox.warning(self,'Already exists','That category already exists.'); return
        self.categories.append(name); self.list.addItem(name)
    def rename_category(self):
        item=self.list.currentItem()
        if not item:return
        old=item.text(); name,ok=QInputDialog.getText(self,'Rename category','New category name:',text=old); name=name.strip()
        if not ok:return
        if not name: QMessageBox.warning(self,'Invalid name','Enter a category name.'); return
        if any(x.casefold()==name.casefold() and x!=old for x in self.categories): QMessageBox.warning(self,'Already exists','That category already exists.'); return
        self.categories[self.categories.index(old)]=name; item.setText(name)
        original=next((k for k,v in self.renames.items() if v==old),old); self.renames[original]=name
        self.transfers={k:(name if v==old else v) for k,v in self.transfers.items()}
    def delete_category(self):
        item=self.list.currentItem()
        if not item:return
        old=item.text()
        if old in self.transfers.values():
            QMessageBox.warning(self,'Category is a transfer destination','This category is currently selected to receive accounts from another category. Save these changes first, then you can delete it.'); return
        if len(self.categories)<=1:
            QMessageBox.warning(self,'Cannot delete','At least one category must remain.'); return
        # Count accounts under the original category name, accounting for any rename in this dialog.
        original=next((k for k,v in self.renames.items() if v==old),old)
        count=sum(1 for e in self.parent().entries if e.get('category','General')==original)
        if count:
            destinations=[x for x in self.categories if x!=old]
            destination,ok=QInputDialog.getItem(self,'Transfer accounts before deleting',
                f'The category “{old}” contains {count} account(s). These accounts will NOT be deleted.\n\nChoose a category to receive all {count} account(s):',destinations,0,False)
            if not ok:return
            confirm=QMessageBox.warning(self,'Confirm transfer and deletion',
                f'{count} account(s) will be moved from “{old}” to “{destination}”.\n\n'
                'Their usernames, passwords, website addresses, and notes will be preserved.\n\n'
                'The category will then be deleted. Continue?',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)
            if confirm!=QMessageBox.Yes:return
            self.transfers[original]=destination
        else:
            confirm=QMessageBox.question(self,'Delete empty category',f'Delete the empty category “{old}”?',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)
            if confirm!=QMessageBox.Yes:return
        self.renames.pop(original,None)
        self.categories.remove(old); self.list.takeItem(self.list.row(item))

class RecoverySetupDialog(QDialog):
    def __init__(self,parent,questions=None):
        super().__init__(parent); self.setWindowTitle('Set up recovery questions'); self.setMinimumWidth(560); form=QFormLayout(self)
        warning=QLabel('Choose questions only you can answer. Answers are used to protect a recovery key that can reset your master password. Avoid answers that are easy to find online.'); warning.setWordWrap(True); form.addRow(warning)
        questions=questions or ['','','']; self.q=[]; self.a=[]
        for i in range(3):
            q=QLineEdit(questions[i] if i<len(questions) else ''); q.setPlaceholderText('Write your own question'); a=QLineEdit(); a.setEchoMode(QLineEdit.Password); a.setPlaceholderText('Answer (case-insensitive)'); self.q.append(q); self.a.append(a); form.addRow(f'Question {i+1}',q); form.addRow(f'Answer {i+1}',a)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)
    def values(self): return [x.text() for x in self.q],[x.text() for x in self.a]

class RecoveryPasswordDialog(QDialog):
    """Collect and validate the replacement password in one dialog."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Set a new master password')
        self.setMinimumWidth(460)
        layout = QVBoxLayout(self)
        intro = QLabel('Create a new master password. Enter it twice to make sure both entries match.')
        intro.setWordWrap(True)
        layout.addWidget(intro)
        form = QFormLayout()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText('At least 12 characters')
        self.password.setMinimumHeight(42)
        self.confirm = QLineEdit()
        self.confirm.setEchoMode(QLineEdit.Password)
        self.confirm.setPlaceholderText('Re-enter the new password')
        self.confirm.setMinimumHeight(42)
        self.status = QLabel('')
        self.status.setWordWrap(True)
        form.addRow('New master password', self.password)
        form.addRow('Confirm password', self.confirm)
        layout.addLayout(form)
        show = QCheckBox('Show passwords')
        show.toggled.connect(lambda visible: [w.setEchoMode(QLineEdit.Normal if visible else QLineEdit.Password) for w in (self.password, self.confirm)])
        layout.addWidget(show)
        layout.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_button = buttons.button(QDialogButtonBox.Ok)
        self.ok_button.setText('Reset master password')
        self.ok_button.setEnabled(False)
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.password.textChanged.connect(self._update_state)
        self.confirm.textChanged.connect(self._update_state)

    def _update_state(self, *_):
        first = self.password.text()
        second = self.confirm.text()
        if not first and not second:
            self.status.setText('')
        elif len(first) < 12:
            self.status.setText('Use at least 12 characters.')
        elif not second:
            self.status.setText('Enter the password again to confirm it.')
        elif first != second:
            self.status.setText('The passwords do not match yet.')
        else:
            self.status.setText('Passwords match.')
        self.ok_button.setEnabled(len(first) >= 12 and first == second)

    def _validate_and_accept(self):
        self._update_state()
        if self.ok_button.isEnabled():
            self.accept()

    def value(self):
        return self.password.text()


class VaultWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowIcon(QIcon(str(self._icon_path()))); self.resize(1120,720); self.setMinimumSize(900,580); self.entries=[]; self.master=None; self.selected=None; self.settings={'vault_name':'Personal Password Vault','subtitle':'Your private space for account credentials','theme':'Dark','accent':'#7187ed','categories':list(DEFAULT_CATEGORIES)}; self.recovery=None
        self._really_exit=False; self._is_locked=True; self._tray_notice_shown=False; self._tray_available=QSystemTrayIcon.isSystemTrayAvailable(); self._build(); self._menus(); self._setup_tray(); self.clip_timer=QTimer(self); self.clip_timer.setSingleShot(True); self.clip_timer.timeout.connect(self.clear_clipboard); self.last_clipboard_value=None; self.stack.setCurrentWidget(self.locked_page); self._set_locked_ui(True)
    def _build(self):
        central=QWidget(); outer=QVBoxLayout(central); outer.setContentsMargins(22,18,22,20); outer.setSpacing(16)
        header=QHBoxLayout(); brand=QVBoxLayout(); self.brand=QLabel('PERSONAL PASSWORD VAULT'); self.brand.setObjectName('brand'); self.subtitle=QLabel('Your private space for account credentials'); self.subtitle.setObjectName('muted'); brand.addWidget(self.brand); brand.addWidget(self.subtitle); header.addLayout(brand); header.addStretch(); self.status=QLabel('LOCKED'); self.status.setObjectName('status'); header.addWidget(self.status); outer.addLayout(header)
        split=QSplitter(Qt.Horizontal); sidebox=QFrame(); sidebox.setObjectName('sidebar'); side=QVBoxLayout(sidebox); side.addWidget(QLabel('YOUR VAULT')); self.search=QLineEdit(); self.search.setPlaceholderText('Search accounts…'); self.search.textChanged.connect(self.refresh); side.addWidget(self.search); self.filter=QComboBox(); self.filter.addItems(CATEGORIES); self.filter.currentTextChanged.connect(self.refresh); side.addWidget(self.filter); self.items=QListWidget(); self.items.setStyleSheet('QListWidget { outline: 0; }'); self.items.currentRowChanged.connect(self.select); side.addWidget(self.items,1); add=QPushButton('＋  Add account'); add.clicked.connect(self.add); side.addWidget(add); split.addWidget(sidebox)
        panel=QWidget(); detail=QVBoxLayout(panel); top=QHBoxLayout(); self.title=QLabel('Select an account'); self.title.setObjectName('pageTitle'); top.addWidget(self.title); top.addStretch(); edit=QPushButton('Edit account'); edit.clicked.connect(self.edit); delete=QPushButton('Delete'); delete.setObjectName('dangerButton'); delete.clicked.connect(self.delete); top.addWidget(edit); top.addWidget(delete); detail.addLayout(top); self.category=QLabel('Choose an account from the list'); self.category.setObjectName('muted'); detail.addWidget(self.category)
        card=QFrame(); card.setObjectName('detailCard'); cl=QVBoxLayout(card)
        self.url=self._copy_row(cl,'WEBSITE'); self.username=self._copy_row(cl,'USERNAME / EMAIL'); self.password=self._copy_row(cl,'PASSWORD',True)
        show=QCheckBox('Show password'); show.toggled.connect(lambda v:self.password.setEchoMode(QLineEdit.Normal if v else QLineEdit.Password)); cl.addWidget(show); detail.addWidget(card)
        notes=QFrame(); notes.setObjectName('detailCard'); nl=QVBoxLayout(notes); nl.addWidget(QLabel('NOTES')); self.notes=QTextEdit(); self.notes.setReadOnly(True); self.notes.setMaximumHeight(115); nl.addWidget(self.notes); detail.addWidget(notes); detail.addStretch(); foot=QLabel('Encrypted locally on this computer • Clipboard clears after 30 seconds'); foot.setObjectName('muted'); detail.addWidget(foot); split.addWidget(panel); split.setSizes([330,740]); outer.addWidget(split,1)
        self.main_page=central
        self.stack=QStackedWidget()
        self.stack.addWidget(self.main_page)
        locked=QWidget(); lock_layout=QVBoxLayout(locked); lock_layout.setAlignment(Qt.AlignCenter)
        lock_title=QLabel('Your vault is locked'); lock_title.setStyleSheet('font-size:26px;font-weight:800;')
        lock_sub=QLabel('Enter your master password to access your accounts.')
        lock_sub.setStyleSheet('color:#8f9aab;')
        self.unlock_input=QLineEdit(); self.unlock_input.setEchoMode(QLineEdit.Password); self.unlock_input.setPlaceholderText('Master password'); self.unlock_input.setFixedWidth(340); self.unlock_input.setMinimumHeight(48)
        self.unlock_input.setStyleSheet('QLineEdit { padding: 12px 16px; border-radius: 8px; }')
        self.unlock_input.returnPressed.connect(self._attempt_unlock)
        unlock_btn=QPushButton('Unlock Vault'); unlock_btn.setMaximumWidth(220); unlock_btn.clicked.connect(self._attempt_unlock)
        forgot_btn=QPushButton('Forgot password?'); forgot_btn.setObjectName('secondaryButton'); forgot_btn.setMaximumWidth(220); forgot_btn.clicked.connect(self.forgot_password)
        lock_layout.addWidget(lock_title,0,Qt.AlignCenter); lock_layout.addWidget(lock_sub,0,Qt.AlignCenter); lock_layout.addSpacing(22); lock_layout.addWidget(self.unlock_input,0,Qt.AlignCenter); lock_layout.addSpacing(8); lock_layout.addWidget(unlock_btn,0,Qt.AlignCenter); lock_layout.addWidget(forgot_btn,0,Qt.AlignCenter)
        self.locked_page=locked; self.stack.addWidget(locked); self.setCentralWidget(self.stack)
    def _copy_row(self,layout,label,masked=False):
        lab=QLabel(label); lab.setObjectName('fieldLabel'); layout.addWidget(lab); row=QHBoxLayout(); field=QLineEdit(); field.setReadOnly(True)
        if masked: field.setEchoMode(QLineEdit.Password)
        btn=QPushButton('Copy'); btn.setObjectName('secondaryButton'); btn.clicked.connect(lambda _,w=field:self.copy(w.text())); row.addWidget(field,1); row.addWidget(btn); layout.addLayout(row); return field
    def _menus(self):
        self.protected_actions=[]
        menu=self.menuBar().addMenu('Vault')
        for label,fn in [('Settings…',self.settings_dialog),('Manage categories…',self.manage_categories),('Set up recovery questions…',self.recovery_setup),('Change master password…',self.change_master)]:
            a=QAction(label,self); a.triggered.connect(fn); menu.addAction(a); self.protected_actions.append(a)
        menu.addSeparator(); backup=QAction('Export encrypted backup / Excel…',self); backup.triggered.connect(self.backup); menu.addAction(backup); self.protected_actions.append(backup)
        restore=QAction('Restore encrypted backup…',self); restore.triggered.connect(self.restore_backup); menu.addAction(restore); self.protected_actions.append(restore)
        menu.addSeparator(); logout=QAction('Log out / Lock vault',self); logout.setShortcut('Ctrl+L'); logout.triggered.connect(self.lock); menu.addAction(logout); self.lock_action=logout
        exit_action=QAction('Exit application',self); exit_action.setShortcut('Ctrl+Q'); exit_action.triggered.connect(self.exit_application); menu.addAction(exit_action); self.exit_action=exit_action
        help_menu=self.menuBar().addMenu('Help')
        about=QAction('About Personal Password Vault',self); about.triggered.connect(self.show_about); help_menu.addAction(about); self.protected_actions.append(about)
    def _set_locked_ui(self, locked):
        """Make the locked state a real application-wide access boundary."""
        self._is_locked=locked
        if hasattr(self, 'main_page'):
            self.main_page.setEnabled(not locked)
        if hasattr(self, 'menuBar'):
            self.menuBar().setVisible(not locked)
        for action in getattr(self, 'protected_actions', []):
            action.setEnabled(not locked)
        if hasattr(self, 'lock_action'):
            self.lock_action.setEnabled(not locked)
        if hasattr(self, 'exit_action'):
            self.exit_action.setEnabled(True)
    def show_about(self):
        # Use a small custom dialog so the content has balanced, predictable
        # padding instead of the platform-dependent QMessageBox text layout.
        dialog = QDialog(self)
        dialog.setWindowTitle('About Personal Password Vault')
        dialog.setMinimumWidth(470)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(12)

        title = QLabel('<h2 style="margin:0;">Personal Password Vault</h2>')
        title.setTextFormat(Qt.RichText)
        layout.addWidget(title)

        details = QLabel(
            '<p><b>Version:</b> 1.0.5 (V8.7.2)</p>'
            '<p><b>Build date:</b> December 6, 2026</p>'
            '<p><b>Platform:</b> Windows</p>'
            '<p>A private, offline password manager. Your vault is encrypted and stored locally on this computer.</p>'
            '<hr>'
            '<p><b>Developer:</b> archer201977</p>'
            '<p>Questions, feedback, or suggestions? '
            '<a href="mailto:archer201977@gmail.com" style="color:#7CCBFF; text-decoration:none;">Email me</a>: '
            '<span style="color:#7CCBFF;">archer201977@gmail.com</span></p>'
            '<p><b>Support continued development</b><br>'
            'Enjoying the app? You can buy me a coffee by sending any amount via PayPal to '
            '<b>archer201977@gmail.com</b>. Every contribution is appreciated. Thank you!</p>'
        )
        details.setWordWrap(True)
        details.setTextFormat(Qt.RichText)
        details.setOpenExternalLinks(True)
        details.setTextInteractionFlags(Qt.TextBrowserInteraction)
        layout.addWidget(details)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(dialog.accept)
        layout.addWidget(buttons)
        dialog.exec()
    def _icon_path(self):
        base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent))
        return base / 'vault_icon.png'

    def _setup_tray(self):
        self.tray=QSystemTrayIcon(self)
        self.tray.setIcon(QIcon(str(self._icon_path())))
        self.tray.setToolTip('Personal Password Vault')
        tray_menu=QMenu()
        open_action=QAction('Open Vault',self); open_action.triggered.connect(self.show_from_tray); tray_menu.addAction(open_action)
        lock_action=QAction('Lock / Log out',self); lock_action.triggered.connect(self.lock); tray_menu.addAction(lock_action)
        tray_menu.addSeparator()
        quit_action=QAction('Exit',self); quit_action.triggered.connect(self.exit_application); tray_menu.addAction(quit_action)
        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(self._tray_activated)
        if self._tray_available: self.tray.show()
    def _tray_activated(self,reason):
        if reason == QSystemTrayIcon.Trigger: self.show_from_tray()
    def show_from_tray(self):
        self.show(); self.showNormal(); self.raise_(); self.activateWindow()
    def exit_application(self):
        if self.master:
            try: self.persist()
            except Exception as exc:
                QMessageBox.critical(self,'Could not exit',f'Your latest changes could not be saved.\n\n{exc}'); return
        self._really_exit=True
        if hasattr(self,'tray'): self.tray.hide()
        self.close()
        # Ensure Exit really terminates the Qt application rather than leaving
        # a hidden tray-owned event loop running.
        QApplication.instance().quit()
    def _style(self):
        dark=self.settings.get('theme','Dark')=='Dark'; accent=self.settings.get('accent','#7187ed')
        if dark: bg='#11151d'; panel='#1a202c'; side='#171d28'; fg='#e8edf7'; field='#111722'; border='#303b4e'; muted='#8f9aab'
        else: bg='#f3f5f9'; panel='#ffffff'; side='#e9edf4'; fg='#202938'; field='#ffffff'; border='#cbd3df'; muted='#667085'
        self.setStyleSheet(f'''QMainWindow,QWidget{{background:{bg};color:{fg};font-size:13px}} QLabel#brand{{color:{accent};font-size:20px;font-weight:800;letter-spacing:1px}} QLabel#muted{{color:{muted}}} QLabel#status{{color:#91e0b1;background:#1b3029;border:1px solid #2b5943;border-radius:12px;padding:7px 13px;font-size:11px;font-weight:700}} QLabel#pageTitle{{font-size:25px;font-weight:750}} QLabel#fieldLabel{{color:{muted};font-size:10px;font-weight:800;letter-spacing:1px}} QFrame#sidebar{{background:{side};border:1px solid {border};border-radius:13px}} QFrame#detailCard{{background:{panel};border:1px solid {border};border-radius:12px}} QLineEdit,QTextEdit,QListWidget,QComboBox{{background:{field};border:1px solid {border};border-radius:7px;padding:9px;color:{fg}}} QPushButton{{background:{accent};color:white;border:0;border-radius:7px;padding:9px 14px;font-weight:650}} QPushButton#secondaryButton{{background:{side};border:1px solid {border};color:{fg}}} QPushButton#dangerButton{{background:#7b303c;color:white}} QListWidget::item{{padding:2px 10px;border:0;border-radius:7px;outline:0}} QListWidget::item:selected{{background:{accent};color:white;border:0;outline:0}} QListWidget::item:focus{{border:0;outline:0}} QMenuBar{{background:{side};color:{fg}}} QMenu{{background:{side};color:{fg};border:1px solid {border};padding:5px 4px}} QMenu::item{{padding:8px 18px;margin:1px 3px;border-radius:4px;min-width:210px}} QMenu::item:selected{{background:{accent};color:white}} QMenu::separator{{height:1px;background:{border};margin:5px 8px}}''')
    def apply_settings(self): self.brand.setText(self.settings.get('vault_name','Personal Password Vault').upper()); self.subtitle.setText(self.settings.get('subtitle','')); self.setWindowTitle(self.settings.get('vault_name','Personal Password Vault')); self._style()
    def _attempt_unlock(self):
        password = self.unlock_input.text()
        if VAULT.exists() and not password:
            QMessageBox.warning(self, 'Password required', 'Enter your master password to unlock the vault.')
            self.unlock_input.setFocus()
            return
        self.unlock(close_on_cancel=False, password=password)

    def forgot_password(self):
        """Run recovery only when the user explicitly requests it."""
        if not VAULT.exists():
            QMessageBox.information(self, 'Recovery unavailable', 'There is no existing vault to recover yet.')
            return
        try:
            env = json.loads(VAULT.read_text('utf-8'))
            questions = env.get('recovery', {}).get('questions', [])
        except Exception:
            questions = []
        if len(questions) != 3:
            QMessageBox.warning(self, 'Recovery not configured', 'Recovery questions have not been configured for this vault. Without them, a forgotten master password cannot be reset. If you can still unlock the vault, open Vault → Set up recovery questions.')
            return

        answers = []
        for index, question in enumerate(questions, 1):
            answer, ok = QInputDialog.getText(self, f'Recovery question {index} of 3', question, QLineEdit.Password)
            if not ok:
                return
            if not answer.strip():
                QMessageBox.warning(self, 'Answer required', 'Please provide an answer to each recovery question.')
                return
            answers.append(answer)

        password_dialog = RecoveryPasswordDialog(self)
        if password_dialog.exec() != QDialog.Accepted:
            return
        new_password = password_dialog.value()
        try:
            self.entries, self.settings, self.recovery = recover(VAULT, answers, new_password)
            self.master = new_password
            self.unlock_input.clear()
            self._normalise_categories()
            self.apply_settings()
            self.status.setText('UNLOCKED  •  LOCAL')
            self.refresh()
            self.stack.setCurrentWidget(self.main_page)
            self._set_locked_ui(False)
            QMessageBox.information(self, 'Password reset', 'Your recovery answers were accepted and your master password has been reset.')
        except VaultError as exc:
            QMessageBox.critical(self, 'Recovery failed', f'The recovery answers were not accepted. Your vault has not been changed.\n\n{exc}')
            self.unlock_input.setFocus()

    def unlock(self, close_on_cancel=True, password=None):
        VAULT.parent.mkdir(parents=True, exist_ok=True)
        if not VAULT.exists():
            while True:
                pw, ok = QInputDialog.getText(
                    self, 'Create your vault',
                    'Create a master password (at least 12 characters):',
                    QLineEdit.Password
                )
                if not ok:
                    if close_on_cancel:
                        self.exit_application()
                    return False
                if len(pw) < 12:
                    QMessageBox.warning(self, 'Password too short', 'Use at least 12 characters.')
                    continue
                confirm, ok = QInputDialog.getText(
                    self, 'Confirm master password',
                    'Enter your master password again:',
                    QLineEdit.Password
                )
                if not ok:
                    if close_on_cancel:
                        self.exit_application()
                    return False
                if pw != confirm:
                    QMessageBox.warning(self, 'Passwords do not match', 'Please enter the same password in both fields.')
                    continue
                create(VAULT, pw)
                self.master = pw
                self.entries = []
                self.settings = {
                    'vault_name': 'Personal Password Vault',
                    'subtitle': 'Your private space for account credentials',
                    'theme': 'Dark', 'accent': '#7187ed',
                    'categories': list(DEFAULT_CATEGORIES)
                }
                self.recovery = None
                break
        else:
            pw = password
            if pw is None:
                pw, ok = QInputDialog.getText(
                    self, 'Unlock your vault',
                    'Enter your master password:',
                    QLineEdit.Password
                )
                if not ok:
                    return False
            try:
                self.entries, self.settings, self.recovery, _legacy = load(VAULT, pw)
                self.master = pw
            except VaultError:
                self.unlock_input.clear()
                QMessageBox.critical(
                    self, 'Unable to unlock',
                    'The master password is incorrect. Please try again, or use Forgot password? to start recovery.'
                )
                self.unlock_input.setFocus()
                return False

        # Recovery is mandatory. Existing vaults without recovery are allowed
        # to proceed only after the owner successfully configures it.
        if not self.recovery or len(self.recovery.get('questions', [])) != 3:
            if not self._require_recovery_setup():
                self.master = None
                self.entries = []
                self.recovery = None
                self.stack.setCurrentWidget(self.locked_page)
                self._set_locked_ui(True)
                return False

        self.unlock_input.clear()
        self._normalise_categories()
        self.apply_settings()
        self.status.setText('UNLOCKED  •  LOCAL')
        self.refresh()
        self.stack.setCurrentWidget(self.main_page)
        self._set_locked_ui(False)
        return True

    def _require_recovery_setup(self):
        while True:
            dialog = RecoverySetupDialog(self)
            dialog.setWindowTitle('Required: Set up account recovery')
            # Recovery cannot be skipped. Cancel/close leaves the vault locked.
            if not dialog.exec():
                QMessageBox.information(
                    self, 'Recovery setup required',
                    'You must finish setting up all three recovery questions before using this vault.'
                )
                return False
            questions, answers = dialog.values()
            try:
                self.recovery = setup_recovery(
                    VAULT, self.master, self.entries, self.settings,
                    questions, answers
                )
                QMessageBox.information(
                    self, 'Recovery setup complete',
                    'Your three recovery questions have been saved in your encrypted vault. '
                    'You can now use your password vault.'
                )
                return True
            except Exception as exc:
                QMessageBox.warning(self, 'Recovery setup incomplete', f'Your recovery setup was not saved. Please try again.\\n\\n{exc}')

    def _normalise_categories(self):
        # Keep the compact defaults while retaining any category names already
        # used by older vault entries, so no existing account becomes orphaned.
        saved=self.settings.get('categories')
        categories=list(saved) if isinstance(saved,list) else list(DEFAULT_CATEGORIES)
        for entry in self.entries:
            name=str(entry.get('category') or 'General').strip() or 'General'
            if not any(x.casefold()==name.casefold() for x in categories): categories.append(name)
        if not categories: categories=['General']
        self.settings['categories']=categories
        self._refresh_category_controls()
    def _refresh_category_controls(self):
        categories=self.settings.get('categories',DEFAULT_CATEGORIES)
        if hasattr(self,'filter'):
            current=self.filter.currentText(); self.filter.blockSignals(True); self.filter.clear(); self.filter.addItem('All accounts'); self.filter.addItems(categories)
            self.filter.setCurrentText(current if current in ['All accounts']+categories else 'All accounts'); self.filter.blockSignals(False)
        if hasattr(self,'items'): self.refresh()
    def manage_categories(self):
        old_categories=list(self.settings.get('categories',DEFAULT_CATEGORIES))
        old_entries=[dict(e) for e in self.entries]
        dialog=CategoryManagerDialog(self,old_categories)
        if not dialog.exec(): return
        try:
            # Apply all renames and transfers in memory, then write the complete
            # category/account change once through the vault's atomic encrypted save.
            for entry in self.entries:
                current=entry.get('category','General')
                if current in dialog.transfers:
                    entry['category']=dialog.transfers[current]
                elif current in dialog.renames:
                    entry['category']=dialog.renames[current]
            self.settings['categories']=dialog.categories
            self.persist()
            self._refresh_category_controls()
            QMessageBox.information(self,'Categories updated','Your category changes have been saved in the encrypted vault.')
        except Exception as exc:
            self.entries=old_entries
            self.settings['categories']=old_categories
            self._refresh_category_controls()
            QMessageBox.critical(self,'Could not save categories',f'No category changes were saved.\n\n{exc}')

    def persist(self):
        if self.master: save(VAULT,self.master,self.entries,self.settings,self.recovery)
    def refresh(self):
        if not hasattr(self,'items'): return
        prev=self.selected; query=self.search.text().strip().casefold(); cat=self.filter.currentText(); self.items.blockSignals(True); self.items.clear(); visible=[]
        # Search descriptive account fields, but deliberately do not search passwords.
        searchable_fields=('title','url','username','category','notes')
        for i,e in enumerate(self.entries):
            searchable_text=' '.join(str(e.get(k,'')) for k in searchable_fields).casefold()
            # A non-empty search is global: search across every category,
            # regardless of the currently selected category filter.
            if query:
                if query not in searchable_text:
                    continue
            elif cat != 'All accounts' and e.get('category', 'General') != cat:
                continue
            it=QListWidgetItem(f"{e.get('title') or 'Untitled account'}\n{e.get('username','')}"); it.setData(Qt.UserRole,i); self.items.addItem(it); visible.append(i)
        self.items.blockSignals(False)
        if prev in visible: self.items.setCurrentRow(visible.index(prev))
        elif self.items.count(): self.items.setCurrentRow(0)
        else: self.selected=None; self.clear_details()
    def select(self,row):
        if row<0: self.selected=None; self.clear_details(); return
        self.selected=self.items.item(row).data(Qt.UserRole); e=self.entries[self.selected]; self.title.setText(e.get('title') or 'Untitled account'); self.category.setText(e.get('category','General')); self.url.setText(e.get('url','')); self.username.setText(e.get('username','')); self.password.setText(e.get('password','')); self.password.setEchoMode(QLineEdit.Password); self.notes.setPlainText(e.get('notes',''))
    def clear_details(self):
        self.title.setText('Select an account'); self.category.setText('Choose an account from the list')
        for w in (self.url,self.username,self.password): w.clear()
        self.notes.clear()
    def copy(self,value):
        if not value:return
        QApplication.clipboard().setText(value); self.last_clipboard_value=value; self.clip_timer.start(30000); self.status.setText('COPIED  •  CLEARS IN 30 SEC')
    def clear_clipboard(self):
        if self.last_clipboard_value is not None and QApplication.clipboard().text()==self.last_clipboard_value: QApplication.clipboard().clear()
        self.last_clipboard_value=None
        if self.master:self.status.setText('UNLOCKED  •  LOCAL')
    def add(self):
        d=EntryDialog(self,categories=self.settings.get('categories',DEFAULT_CATEGORIES))
        if d.exec():
            data=d.data()
            if not any(data[k] for k in ('title','username','password')): QMessageBox.warning(self,'Empty entry','Enter an account name, username, or password.'); return
            self.entries.append(data); self.selected=len(self.entries)-1; self.persist(); self.refresh()
    def edit(self):
        if self.selected is None:return
        d=EntryDialog(self,self.entries[self.selected],self.settings.get('categories',DEFAULT_CATEGORIES))
        if d.exec(): self.entries[self.selected]=d.data(); self.persist(); self.refresh()
    def delete(self):
        if self.selected is not None and QMessageBox.question(self,'Delete account','Permanently delete this account?')==QMessageBox.Yes: del self.entries[self.selected]; self.selected=None; self.persist(); self.refresh()
    def settings_dialog(self):
        d=SettingsDialog(self,self.settings)
        if d.exec(): self.settings=d.data(); self.persist(); self.apply_settings()
    def recovery_setup(self):
        old=[]
        try: old=json.loads(VAULT.read_text('utf-8')).get('recovery',{}).get('questions',[])
        except Exception: pass
        d=RecoverySetupDialog(self,old)
        if d.exec():
            qs,ans=d.values()
            try: self.recovery=setup_recovery(VAULT,self.master,self.entries,self.settings,qs,ans); QMessageBox.information(self,'Recovery configured','Your recovery questions are saved. Keep your answers private and memorable. Anyone who knows all three answers may be able to reset your master password.')
            except VaultError as e: QMessageBox.warning(self,'Could not save recovery',str(e))
    def change_master(self):
        old,ok=QInputDialog.getText(self,'Change master password','Current master password:',QLineEdit.Password)
        if not ok:return
        if old!=self.master: QMessageBox.warning(self,'Incorrect password','Current master password is incorrect.'); return
        new,ok=QInputDialog.getText(self,'Change master password','New master password (12+ characters):',QLineEdit.Password)
        if not ok:return
        if len(new)<12: QMessageBox.warning(self,'Too short','Use at least 12 characters.'); return
        confirm,ok=QInputDialog.getText(self,'Confirm new password','Enter it again:',QLineEdit.Password)
        if not ok or new!=confirm: QMessageBox.warning(self,'Mismatch','Passwords did not match.'); return
        try: change_password(VAULT,self.master,new); self.master=new; QMessageBox.information(self,'Password changed','Your master password has been updated.')
        except VaultError as e: QMessageBox.critical(self,'Could not change password',str(e))
    def backup(self):
        if not VAULT.exists():return
        path, selected_filter = QFileDialog.getSaveFileName(
            self, 'Export vault data', 'vault-backup.pvlt',
            'Encrypted vault backup (*.pvlt);;Excel workbook (*.xlsx)'
        )
        if not path:
            return

        if selected_filter.startswith('Excel workbook') or path.lower().endswith('.xlsx'):
            if not path.lower().endswith('.xlsx'):
                path += '.xlsx'
            warning = QMessageBox.warning(
                self, 'Export readable Excel file?',
                'This Excel file will contain your usernames and passwords in readable form. '
                'It will NOT be encrypted by the vault. Anyone who can open or copy the file '
                'can read your credentials. Store it securely and delete it when no longer needed.\\n\\n'
                'Do you want to continue?',
                QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel
            )
            if warning != QMessageBox.Yes:
                return
            try:
                self.export_excel(path)
            except Exception as exc:
                QMessageBox.critical(self, 'Excel export failed', f'Could not create the Excel file.\\n\\n{exc}')
                return
            QMessageBox.information(
                self, 'Excel export complete',
                f'Your readable Excel export was created successfully:\\n{path}\\n\\n'
                'Remember: this file contains unencrypted credentials.'
            )
            return

        if not path.lower().endswith('.pvlt'):
            path += '.pvlt'
        try:
            shutil.copy2(VAULT,path)
        except OSError as exc:
            QMessageBox.critical(self, 'Backup export failed', f'Could not export the encrypted backup.\\n\\n{exc}')
            return
        QMessageBox.information(self,'Backup exported','Your encrypted .pvlt backup is ready. Keep it somewhere safe.')

    def export_excel(self, path):
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = 'Password Vault'
        headers = ['Account', 'Website URL', 'Username / Email', 'Password', 'Category', 'Notes']
        sheet.append(headers)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='273449')
            cell.alignment = Alignment(vertical='center')
        sheet.row_dimensions[1].height = 24

        # Force all exported values to text so entries beginning with "=" are not
        # interpreted as spreadsheet formulas.
        for entry in self.entries:
            values = [
                entry.get('title', ''), entry.get('url', ''),
                entry.get('username', ''), entry.get('password', ''),
                entry.get('category', 'General'), entry.get('notes', '')
            ]
            row = sheet.max_row + 1
            for col, value in enumerate(values, start=1):
                cell = sheet.cell(row=row, column=col)
                cell.value = '' if value is None else str(value)
                cell.data_type = 's'
                cell.number_format = '@'
                cell.alignment = Alignment(vertical='top', wrap_text=(col == 6))

        widths = [28, 38, 32, 30, 20, 48]
        for index, width in enumerate(widths, start=1):
            sheet.column_dimensions[get_column_letter(index)].width = width
        sheet.freeze_panes = 'A2'
        sheet.auto_filter.ref = sheet.dimensions
        sheet.sheet_view.showGridLines = False

        workbook.save(path)
    def restore_backup(self):
        path, _ = QFileDialog.getOpenFileName(
            self, 'Select encrypted vault backup', str(Path.home()), 'Encrypted vault (*.pvlt);;All files (*.*)'
        )
        if not path:
            return
        backup_path = Path(path)
        if backup_path.resolve() == VAULT.resolve():
            QMessageBox.information(self, 'Already using this file', 'That is the currently active vault file.')
            return

        backup_password, ok = QInputDialog.getText(
            self, 'Verify backup', 'Enter the master password that was active when this backup was created:',
            QLineEdit.Password
        )
        if not ok:
            return
        try:
            # Validate/decrypt before changing the current vault.
            restored_entries, restored_settings, restored_recovery, _legacy = load(backup_path, backup_password)
        except (VaultError, OSError) as exc:
            QMessageBox.critical(self, 'Backup could not be opened',
                                 f'The backup was not restored.\n\n{exc}')
            return

        answer = QMessageBox.question(
            self, 'Confirm restore',
            f'Restore {len(restored_entries)} account(s) from this backup?\n\n'
            'Your current vault will be replaced. A safety copy will be created automatically.',
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel
        )
        if answer != QMessageBox.Yes:
            return

        try:
            # Keep a timestamped copy of the current encrypted vault before replacement.
            from datetime import datetime
            stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
            safety_path = VAULT.with_name(f'vault-before-restore-{stamp}.pvlt')
            shutil.copy2(VAULT, safety_path)

            # Stage the validated backup beside the vault, then atomically replace it.
            staged = VAULT.with_suffix('.restore.tmp')
            shutil.copy2(backup_path, staged)
            os.replace(staged, VAULT)

            self.entries = restored_entries
            self.settings = restored_settings
            self.recovery = restored_recovery
            self.master = backup_password
            self.selected = None
            self.apply_settings()
            self.refresh()
            QMessageBox.information(
                self, 'Backup restored',
                f'Your backup has been restored successfully.\n\n'
                f'Safety copy of the previous vault:\n{safety_path}\n\n'
                'The restored vault uses the master password that was active when the backup was created.'
            )
        except OSError as exc:
            try:
                staged = VAULT.with_suffix('.restore.tmp')
                if staged.exists():
                    staged.unlink()
            except OSError:
                pass
            QMessageBox.critical(self, 'Restore failed', f'Your backup could not be installed.\n\n{exc}')

    def lock(self):
        if self._is_locked:
            return
        if self.master:
            try: self.persist()
            except Exception as exc:
                QMessageBox.critical(self,'Could not lock vault',f'Your latest changes could not be saved. The vault will remain open.\n\n{exc}'); return
        self.clip_timer.stop(); self.clear_clipboard()
        self.entries=[]; self.master=None; self.recovery=None; self.selected=None
        if hasattr(self, 'unlock_input'): self.unlock_input.clear()
        self.items.clear(); self.clear_details(); self.search.clear()
        self.status.setText('LOCKED')
        self.stack.setCurrentWidget(self.locked_page)
        self.setWindowTitle('Personal Password Vault — Locked')
        self._set_locked_ui(True)
    def closeEvent(self,event):
        if not self._really_exit:
            if self._tray_available:
                event.ignore(); self.hide()
                if not self._tray_notice_shown:
                    self._tray_notice_shown=True
                    self.tray.showMessage('Personal Password Vault','The app is still running in the system tray. Use the tray icon to reopen, lock, or exit.',QSystemTrayIcon.Information,3000)
            else:
                event.ignore(); self.hide()
            return
        self.clip_timer.stop(); self.clear_clipboard(); self.entries=[]; self.master=None
        if hasattr(self,'tray'): self.tray.hide()
        event.accept()
