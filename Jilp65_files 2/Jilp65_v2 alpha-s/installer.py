import sys, os, json, random, string, zipfile, subprocess
from PyQt6.QtCore import Qt, QUrl, QSize
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import (QApplication, QMainWindow, QDialog, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QTabWidget, QToolBar, QStatusBar, QFrame,
    QMessageBox, QListWidget, QListWidgetItem, QDockWidget, QWidget, QFileDialog,
    QProgressBar, QCheckBox, QTextEdit, QMenu)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (QWebEngineProfile, QWebEngineSettings,
    QWebEngineDownloadRequest, QWebEnginePage)

BASE_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
DATA_DIR = os.path.join(BASE_DIR, "data")
DL_DIR = os.path.join(DATA_DIR, "downloads")
EXT_DIR = os.path.join(DATA_DIR, "extensions")
ID_FILE = os.path.join(DATA_DIR, "current_id.json")
EXT_FILE = os.path.join(DATA_DIR, "extensions.json")
os.makedirs(DL_DIR, exist_ok=True)
os.makedirs(EXT_DIR, exist_ok=True)
DESKTOP = os.path.join(os.environ["USERPROFILE"], "Desktop")

def generate_id():
    return (random.choice(string.ascii_uppercase) + random.choice("123456789")
            + random.choice(string.ascii_lowercase) + random.choice(string.ascii_uppercase)
            + random.choice(string.ascii_lowercase))

def get_or_create_id():
    if os.path.exists(ID_FILE):
        with open(ID_FILE, "r", encoding="utf-8") as f:
            return json.load(f)["id"]
    uid = generate_id()
    with open(ID_FILE, "w", encoding="utf-8") as f:
        json.dump({"id": uid}, f)
    return uid

CATALOG = [
    {"name": "AdBlock Lite", "desc": "Блокирует рекламу.", "icon": "🛡", "type": "blocker"},
    {"name": "Dark Reader", "desc": "Тёмная тема для сайтов.", "icon": "🌙", "type": "theme"},
    {"name": "Jilp Notes", "desc": "Заметки на боковой панели.", "icon": "📝", "type": "notes"},
    {"name": "Screenshot Tool", "desc": "Скриншот страницы.", "icon": "📸", "type": "screenshot"},
    {"name": "Password Vault", "desc": "Локальное хранилище паролей.", "icon": "🔐", "type": "vault"},
    {"name": "VPN Lite", "desc": "Быстрое подключение VPN.", "icon": "🌍", "type": "vpn"},
]

def load_exts():
    if not os.path.exists(EXT_FILE): return []
    with open(EXT_FILE, "r", encoding="utf-8") as f: return json.load(f)

def save_exts(exts):
    with open(EXT_FILE, "w", encoding="utf-8") as f:
        json.dump(exts, f, ensure_ascii=False, indent=2)

# ---------- СТИЛЬ CHROME ----------
CHROME_STYLE = """
QMainWindow { background: #202124; }
QDialog { background: #202124; color: #e8eaed; font-family: 'Segoe UI'; }
QTabWidget::pane { border: none; background: #ffffff; }
QTabBar { background: #202124; }
QTabBar::tab {
    background: #292a2d; color: #9aa0a6; padding: 8px 14px;
    border-top-left-radius: 8px; border-top-right-radius: 8px;
    margin-right: 2px; margin-top: 4px; min-width: 140px;
    font-size: 12px;
}
QTabBar::tab:selected { background: #35363a; color: #e8eaed; }
QTabBar::tab:hover:!selected { background: #303134; }
QLineEdit {
    background: #35363a; color: #e8eaed; border: 1px solid #5f6368;
    border-radius: 18px; padding: 7px 14px; font-size: 13px;
}
QLineEdit:focus { border: 1px solid #8ab4f8; background: #35363a; }
QToolBar {
    background: #202124; border: none; spacing: 2px; padding: 4px;
    border-bottom: 1px solid #3c4043;
}
QToolBar QToolButton {
    color: #e8eaed; background: transparent; border-radius: 16px;
    padding: 6px; font-size: 16px;
}
QToolBar QToolButton:hover { background: #3c4043; }
QStatusBar {
    background: #202124; color: #9aa0a6; border-top: 1px solid #3c4043;
    font-size: 11px;
}
QListWidget {
    background: #292a2d; color: #e8eaed; border-radius: 8px;
    padding: 4px; border: 1px solid #3c4043;
}
QListWidget::item { padding: 8px; border-radius: 4px; margin: 2px; }
QListWidget::item:selected { background: #3c4043; color: #8ab4f8; }
QLabel { color: #e8eaed; }
QPushButton {
    background: #1a73e8; color: white; border-radius: 16px;
    padding: 8px 20px; font-weight: 500; font-size: 13px; border: none;
}
QPushButton:hover { background: #1b66c9; }
QPushButton:disabled { background: #3c4043; color: #5f6368; }
QProgressBar {
    border: 1px solid #3c4043; border-radius: 8px; background: #292a2d;
    height: 18px; text-align: center; color: #e8eaed; font-size: 11px;
}
QProgressBar::chunk { background: #8ab4f8; border-radius: 7px; }
QCheckBox { color: #9aa0a6; }
QTextEdit {
    background: #292a2d; color: #9aa0a6; border: 1px solid #3c4043;
    border-radius: 8px; font-family: 'Consolas'; font-size: 12px;
}
QMenu { background: #292a2d; color: #e8eaed; border: 1px solid #3c4043; }
QMenu::item:selected { background: #3c4043; }
"""

