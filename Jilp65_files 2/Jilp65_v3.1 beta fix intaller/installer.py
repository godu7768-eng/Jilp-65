import sys, os, shutil, subprocess, time, json
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QMessageBox, QCheckBox, QFileDialog, QLineEdit, QTextEdit,
    QStackedWidget, QWidget, QFrame, QRadioButton, QComboBox
)

DEFAULT_DIR = os.path.join(os.environ["LOCALAPPDATA"], "Jilp65")
DESKTOP = os.path.join(os.environ["USERPROFILE"], "Desktop")
START_MENU = os.path.join(os.environ["APPDATA"], "Microsoft", "Windows", "Start Menu", "Programs")

PYTHON_STYLE = """
QDialog { background: #ffffff; color: #202020; font-family: 'Segoe UI'; }
QFrame#header { background: #ffffff; border-bottom: 1px solid #e0e0e0; }
QFrame#sidebar { background: #f5f5f5; border-right: 1px solid #e0e0e0; }
QFrame#footer { background: #f0f0f0; border-top: 1px solid #e0e0e0; }
QLabel { color: #202020; }
QLabel#title { font-size: 20px; font-weight: 600; color: #202020; }
QLabel#subtitle { font-size: 13px; color: #606060; }
QLabel#step { font-size: 13px; color: #404040; font-weight: 600; }
QPushButton { background: #f0f0f0; color: #202020; border: 1px solid #c0c0c0;
    border-radius: 4px; padding: 6px 18px; font-size: 13px; min-width: 85px; }
QPushButton:hover { background: #e8e8e8; border-color: #0078d4; }
QPushButton:default { border: 2px solid #0078d4; background: #e8f2fc; }
QPushButton:disabled { background: #f8f8f8; color: #a0a0a0; border-color: #e0e0e0; }
QLineEdit { background: #ffffff; color: #202020; border: 1px solid #c0c0c0;
    border-radius: 4px; padding: 6px 10px; font-size: 13px; }
QLineEdit:focus { border: 1px solid #0078d4; }
QProgressBar { border: 1px solid #c0c0c0; border-radius: 4px; background: #ffffff;
    height: 22px; text-align: center; color: #202020; font-size: 12px; }
QProgressBar::chunk { background: #0078d4; border-radius: 3px; }
QCheckBox { color: #202020; spacing: 8px; }
QTextEdit { background: #ffffff; color: #404040; border: 1px solid #c0c0c0;
    border-radius: 4px; font-family: 'Consolas'; font-size: 11px; padding: 6px; }
QRadioButton { color: #202020; spacing: 8px; }
QComboBox { background: #ffffff; color: #202020; border: 1px solid #c0c0c0;
    border-radius: 4px; padding: 6px 10px; font-size: 13px; }
QComboBox QAbstractItemView { background: #ffffff; color: #202020;
    selection-background-color: #0078d4; selection-color: white; }
"""

def find_file(name):
    candidates = []
    try:
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), name))
    except Exception:
        pass
    candidates.append(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), name))
    candidates.append(os.path.join(os.getcwd(), name))
    if hasattr(sys, "_MEIPASS"):
        candidates.append(os.path.join(sys._MEIPASS, name))
    for c in candidates:
        if os.path.exists(c):
            return c
    return None

