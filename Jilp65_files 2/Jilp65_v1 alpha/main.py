import sys, os, json, random, string
from PyQt6.QtCore import Qt, QUrl, QSize
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QApplication, QMainWindow, QDialog, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QTabWidget, QToolBar, QStatusBar,
    QMessageBox, QListWidget, QListWidgetItem, QDockWidget)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (QWebEngineProfile, QWebEngineSettings,
    QWebEngineDownloadRequest, QWebEnginePage)

BASE_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
DATA_DIR = os.path.join(BASE_DIR, "data")
DL_DIR = os.path.join(DATA_DIR, "downloads")
USERS_FILE = os.path.join(DATA_DIR, "users.json")
EXT_FILE = os.path.join(DATA_DIR, "extensions.json")
os.makedirs(DL_DIR, exist_ok=True)

def generate_id():
    return (random.choice(string.ascii_uppercase) + random.choice("123456789")
            + random.choice(string.ascii_lowercase) + random.choice(string.ascii_uppercase)
            + random.choice(string.ascii_lowercase))

def load_users():
    if not os.path.exists(USERS_FILE): return {}
    with open(USERS_FILE, "r", encoding="utf-8") as f: return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def register_user(username):
    users = load_users()
    if username in users: return users[username]["id"]
    existing = {u["id"] for u in users.values()}
    while True:
        uid = generate_id()
        if uid not in existing: break
    users[username] = {"id": uid}
    save_users(users)
    return uid

def login_user(username):
    return load_users().get(username, {}).get("id")

CATALOG = [
    {"name": "AdBlock Lite", "desc": "Блокирует рекламу."},
    {"name": "Dark Reader", "desc": "Тёмная тема."},
    {"name": "Jilp Notes", "desc": "Заметки."},
    {"name": "Screenshot Tool", "desc": "Скриншоты."},
    {"name": "Password Vault", "desc": "Пароли."},
]

def load_exts():
    if not os.path.exists(EXT_FILE): return []
    with open(EXT_FILE, "r", encoding="utf-8") as f: return json.load(f)

def save_exts(exts):
    with open(EXT_FILE, "w", encoding="utf-8") as f:
        json.dump(exts, f, ensure_ascii=False, indent=2)

class AuthDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Jilp 65 — Вход")
        self.resize(380, 240)
        self.uid = None
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Введите имя пользователя:"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("например: user123")
        lay.addWidget(self.name_edit)
        self.id_label = QLabel("")
        self.id_label.setStyleSheet("font-size:22px; color:#facc15; font-family:monospace;")
        self.id_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.id_label)
        btn = QPushButton("Войти / Зарегистрироваться")
        btn.clicked.connect(self._enter)
        lay.addWidget(btn)

    def _enter(self):
        name = self.name_edit.text().strip()
        if len(name) < 2:
            QMessageBox.warning(self, "Ошибка", "Имя должно быть не короче 2 символов.")
            return
        existing = login_user(name)
        if existing:
            self.uid = existing
            QMessageBox.information(self, "С возвращением", f"Ваш ID: {existing}")
        else:
            uid = register_user(name)
            self.uid = uid
            self.id_label.setText(f"Ваш ID: {uid}")
            QMessageBox.information(self, "Регистрация", f"Вы зарегистрированы!\nВаш ID: {uid}")
        self.accept()