# ---------- ЗАГРУЗКА ----------
class DownloadItem(QFrame):
    def __init__(self, request):
        super().__init__()
        self.request = request
        self.setStyleSheet("""
            QFrame { background:#292a2d; border-radius:8px; padding:8px; border:1px solid #3c4043; }
            QLabel { color:#e8eaed; }
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(4)
        self.name_label = QLabel(os.path.basename(request.downloadFileName()))
        self.name_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        lay.addWidget(self.name_label)
        self.progress = QProgressBar(); self.progress.setValue(0)
        lay.addWidget(self.progress)
        row = QHBoxLayout()
        self.status_label = QLabel("Ожидание...")
        self.status_label.setStyleSheet("color:#9aa0a6; font-size:11px;")
        row.addWidget(self.status_label, 1)
        self.btn_open = QPushButton("📂"); self.btn_open.setFixedSize(34, 26)
        self.btn_open.clicked.connect(self._open_folder); self.btn_open.setVisible(False)
        row.addWidget(self.btn_open)
        self.btn_cancel = QPushButton("✖"); self.btn_cancel.setFixedSize(34, 26)
        self.btn_cancel.setStyleSheet("background:#d93025;")
        self.btn_cancel.clicked.connect(lambda: self.request.cancel())
        row.addWidget(self.btn_cancel)
        lay.addLayout(row)
        request.receivedBytesChanged.connect(self._on_progress)
        request.finished.connect(self._on_finished)

    def _on_progress(self):
        total = self.request.totalBytes(); got = self.request.receivedBytes()
        pct = int(got / total * 100) if total > 0 else 0
        self.progress.setValue(pct)
        self.status_label.setText(f"{pct}%  •  {got/1024/1024:.1f} МБ")

    def _on_finished(self):
        st = self.request.state()
        if st == QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
            self.progress.setValue(100)
            self.status_label.setText("✅ Готово")
            self.btn_cancel.setVisible(False); self.btn_open.setVisible(True)
        elif st == QWebEngineDownloadRequest.DownloadState.DownloadCancelled:
            self.status_label.setText("❌ Отменено")
            self.btn_cancel.setVisible(False)
        else:
            self.status_label.setText("⚠️ Ошибка")

    def _open_folder(self):
        subprocess.Popen(["explorer", "/select,",
            os.path.join(self.request.downloadDirectory(), self.request.downloadFileName())])

# ---------- ОКНО БРАУЗЕРА ----------
class BrowserWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.user_id = get_or_create_id()
        self.setWindowTitle(f"Jilp 65 — {self.user_id}")
        self.resize(1360, 860)
        self.setStyleSheet(CHROME_STYLE)

        icon_path = os.path.join(BASE_DIR, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.profile = QWebEngineProfile("Jilp65Profile", self)
        self.profile.setPersistentStoragePath(os.path.join(DATA_DIR, "storage"))
        self.profile.setCachePath(os.path.join(DATA_DIR, "cache"))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.AllowPersistentCookies)
        s = self.profile.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        self.profile.downloadRequested.connect(self._on_download)

        central = QWidget(); self.setCentralWidget(central)
        root = QVBoxLayout(central); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)

        # тулбар Chrome
        tb = QToolBar("Навигация"); tb.setMovable(False)
        root.addWidget(tb)
        for text, tip, slot in [
            ("←", "Назад", lambda: self.current().back()),
            ("→", "Вперёд", lambda: self.current().forward()),
            ("⟳", "Обновить", lambda: self.current().reload()),
            ("🏠", "Домой", lambda: self.current().setHtml(self._home_html())),
        ]:
            a = QAction(text, self); a.setToolTip(tip); a.triggered.connect(slot); tb.addAction(a)

        self.urlbar = QLineEdit()
        self.urlbar.setPlaceholderText("Поиск в Google или введите URL")
        self.urlbar.returnPressed.connect(self._navigate)
        self.urlbar.setMinimumWidth(600)
        tb.addWidget(self.urlbar)

        for text, tip, slot in [
            ("＋", "Новая вкладка", lambda: self.new_tab("jilp://home")),
            ("⬇", "Загрузки", self._show_downloads),
            ("🧩", "Расширения", self._show_extensions),
            ("🛒", "Магазин", self._show_store),
            ("📌", "Ярлык", self._create_shortcut),
        ]:
            a = QAction(text, self); a.setToolTip(tip); a.triggered.connect(slot); tb.addAction(a)

        # профиль (ID) справа
        profile_btn = QPushButton(self.user_id[0])
        profile_btn.setFixedSize(32, 32)
        profile_btn.setStyleSheet("""
            QPushButton { background:#1a73e8; border-radius:16px; color:white;
                font-weight:bold; font-size:14px; padding:0; }
            QPushButton:hover { background:#8ab4f8; }
        """)
        profile_btn.setToolTip(f"ID: {self.user_id}")
        profile_btn.clicked.connect(lambda: QMessageBox.information(
            self, "Профиль", f"Ваш ID: {self.user_id}"))
        tb.addWidget(profile_btn)

        # вкладки
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._on_tab_change)
        root.addWidget(self.tabs, 1)

        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage(f"Jilp 65 • ID: {self.user_id}")

        # док загрузок
        self.dl_dock = QDockWidget("Загрузки", self)
        self.dl_dock.setStyleSheet("""
            QDockWidget { color:#e8eaed; }
            QDockWidget::title { background:#202124; padding:8px; border-bottom:1px solid #3c4043; }
        """)
        dl_w = QWidget(); dl_l = QVBoxLayout(dl_w)
        dl_l.setContentsMargins(8, 8, 8, 8); dl_l.setSpacing(8)
        self.dl_list = QListWidget()
        self.dl_list.setStyleSheet("background:transparent; border:none;")
        dl_l.addWidget(self.dl_list, 1)
        row = QHBoxLayout()
        b1 = QPushButton("📂 Папка"); b1.clicked.connect(lambda: subprocess.Popen(["explorer", DL_DIR]))
        b2 = QPushButton("🗑 Очистить"); b2.clicked.connect(self.dl_list.clear)
        row.addWidget(b1); row.addWidget(b2); dl_l.addLayout(row)
        self.dl_dock.setWidget(dl_w)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dl_dock)
        self.dl_dock.hide()

        self.new_tab("jilp://home")
        self._apply_pinned()

    def _create_shortcut(self):
        try:
            pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
            if not os.path.exists(pythonw): pythonw = sys.executable
            main_py = os.path.abspath(sys.argv[0])
            icon = os.path.join(BASE_DIR, "icon.ico")
            shortcut = os.path.join(DESKTOP, "Jilp 65.lnk")
            ps = (f'$ws = New-Object -ComObject WScript.Shell; '
                  f'$s = $ws.CreateShortcut("{shortcut}"); '
                  f'$s.TargetPath = "{pythonw}"; '
                  f'$s.Arguments = \'"{main_py}"\'; '
                  f'$s.WorkingDirectory = "{BASE_DIR}"; '
                  f'$s.Description = "Jilp 65"; ')
            if os.path.exists(icon):
                ps += f'$s.IconLocation = "{icon},0"; '
            ps += '$s.Save()'
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
            QMessageBox.information(self, "Готово", "Ярлык создан на рабочем столе.")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def current(self): return self.tabs.currentWidget()

    def new_tab(self, url):
        view = QWebEngineView()
        page = QWebEnginePage(self.profile, view)
        view.setPage(page)
        if url == "jilp://home": view.setHtml(self._home_html())
        else: view.setUrl(QUrl(url))
        view.urlChanged.connect(lambda u, v=view: self._sync_url(v, u))
        view.titleChanged.connect(lambda t, v=view: self._sync_title(v, t))
        idx = self.tabs.addTab(view, "Новая вкладка")
        self.tabs.setCurrentIndex(idx)

    def _close_tab(self, idx):
        if self.tabs.count() > 1: self.tabs.removeTab(idx)
        else: self.close()

    def _on_tab_change(self):
        if self.current(): self.urlbar.setText(self.current().url().toString())

    def _sync_url(self, view, url):
        if view == self.current(): self.urlbar.setText(url.toString())

    def _sync_title(self, view, title):
        idx = self.tabs.indexOf(view)
        if idx >= 0: self.tabs.setTabText(idx, title[:22] or "Новая вкладка")

    def _navigate(self):
        text = self.urlbar.text().strip()
        if not text: return
        if text == "jilp://home": self.current().setHtml(self._home_html()); return
        if "://" not in text: text = "https://www.google.com/search?q=" + text.replace(" ", "+")
        self.current().setUrl(QUrl(text))

    def _home_html(self):
        uid = self.user_id
        return f"""<html><head><meta charset="utf-8"><title>Новая вкладка</title>
        <style>
        * {{ box-sizing:border-box; }}
        body {{ margin:0; font-family:'Segoe UI',Arial; background:#ffffff; color:#202124; }}
        .wrap {{ max-width:800px; margin:120px auto 0; text-align:center; }}
        .logo {{ font-size:56px; font-weight:800; letter-spacing:-2px; margin:0; }}
        .logo span:nth-child(1) {{ color:#4285f4; }}
        .logo span:nth-child(2) {{ color:#ea4335; }}
        .logo span:nth-child(3) {{ color:#fbbc04; }}
        .logo span:nth-child(4) {{ color:#34a853; }}
        .sub {{ color:#5f6368; margin-top:6px; font-size:13px; }}
        .search {{ margin-top:30px; background:#f1f3f4; border-radius:24px; padding:12px 20px;
            display:flex; align-items:center; gap:10px; }}
        .search input {{ flex:1; border:none; background:transparent; font-size:15px; outline:none; }}
        .grid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin-top:40px; }}
        .card {{ background:#f8f9fa; border-radius:12px; padding:18px 12px; text-decoration:none;
            color:#202124; transition:.15s; }}
        .card:hover {{ background:#e8f0fe; }}
        .emoji {{ font-size:28px; display:block; margin-bottom:6px; }}
        .name {{ font-size:13px; }}
        .id-box {{ margin-top:30px; color:#5f6368; font-size:12px; }}
        .id-box b {{ color:#1a73e8; font-family:monospace; font-size:14px; }}
        </style></head><body>
        <div class="wrap">
        <h1 class="logo"><span>J</span><span>i</span><span>l</span><span>p</span> 65</h1>
        <div class="sub">Твой уникальный ID: <b>{uid}</b></div>
        <div class="grid">
        <a class="card" href="https://ya.ru"><span class="emoji">🔎</span><span class="name">Яндекс</span></a>
        <a class="card" href="https://www.google.com"><span class="emoji">🌐</span><span class="name">Google</span></a>
        <a class="card" href="https://github.com"><span class="emoji">💻</span><span class="name">GitHub</span></a>
        <a class="card" href="https://www.youtube.com"><span class="emoji">▶</span><span class="name">YouTube</span></a>
        <a class="card" href="https://vk.com"><span class="emoji">💬</span><span class="name">VK</span></a>
        <a class="card" href="https://ru.wikipedia.org"><span class="emoji">📚</span><span class="name">Wikipedia</span></a>
        <a class="card" href="https://mail.google.com"><span class="emoji">✉️</span><span class="name">Gmail</span></a>
        <a class="card" href="https://drive.google.com"><span class="emoji">📁</span><span class="name">Drive</span></a>
        </div>
        <div class="id-box">ID: <b>{uid}</b> • Jilp 65</div>
        </div></body></html>"""

    # ---------- ЗАГРУЗКИ ----------
    def _on_download(self, request: QWebEngineDownloadRequest):
        filename = request.downloadFileName()
        target = os.path.join(DL_DIR, filename)
        base, ext = os.path.splitext(target)
        i = 1
        while os.path.exists(target): target = f"{base}_{i}{ext}"; i += 1
        request.setDownloadDirectory(DL_DIR)
        request.setDownloadFileName(os.path.basename(target))
        request.accept()
        item_w = DownloadItem(request)
        list_item = QListWidgetItem(self.dl_list)
        list_item.setSizeHint(item_w.sizeHint())
        self.dl_list.addItem(list_item)
        self.dl_list.setItemWidget(list_item, item_w)
        self.dl_dock.show()
        self.statusBar().showMessage(f"Скачивание: {os.path.basename(target)}", 5000)

    def _show_downloads(self): self.dl_dock.show()

    # ---------- РАСШИРЕНИЯ ----------
    def _show_extensions(self):
        dlg = QDialog(self); dlg.setWindowTitle("Расширения"); dlg.resize(620, 520); dlg.setStyleSheet(CHROME_STYLE)
        lay = QVBoxLayout(dlg); lay.setContentsMargins(24, 24, 24, 24); lay.setSpacing(14)
        title = QLabel("🧩 Установленные расширения")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #8ab4f8;")
        lay.addWidget(title)

        lst = QListWidget()
        for e in load_exts():
            pin = "📌 " if e.get("pinned") else ""
            st = "🟢 " if e["enabled"] else "🔴 "
            lst.addItem(f"{pin}{st}{e['name']} — {e['desc']}")
        lay.addWidget(lst)

        row = QHBoxLayout()
        b_t = QPushButton("Вкл/Выкл"); b_p = QPushButton("📌 Закрепить")
        b_u = QPushButton("📌 Открепить"); b_r = QPushButton("Удалить")
        b_r.setStyleSheet("background:#d93025;")
        row.addWidget(b_t); row.addWidget(b_p); row.addWidget(b_u); row.addStretch(); row.addWidget(b_r)
        lay.addLayout(row)

        row2 = QHBoxLayout()
        b_i = QPushButton("📥 Импорт из Chrome (.crx/.zip)")
        b_i.clicked.connect(self._import_crx)
        row2.addWidget(b_i); row2.addStretch()
        lay.addLayout(row2)

        def name():
            it = lst.currentItem()
            if not it: return None
            return it.text().replace("📌 ","").replace("🟢 ","").replace("🔴 ","").split(" — ")[0]

        def toggle():
            n = name()
            if not n: return
            ex = load_exts()
            for e in ex:
                if e["name"] == n: e["enabled"] = not e["enabled"]
            save_exts(ex); dlg.close(); self._show_extensions()

        def pin():
            n = name()
            if not n: return
            ex = load_exts()
            for e in ex:
                if e["name"] == n: e["pinned"] = True
            save_exts(ex); dlg.close(); self._show_extensions(); self._apply_pinned()

        def unpin():
            n = name()
            if not n: return
            ex = load_exts()
            for e in ex:
                if e["name"] == n: e["pinned"] = False
            save_exts(ex); dlg.close(); self._show_extensions(); self._apply_pinned()

        def remove():
            n = name()
            if not n: return
            save_exts([e for e in load_exts() if e["name"] != n])
            dlg.close(); self._show_extensions(); self._apply_pinned()

        b_t.clicked.connect(toggle); b_p.clicked.connect(pin)
        b_u.clicked.connect(unpin); b_r.clicked.connect(remove)
        dlg.exec()

    def _import_crx(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выбери .crx или .zip", "", "Расширения (*.crx *.zip)")
        if not path: return
        try:
            name = os.path.splitext(os.path.basename(path))[0]
            ext_folder = os.path.join(EXT_DIR, name)
            os.makedirs(ext_folder, exist_ok=True)
            if zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as z: z.extractall(ext_folder)
            else:
                raise ValueError("Файл не .zip/.crx (CRX переименуй в .zip)")
            desc = "Импортировано из Chrome Web Store"
            manifest = os.path.join(ext_folder, "manifest.json")
            if os.path.exists(manifest):
                with open(manifest, "r", encoding="utf-8", errors="ignore") as f:
                    m = json.load(f)
                desc = m.get("description", desc)
                if m.get("name"): name = m["name"]
            ex = load_exts()
            if any(e["name"] == name for e in ex):
                QMessageBox.information(self, "Уже есть", f"«{name}» уже установлено.")
                return
            ex.append({"name": name, "desc": desc, "enabled": True,
                       "pinned": False, "type": "chrome", "folder": ext_folder})
            save_exts(ex)
            QMessageBox.information(self, "Готово", f"«{name}» импортировано!")
            self._show_extensions()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def _apply_pinned(self):
        tb = self.findChild(QToolBar)
        if not tb: return
        for a in tb.actions():
            if a.text().startswith("📌 "): tb.removeAction(a)
        for e in load_exts():
            if e.get("pinned") and e.get("enabled"):
                a = QAction(f"📌 {e['name']}", self)
                a.setToolTip(f"{e['name']} — {e['desc']}")
                a.triggered.connect(lambda _, n=e["name"]: self._open_ext_ui(n))
                tb.addAction(a)

    def _open_ext_ui(self, name):
        exts = [e for e in load_exts() if e["name"] == name]
        if not exts:
            QMessageBox.warning(self, "Ошибка", "Расширение не найдено."); return
        e = exts[0]
        dlg = QDialog(self); dlg.setWindowTitle(e["name"]); dlg.resize(420, 320); dlg.setStyleSheet(CHROME_STYLE)
        lay = QVBoxLayout(dlg); lay.setContentsMargins(24, 24, 24, 24); lay.setSpacing(12)
        lay.addWidget(QLabel(f"🧩 {e['name']}"))
        lay.addWidget(QLabel(e["desc"]))
        et = e.get("type", "chrome")
        if et == "notes":
            te = QTextEdit()
            nf = os.path.join(DATA_DIR, "notes.txt")
            if os.path.exists(nf):
                with open(nf, "r", encoding="utf-8") as f: te.setText(f.read())
            lay.addWidget(te, 1)
            b = QPushButton("💾 Сохранить")
            b.clicked.connect(lambda: (open(nf, "w", encoding="utf-8").write(te.toPlainText()),
                                       QMessageBox.information(dlg, "Готово", "Сохранено.")))
            lay.addWidget(b)
        elif et == "screenshot":
            b = QPushButton("📸 Сделать скриншот")
            def shot():
                if self.current():
                    pix = self.current().grab()
                    out = os.path.join(DATA_DIR, "screenshot.png")
                    pix.save(out)
                    QMessageBox.information(dlg, "Готово", f"Сохранено: {out}")
            b.clicked.connect(shot); lay.addWidget(b)
        elif et == "vault":
            le = QLineEdit(); le.setPlaceholderText("Пароль...")
            lay.addWidget(le)
            b = QPushButton("💾 Сохранить")
            b.clicked.connect(lambda: (open(os.path.join(DATA_DIR, "vault.txt"), "a", encoding="utf-8").write(le.text()+"\n"),
                                       QMessageBox.information(dlg, "Готово", "Сохранено локально.")))
            lay.addWidget(b)
        else:
            QLabel("Демо-режим расширения.")
        lay.addStretch()
        bc = QPushButton("Закрыть"); bc.clicked.connect(dlg.accept)
        lay.addWidget(bc)
        dlg.exec()

    # ---------- МАГАЗИН ----------
    def _show_store(self):
        dlg = QDialog(self); dlg.setWindowTitle("Chrome Web Store"); dlg.resize(680, 560); dlg.setStyleSheet(CHROME_STYLE)
        lay = QVBoxLayout(dlg); lay.setContentsMargins(24, 24, 24, 24); lay.setSpacing(14)
        title = QLabel("🛒 Магазин расширений")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #8ab4f8;")
        lay.addWidget(title)
        lay.addWidget(QLabel("Установи расширения одним кликом"))
        installed = {e["name"] for e in load_exts()}
        for item in CATALOG:
            card = QFrame()
            card.setStyleSheet("QFrame { background:#292a2d; border-radius:10px; border:1px solid #3c4043; }")
            h = QHBoxLayout(card); h.setContentsMargins(16, 12, 16, 12); h.setSpacing(14)
            lbl = QLabel(f"<b>{item['icon']} {item['name']}</b><br><span style='color:#9aa0a6;font-size:12px'>{item['desc']}</span>")
            h.addWidget(lbl, 1)
            if item["name"] in installed:
                b = QPushButton("✅ Установлено"); b.setEnabled(False)
            else:
                b = QPushButton("Установить")
                b.clicked.connect(lambda _, it=item, bt=b: self._install_ext(it, bt))
            h.addWidget(b); lay.addWidget(card)
        dlg.exec()

    def _install_ext(self, item, btn):
        ex = load_exts()
        if any(e["name"] == item["name"] for e in ex): return
        ex.append({"name": item["name"], "desc": item["desc"], "enabled": True,
                   "pinned": False, "type": item["type"]})
        save_exts(ex)
        btn.setText("✅ Установлено"); btn.setEnabled(False)
        QMessageBox.information(self, "Готово", f"«{item['name']}» установлено!")

# ---------- MAIN ----------
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Jilp 65")
    app.setStyleSheet(CHROME_STYLE)
    win = BrowserWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()