class InstallWorker(QThread):
    progress = pyqtSignal(int, str)
    log = pyqtSignal(str)
    finished_ok = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self, target_dir, lang, arch):
        super().__init__()
        self.target_dir = target_dir
        self.lang = lang
        self.arch = arch

    def run(self):
        try:
            self.progress.emit(5, "Подготовка...")
            time.sleep(0.4)
            self.progress.emit(10, "Создание папки установки...")
            os.makedirs(self.target_dir, exist_ok=True)
            time.sleep(0.4)
            self.progress.emit(20, "Копирование main.py...")
            src_main = find_file("main.py")
            if not src_main:
                raise FileNotFoundError("main.py не найден рядом с установщиком!")
            dst_main = os.path.join(self.target_dir, "main.py")
            shutil.copy2(src_main, dst_main)
            self.log.emit(f"✅ main.py → {dst_main}")
            time.sleep(0.4)
            self.progress.emit(35, "Копирование иконки...")
            src_icon = find_file("icon.ico")
            dst_icon = os.path.join(self.target_dir, "icon.ico")
            if src_icon:
                shutil.copy2(src_icon, dst_icon)
                self.log.emit(f"✅ icon.ico → {dst_icon}")
            else:
                self.log.emit("⚠️ icon.ico не найден")
            time.sleep(0.4)
            self.progress.emit(50, "Создание ярлыков...")
            pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = sys.executable
            self._shortcut(os.path.join(DESKTOP, "Jilp 65.lnk"), dst_main, dst_icon, pythonw)
            self.log.emit("✅ Ярлык на рабочем столе")
            os.makedirs(os.path.join(START_MENU, "Jilp 65"), exist_ok=True)
            self._shortcut(os.path.join(START_MENU, "Jilp 65", "Jilp 65.lnk"), dst_main, dst_icon, pythonw)
            self.log.emit("✅ Ярлык в меню Пуск")
            time.sleep(0.4)
            self.progress.emit(65, "Сохранение настроек...")
            with open(os.path.join(self.target_dir, "config.json"), "w", encoding="utf-8") as f:
                json.dump({"lang": self.lang, "arch": self.arch}, f, ensure_ascii=False)
            self.log.emit(f"⚙️ config.json ({self.lang}, {self.arch})")
            time.sleep(0.4)
            self.progress.emit(80, "Проверка установки...")
            test = subprocess.run(
                [sys.executable, "-c",
                 f"import sys; sys.path.insert(0, r'{self.target_dir}'); import main"],
                capture_output=True, text=True, timeout=15)
            if test.returncode != 0:
                raise RuntimeError(test.stderr[-500:])
            self.log.emit("✅ Проверка пройдена")
            time.sleep(0.4)
            self.progress.emit(100, "Установка завершена!")
            self.finished_ok.emit()
        except Exception as e:
            self.failed.emit(str(e))

    def _shortcut(self, path, target_main, icon, pythonw):
        ps = (f'$ws = New-Object -ComObject WScript.Shell; '
              f'$s = $ws.CreateShortcut("{path}"); '
              f'$s.TargetPath = "{pythonw}"; '
              f'$s.Arguments = \'"{target_main}"\'; '
              f'$s.WorkingDirectory = "{self.target_dir}"; '
              f'$s.Description = "Jilp 65 Browser"; ')
        if os.path.exists(icon):
            ps += f'$s.IconLocation = "{icon},0"; '
        ps += '$s.Save()'
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)