class BrowserWindow(QMainWindow):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.setWindowTitle(f"Jilp 65 — ID: {user_id}")
        self.resize(1200, 800)

        self.profile = QWebEngineProfile("Jilp65Profile", self)
        self.profile.setPersistentStoragePath(os.path.join(DATA_DIR, "storage"))
        self.profile.setCachePath(os.path.join(DATA_DIR, "cache"))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.AllowPersistentCookies)
        s = self.profile.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        self.profile.downloadRequested.connect(self._on_download)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._on_tab_change)
        self.setCentralWidget(self.tabs)

        tb = QToolBar("Навигация")
        tb.setIconSize(QSize(20, 20))
        self.addToolBar(tb)
        for text, slot in [("◀", lambda: self.current().back()),
                           ("▶", lambda: self.current().forward()),
                           ("⟳", lambda: self.current().reload()),
                           ("🏠", lambda: self.current().setHtml(self._home_html())),
                           ("＋", lambda: self.new_tab("jilp://home"))]:
            a = QAction(text, self); a.triggered.connect(slot); tb.addAction(a)
        tb.addSeparator()
        for text, slot in [("⬇ Загрузки", self._show_downloads),
                           ("🧩 Расширения", self._show_extensions),
                           ("🛒 Магазин", self._show_store)]:
            a = QAction(text, self); a.triggered.connect(slot); tb.addAction(a)

        self.urlbar = QLineEdit()
        self.urlbar.returnPressed.connect(self._navigate)
        tb.addWidget(self.urlbar)
        self.setStatusBar(QStatusBar(self))

        self.dl_dock = QDockWidget("Загрузки", self)
        self.dl_list = QListWidget()
        self.dl_dock.setWidget(self.dl_list)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dl_dock)
        self.dl_dock.hide()
        self.new_tab("jilp://home")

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
        if idx >= 0: self.tabs.setTabText(idx, title[:25] or "Без названия")

    def _navigate(self):
        text = self.urlbar.text().strip()
        if not text: return
        if text == "jilp://home": self.current().setHtml(self._home_html()); return
        if "://" not in text: text = "https://" + text
        self.current().setUrl(QUrl(text))

    def _home_html(self):
        return f"""<html><head><meta charset="utf-8"><title>Jilp 65</title>
        <style>
          body {{ margin:0; font-family:Arial; background:#0f172a; color:#e2e8f0; }}
          .wrap {{ max-width:900px; margin:60px auto; padding:20px; }}
          h1 {{ font-size:48px; margin:0; color:#38bdf8; }}
          .id {{ display:inline-block; background:#1e293b; padding:8px 16px;
                 border-radius:8px; font-size:22px; color:#facc15; font-family:monospace; }}
          .grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:16px; margin-top:40px; }}
          .card {{ background:#1e293b; padding:20px; border-radius:12px; text-align:center; }}
          .card a {{ color:#e2e8f0; text-decoration:none; }}
          .emoji {{ font-size:32px; display:block; }}
        </style></head><body><div class="wrap">
          <h1>Jilp 65</h1>
          <div class="id">ID: {self.user_id}</div>
          <div class="grid">
            <div class="card"><a href="https://ya.ru"><span class="emoji">🔎</span>Яндекс</a></div>
            <div class="card"><a href="https://www.google.com"><span class="emoji">🌐</span>Google</a></div>
            <div class="card"><a href="https://github.com"><span class="emoji">💻</span>GitHub</a></div>
            <div class="card"><a href="https://www.youtube.com"><span class="emoji">▶</span>YouTube</a></div>
            <div class="card"><a href="https://vk.com"><span class="emoji">💬</span>VK</a></div>
            <div class="card"><a href="https://ru.wikipedia.org"><span class="emoji">📚</span>Wikipedia</a></div>
          </div>
        </div></body></html>"""

    def _on_download(self, request: QWebEngineDownloadRequest):
        filename = request.downloadFileName()
        target = os.path.join(DL_DIR, filename)
        base, ext = os.path.splitext(target)
        i = 1
        while os.path.exists(target): target = f"{base}_{i}{ext}"; i += 1
        request.setDownloadDirectory(DL_DIR)
        request.setDownloadFileName(os.path.basename(target))
        request.accept()
        item = QListWidgetItem(f"⏳ {os.path.basename(target)}")
        self.dl_list.addItem(item)
        def on_progress():
            total = request.totalBytes(); got = request.receivedBytes()
            pct = int(got / total * 100) if total > 0 else 0
            item.setText(f"⏳ {os.path.basename(target)} — {pct}%")
        def on_finished():
            item.setText(f"✅ {os.path.basename(target)}")
            self.statusBar().showMessage(f"Загружено: {target}", 5000)
        request.receivedBytesChanged.connect(on_progress)
        request.finished.connect(on_finished)

    def _show_downloads(self): self.dl_dock.show()

    def _show_extensions(self):
        dlg = QDialog(self); dlg.setWindowTitle("Расширения"); dlg.resize(500, 400)
        lay = QVBoxLayout(dlg); lst = QListWidget()
        for e in load_exts():
            lst.addItem(("🟢 " if e["enabled"] else "🔴 ") + f"{e['name']} — {e['desc']}")
        lay.addWidget(lst)
        row = QHBoxLayout()
        btn_t = QPushButton("Вкл/Выкл"); btn_r = QPushButton("Удалить")
        row.addWidget(btn_t); row.addWidget(btn_r); lay.addLayout(row)
        def toggle():
            it = lst.currentItem()
            if not it: return
            name = it.text().split(" ", 1)[1].split(" — ")[0]
            exts = load_exts()
            for e in exts:
                if e["name"] == name: e["enabled"] = not e["enabled"]
            save_exts(exts); dlg.close(); self._show_extensions()
        def remove():
            it = lst.currentItem()
            if not it: return
            name = it.text().split(" ", 1)[1].split(" — ")[0]
            save_exts([e for e in load_exts() if e["name"] != name]); dlg.close(); self._show_extensions()
        btn_t.clicked.connect(toggle); btn_r.clicked.connect(remove); dlg.exec()

    def _show_store(self):
        dlg = QDialog(self); dlg.setWindowTitle("Магазин расширений Jilp 65"); dlg.resize(600, 500)
        lay = QVBoxLayout(dlg); lay.addWidget(QLabel("Установи расширения:"))
        installed = {e["name"] for e in load_exts()}
        for item in CATALOG:
            row = QHBoxLayout()
            row.addWidget(QLabel(f"<b>{item['name']}</b><br>{item['desc']}"), 1)
            if item["name"] in installed:
                btn = QPushButton("✅ Установлено"); btn.setEnabled(False)
            else:
                btn = QPushButton("Установить")
                btn.clicked.connect(lambda _, it=item, b=btn: self._install_ext(it, b))
            row.addWidget(btn); lay.addLayout(row)
        dlg.exec()

    def _install_ext(self, item, btn):
        exts = load_exts()
        if any(e["name"] == item["name"] for e in exts): return
        exts.append({"name": item["name"], "desc": item["desc"], "enabled": True})
        save_exts(exts); btn.setText("✅ Установлено"); btn.setEnabled(False)
        QMessageBox.information(self, "Готово", f"Расширение «{item['name']}» установлено!")

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Jilp 65")
    auth = AuthDialog()
    if auth.exec() == QDialog.DialogCode.Accepted and auth.uid:
        win = BrowserWindow(auth.uid); win.show(); sys.exit(app.exec())
    sys.exit(0)

if __name__ == "__main__":
    main()