class InstallerWizard(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Jilp 65 Setup")
        self.setFixedSize(780, 520)
        self.setStyleSheet(PYTHON_STYLE)
        self.target_dir = DEFAULT_DIR
        self.lang = "Русский"
        self.arch = "x64"

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame(); header.setObjectName("header"); header.setFixedHeight(80)
        hl = QHBoxLayout(header); hl.setContentsMargins(24, 12, 24, 12)
        tb = QVBoxLayout()
        self.title_label = QLabel("Добро пожаловать в установку Jilp 65")
        self.title_label.setObjectName("title")
        self.subtitle_label = QLabel("Установка Jilp 65 на ваш компьютер")
        self.subtitle_label.setObjectName("subtitle")
        tb.addWidget(self.title_label); tb.addWidget(self.subtitle_label)
        hl.addLayout(tb); hl.addStretch()
        root.addWidget(header)

        body = QHBoxLayout(); body.setContentsMargins(0, 0, 0, 0); body.setSpacing(0)
        sidebar = QFrame(); sidebar.setObjectName("sidebar"); sidebar.setFixedWidth(190)
        sl = QVBoxLayout(sidebar); sl.setContentsMargins(20, 20, 20, 20); sl.setSpacing(14)
        logo = QLabel("Jilp 65 - Setup new browser")
        logo.setStyleSheet("font-size: 15px; font-weight: bold; color: #0078d4;")
        logo.setWordWrap(True)
        sl.addWidget(logo)
        steps = ["1. Добро пожаловать", "2. Соглашение", "3. Папка установки",
                 "4. Язык", "5. Установка", "6. Завершение"]
        self.step_labels = []
        for s in steps:
            lbl = QLabel(s); lbl.setObjectName("step")
            self.step_labels.append(lbl); sl.addWidget(lbl)
        sl.addStretch()
        body.addWidget(sidebar)

        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        self.stack.addWidget(self._page_welcome())
        self.stack.addWidget(self._page_license())
        self.stack.addWidget(self._page_folder())
        self.stack.addWidget(self._page_lang())
        self.stack.addWidget(self._page_progress())
        self.stack.addWidget(self._page_finish())
        root.addLayout(body, 1)

        footer = QFrame(); footer.setObjectName("footer"); footer.setFixedHeight(56)
        fl = QHBoxLayout(footer); fl.setContentsMargins(24, 8, 24, 8); fl.setSpacing(8)
        fl.addStretch()
        self.btn_back = QPushButton("< Назад"); self.btn_back.clicked.connect(self._back)
        self.btn_next = QPushButton("Далее >"); self.btn_next.setDefault(True)
        self.btn_next.clicked.connect(self._next)
        self.btn_cancel = QPushButton("Отмена"); self.btn_cancel.clicked.connect(self.reject)
        fl.addWidget(self.btn_back); fl.addWidget(self.btn_next); fl.addWidget(self.btn_cancel)
        root.addWidget(footer)
        self._update_step(0)

    def _page_welcome(self):
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(36, 30, 36, 30); lay.setSpacing(16)
        h = QLabel("Добро пожаловать в установку Jilp 65")
        h.setStyleSheet("font-size: 18px; font-weight: bold; color: #0078d4;")
        lay.addWidget(h)
        t = QLabel("Этот мастер установит браузер Jilp 65 на ваш компьютер.\n\n"
                   "Нажмите «Далее», чтобы продолжить, или «Отмена», чтобы выйти.")
        t.setWordWrap(True); lay.addWidget(t); lay.addStretch()
        return w

    def _page_license(self):
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(36, 30, 36, 30); lay.setSpacing(14)
        h = QLabel("Лицензионное соглашение")
        h.setStyleSheet("font-size: 18px; font-weight: bold; color: #0078d4;")
        lay.addWidget(h)
        te = QTextEdit(); te.setReadOnly(True)
        te.setPlainText(
            "ЛИЦЕНЗИОННОЕ СОГЛАШЕНИЕ ПОЛЬЗОВАТЕЛЯ JILP 65\n\n"
            "1. Устанавливая Jilp 65, вы соглашаетесь с условиями.\n"
            "2. Браузер предоставляется «как есть».\n"
            "3. Все данные хранятся локально.\n"
            "4. Разрешается личное и коммерческое использование.\n"
            "5. Разработчик не несёт ответственности за сбои.\n"
        )
        lay.addWidget(te, 1)
        self.cb_agree = QCheckBox("Я принимаю условия соглашения")
        self.cb_agree.stateChanged.connect(self._on_agree)
        lay.addWidget(self.cb_agree)
        return w

    def _page_folder(self):
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(36, 30, 36, 30); lay.setSpacing(14)
        h = QLabel("Выберите папку установки")
        h.setStyleSheet("font-size: 18px; font-weight: bold; color: #0078d4;")
        lay.addWidget(h)
        lay.addWidget(QLabel("Jilp 65 будет установлен в указанную папку:"))
        row = QHBoxLayout()
        self.dir_edit = QLineEdit(DEFAULT_DIR)
        row.addWidget(self.dir_edit, 1)
        b = QPushButton("Обзор..."); b.clicked.connect(self._browse)
        row.addWidget(b); lay.addLayout(row)
        lay.addWidget(QLabel("Разрядность:"))
        ar = QHBoxLayout()
        self.rb_x64 = QRadioButton("x64 (рекомендуется)"); self.rb_x64.setChecked(True)
        self.rb_x32 = QRadioButton("x32 (совместимость)")
        ar.addWidget(self.rb_x64); ar.addWidget(self.rb_x32); ar.addStretch()
        lay.addLayout(ar)
        hint = QLabel("Для Windows 10/11 рекомендуется x64.")
        hint.setStyleSheet("color: #606060; font-size: 12px;")
        lay.addWidget(hint); lay.addStretch()
        return w

    def _page_lang(self):
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(36, 30, 36, 30); lay.setSpacing(14)
        h = QLabel("Выберите язык интерфейса")
        h.setStyleSheet("font-size: 18px; font-weight: bold; color: #0078d4;")
        lay.addWidget(h)
        lay.addWidget(QLabel("Язык:"))
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["Русский", "English", "Українська", "Deutsch", "Español"])
        lay.addWidget(self.lang_combo)
        hint = QLabel("Язык можно изменить позже в настройках.")
        hint.setStyleSheet("color: #606060; font-size: 12px;")
        lay.addWidget(hint); lay.addStretch()
        return w

    def _page_progress(self):
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(36, 30, 36, 30); lay.setSpacing(12)
        h = QLabel("Установка Jilp 65...")
        h.setStyleSheet("font-size: 18px; font-weight: bold; color: #0078d4;")
        lay.addWidget(h)
        self.status_label = QLabel("Подготовка...")
        self.status_label.setStyleSheet("color: #404040;")
        lay.addWidget(self.status_label)
        self.progress = QProgressBar(); self.progress.setValue(0)
        lay.addWidget(self.progress)
        self.log_box = QTextEdit(); self.log_box.setReadOnly(True); self.log_box.setFixedHeight(120)
        self.log_box.setPlainText("Ожидание...")
        lay.addWidget(self.log_box)
        return w

    def _page_finish(self):
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(36, 30, 36, 30); lay.setSpacing(16)
        h = QLabel("Установка завершена!")
        h.setStyleSheet("font-size: 18px; font-weight: bold; color: #0078d4;")
        lay.addWidget(h)
        lbl = QLabel("Jilp 65 успешно установлен.\nЯрлык появился на Рабочем столе и в меню Пуск.")
        lbl.setWordWrap(True); lay.addWidget(lbl)
        self.cb_run = QCheckBox("Запустить Jilp 65"); self.cb_run.setChecked(True)
        lay.addWidget(self.cb_run); lay.addStretch()
        return w

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Выбери папку", self.dir_edit.text())
        if d: self.dir_edit.setText(os.path.join(d, "Jilp65"))

    def _on_agree(self):
        if self.stack.currentIndex() == 1:
            self.btn_next.setEnabled(self.cb_agree.isChecked())

    def _update_step(self, idx):
        self.stack.setCurrentIndex(idx)
        self.btn_back.setEnabled(0 < idx < 4)
        if idx == 0: self.btn_next.setText("Далее >"); self.btn_next.setEnabled(True)
        elif idx == 1: self.btn_next.setText("Далее >"); self.btn_next.setEnabled(self.cb_agree.isChecked())
        elif idx == 2: self.btn_next.setText("Далее >"); self.btn_next.setEnabled(True)
        elif idx == 3: self.btn_next.setText("Установить"); self.btn_next.setEnabled(True)
        elif idx == 4:
            self.btn_next.setText(""); self.btn_next.setEnabled(False)
            self.btn_back.setEnabled(False); self.btn_cancel.setEnabled(False)
        elif idx == 5:
            self.btn_next.setText("Завершить"); self.btn_next.setEnabled(True)
            self.btn_back.setEnabled(False); self.btn_cancel.setEnabled(False)
        for i, lbl in enumerate(self.step_labels):
            if i == idx: lbl.setStyleSheet("font-size:13px;color:#0078d4;font-weight:bold;")
            elif i < idx: lbl.setStyleSheet("font-size:13px;color:#404040;")
            else: lbl.setStyleSheet("font-size:13px;color:#a0a0a0;")

    def _back(self):
        i = self.stack.currentIndex()
        if i > 0: self._update_step(i - 1)

    def _next(self):
        i = self.stack.currentIndex()
        if i == 0: self._update_step(1)
        elif i == 1:
            if not self.cb_agree.isChecked(): return
            self._update_step(2)
        elif i == 2:
            self.target_dir = self.dir_edit.text().strip() or DEFAULT_DIR
            self.arch = "x64" if self.rb_x64.isChecked() else "x32"
            self._update_step(3)
        elif i == 3:
            self.lang = self.lang_combo.currentText()
            self._update_step(4)
            self._start_install()
        elif i == 5:
            if self.cb_run.isChecked(): self._launch_browser()
            self.accept()

    def _start_install(self):
        self.worker = InstallWorker(self.target_dir, self.lang, self.arch)
        self.worker.progress.connect(self._on_progress)
        self.worker.log.connect(self.log_box.append)
        self.worker.finished_ok.connect(self._on_ok)
        self.worker.failed.connect(self._on_fail)
        self.worker.start()

    def _on_progress(self, pct, text):
        self.progress.setValue(pct); self.status_label.setText(text)

    def _on_ok(self): self._update_step(5)

    def _on_fail(self, msg):
        self.status_label.setText("Ошибка")
        QMessageBox.critical(self, "Ошибка", f"Установка не удалась:\n\n{msg}")
        self.btn_cancel.setEnabled(True); self.btn_back.setEnabled(True)

    def _launch_browser(self):
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.exists(pythonw): pythonw = sys.executable
        main_py = os.path.join(self.target_dir, "main.py")
        try: subprocess.Popen([pythonw, main_py], cwd=self.target_dir)
        except Exception as e: QMessageBox.warning(self, "Ошибка запуска", str(e))

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Jilp65_Setup_x32-x64")
    app.setStyleSheet(PYTHON_STYLE)
    InstallerWizard().exec()
    sys.exit(0)

if __name__ == "__main__":
    main()