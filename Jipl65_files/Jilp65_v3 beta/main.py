import sys, os, json, random, string, zipfile, subprocess
from PyQt6.QtCore import Qt, QUrl, QSize
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import (QApplication, QMainWindow, QDialog, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QTabWidget, QToolBar, QStatusBar, QFrame,
    QMessageBox, QListWidget, QListWidgetItem, QWidget, QFileDialog,
    QProgressBar, QCheckBox, QTextEdit)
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

NEON_STYLE = """
QMainWindow { background: #0a0e17; }
QDialog { background: #0f1623; color: #e2e8f0; font-family: 'Segoe UI'; }
QTabWidget::pane { border: none; background: #0a0e17; }
QTabBar { background: #0f1623; }
QTabBar::tab { background: #151d2e; color: #64748b; padding: 10px 20px;
    border-top-left-radius: 10px; border-top-right-radius: 10px;
    margin-right: 4px; margin-top: 4px; min-width: 120px; font-size: 12px; }
QTabBar::tab:selected { background: #1a2438; color: #38bdf8; font-weight: bold;
    border-bottom: 2px solid #38bdf8; }
QTabBar::tab:hover:!selected { background: #1e293b; }
QLineEdit { background: #151d2e; color: #e2e8f0; border: 1px solid #2a3446;
    border-radius: 18px; padding: 8px 16px; font-size: 13px; }
QLineEdit:focus { border: 1px solid #38bdf8; background: #1a2438; }
QToolBar { background: #0f1623; border: none; spacing: 2px; padding: 6px;
    border-bottom: 1px solid #1e293b; }
QToolBar QToolButton { color: #94a3b8; background: transparent;
    border-radius: 8px; padding: 8px; font-size: 16px; }
QToolBar QToolButton:hover { background: #1a2438; color: #38bdf8; }
QStatusBar { background: #0f1623; color: #64748b; border-top: 1px solid #1e293b;
    font-size: 11px; }
QListWidget { background: #151d2e; color: #e2e8f0; border-radius: 10px;
    padding: 6px; border: 1px solid #1e293b; }
QListWidget::item { padding: 10px; border-radius: 6px; margin: 3px; }
QListWidget::item:selected { background: #1a2438; color: #38bdf8; }
QLabel { color: #e2e8f0; }
QPushButton { background: #0ea5e9; color: white; border-radius: 10px;
    padding: 9px 20px; font-weight: bold; font-size: 13px; border: none; }
QPushButton:hover { background: #38bdf8; }
QPushButton:disabled { background: #2a3446; color: #64748b; }
QProgressBar { border: 1px solid #1e293b; border-radius: 8px; background: #151d2e;
    height: 18px; text-align: center; color: #e2e8f0; font-size: 11px; }
QProgressBar::chunk { background: #38bdf8; border-radius: 7px; }
QCheckBox { color: #94a3b8; }
QTextEdit { background: #151d2e; color: #e2e8f0; border: 1px solid #1e293b;
    border-radius: 8px; font-family: 'Segoe UI'; font-size: 13px; padding: 8px; }
"""

class DownloadItem(QFrame):
    def __init__(self, request):
        super().__init__()
        self.request = request
        self.setStyleSheet("QFrame { background:#151d2e; border-radius:10px; padding:10px; border:1px solid #1e293b; }")
        lay = QVBoxLayout(self); lay.setContentsMargins(12, 10, 12, 10); lay.setSpacing(6)
        self.name_label = QLabel(os.path.basename(request.downloadFileName()))
        self.name_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #e2e8f0;")
        lay.addWidget(self.name_label)
        self.progress = QProgressBar(); self.progress.setValue(0)
        lay.addWidget(self.progress)
        row = QHBoxLayout()
        self.status_label = QLabel("Ожидание...")
        self.status_label.setStyleSheet("color:#64748b; font-size:11px;")
        row.addWidget(self.status_label, 1)
        self.btn_cancel = QPushButton("✖"); self.btn_cancel.setFixedSize(34, 28)
        self.btn_cancel.setStyleSheet("background:#dc2626;")
        self.btn_cancel.clicked.connect(self._cancel)
        row.addWidget(self.btn_cancel)
        lay.addLayout(row)
        try:
            request.receivedBytesChanged.connect(self._on_progress)
            request.finished.connect(self._on_finished)
        except Exception:
            pass

    def _on_progress(self):
        try:
            total = self.request.totalBytes(); got = self.request.receivedBytes()
            pct = int(got / total * 100) if total > 0 else 0
            self.progress.setValue(pct)
            self.status_label.setText(f"{pct}% • {got/1024/1024:.1f} МБ")
        except Exception:
            pass

    def _on_finished(self):
        try:
            st = self.request.state()
            if st == QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
                self.progress.setValue(100); self.status_label.setText("✅ Готово")
            elif st == QWebEngineDownloadRequest.DownloadState.DownloadCancelled:
                self.status_label.setText("❌ Отменено")
            else:
                self.status_label.setText("⚠️ Ошибка")
            self.btn_cancel.setVisible(False)
        except Exception:
            pass

    def _cancel(self):
        try: self.request.cancel()
        except Exception: pass

class BrowserWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.user_id = get_or_create_id()
        self.setWindowTitle(f"Jilp 65 — {self.user_id}")
        self.resize(1360, 860)
        self.setStyleSheet(NEON_STYLE)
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

        tb = QToolBar("Навигация"); tb.setMovable(False); tb.setIconSize(QSize(20, 20))
        root.addWidget(tb)
        for text, tip, slot in [
            ("←", "Назад", self._go_back),
            ("→", "Вперёд", self._go_forward),
            ("⟳", "Обновить", self._reload),
            ("🏠", "Домой", lambda: self.new_tab("jilp://home")),
        ]:
            a = QAction(text, self); a.setToolTip(tip); a.triggered.connect(slot); tb.addAction(a)

        self.urlbar = QLineEdit()
        self.urlbar.setPlaceholderText("🔍 Поиск или URL...")
        self.urlbar.returnPressed.connect(self._navigate)
        self.urlbar.setMinimumWidth(500)
        tb.addWidget(self.urlbar)

        for text, tip, slot in [
            ("＋", "Новая вкладка", lambda: self.new_tab("jilp://home")),
            ("⬇", "Загрузки", lambda: self.new_tab("jilp://downloads")),
            ("🧩", "Открыть расширения", self._show_extensions),
            ("🛒", "Магазин", self._show_store),
        ]:
            a = QAction(text, self); a.setToolTip(tip); a.triggered.connect(slot); tb.addAction(a)

        profile_btn = QPushButton(self.user_id[0])
        profile_btn.setFixedSize(32, 32)
        profile_btn.setStyleSheet("QPushButton { background:#0ea5e9; border-radius:16px; color:white; font-weight:bold; font-size:14px; }")
        profile_btn.setToolTip(f"ID: {self.user_id}")
        profile_btn.clicked.connect(lambda: QMessageBox.information(self, "Профиль", f"Ваш ID: {self.user_id}"))
        tb.addWidget(profile_btn)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._on_tab_change)
        root.addWidget(self.tabs, 1)

        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage(f"Jilp 65 • ID: {self.user_id}")

        self.new_tab("jilp://home")

    # ---------- НАВИГАЦИЯ (безопасная для любых вкладок) ----------
    def _current_web(self):
        w = self.tabs.currentWidget()
        return w if isinstance(w, QWebEngineView) else None

    def _go_back(self):
        v = self._current_web()
        if v: v.back()

    def _go_forward(self):
        v = self._current_web()
        if v: v.forward()

    def _reload(self):
        v = self._current_web()
        if v: v.reload()

    def new_tab(self, url):
        if url == "jilp://home":
            view = QWebEngineView()
            page = QWebEnginePage(self.profile, view)
            view.setPage(page)
            view.setHtml(self._home_html())
        elif url == "jilp://downloads":
            view = self._make_downloads_view()
        elif url.startswith("jilp://ext/"):
            view = self._make_ext_view(url.split("jilp://ext/", 1)[1])
        else:
            view = QWebEngineView()
            page = QWebEnginePage(self.profile, view)
            view.setPage(page)
            view.setUrl(QUrl(url))
        if isinstance(view, QWebEngineView):
            view.urlChanged.connect(lambda u, v=view: self._sync_url(v, u))
            view.titleChanged.connect(lambda t, v=view: self._sync_title(v, t))
        idx = self.tabs.addTab(view, "Новая вкладка")
        self.tabs.setCurrentIndex(idx)

    def _close_tab(self, idx):
        if self.tabs.count() > 1: self.tabs.removeTab(idx)
        else: self.close()

    def _on_tab_change(self):
        v = self._current_web()
        if v:
            self.urlbar.setText(v.url().toString())
        else:
            self.urlbar.setText("")

    def _sync_url(self, view, url):
        if view == self._current_web():
            self.urlbar.setText(url.toString())

    def _sync_title(self, view, title):
        idx = self.tabs.indexOf(view)
        if idx >= 0: self.tabs.setTabText(idx, title[:22] or "Новая вкладка")

    def _navigate(self):
        text = self.urlbar.text().strip()
        if not text: return
        if text == "jilp://home": self.new_tab("jilp://home"); return
        if text == "jilp://downloads": self.new_tab("jilp://downloads"); return
        if text.startswith("jilp://ext/"): self.new_tab(text); return
        if "://" not in text:
            text = "https://www.google.com/search?q=" + text.replace(" ", "+")
        v = self._current_web()
        if v: v.setUrl(QUrl(text))
        else: self.new_tab(text)

    def _home_html(self):
        uid = self.user_id
        return f"""<html><head><meta charset="utf-8"><title>Новая вкладка</title>
        <style>* {{ box-sizing:border-box; }}
        body {{ margin:0; font-family:'Segoe UI',Arial,sans-serif; background:#0a0e17; color:#e2e8f0; min-height:100vh;
          background-image:radial-gradient(circle at 20% 20%,rgba(14,165,233,0.15) 0%,transparent 40%),
          radial-gradient(circle at 80% 60%,rgba(99,102,241,0.15) 0%,transparent 40%); }}
        .hero {{ padding:60px 40px 40px; text-align:center; border-bottom:1px solid #1e293b; }}
        .logo {{ font-size:64px; font-weight:800; letter-spacing:4px;
          background:linear-gradient(135deg,#38bdf8 0%,#6366f1 100%);
          -webkit-background-clip:text; -webkit-text-fill-color:transparent;
          background-clip:text; margin:0; }}
        .id-pill {{ display:inline-block; margin-top:18px; padding:12px 28px;
          background:#151d2e; border:2px solid #38bdf8; border-radius:50px;
          font-size:26px; font-weight:bold; color:#38bdf8; letter-spacing:4px;
          font-family:'Consolas',monospace; box-shadow:0 0 30px rgba(56,189,248,0.3); }}
        .id-sub {{ margin-top:10px; color:#64748b; font-size:13px;
          text-transform:uppercase; letter-spacing:2px; }}
        .wrap {{ max-width:1100px; margin:0 auto; padding:40px 20px; }}
        .section-title {{ font-size:14px; color:#64748b; margin:0 0 20px;
          text-transform:uppercase; letter-spacing:3px; font-weight:600; }}
        .grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:20px; }}
        .card {{ background:#151d2e; padding:26px 20px; border-radius:16px;
          text-align:center; text-decoration:none; color:#e2e8f0;
          border:1px solid #1e293b; transition:all .3s ease;
          display:flex; flex-direction:column; align-items:center; gap:10px; }}
        .card:hover {{ background:#1a2438; border-color:#38bdf8; transform:translateY(-5px);
          box-shadow:0 15px 40px rgba(56,189,248,0.25); }}
        .emoji {{ font-size:40px; }}
        .name {{ font-size:16px; font-weight:600; }}
        .desc {{ font-size:12px; color:#64748b; }}
        .footer {{ text-align:center; color:#475569; margin:50px 0 30px;
          font-size:12px; letter-spacing:1px; }}
        </style></head><body>
        <div class="hero"><h1 class="logo">Jilp 65</h1>
        <div class="id-pill">{uid}</div>
        <div class="id-sub">Твой уникальный идентификатор</div></div>
        <div class="wrap"><div class="section-title">Быстрый доступ</div>
        <div class="grid">
        <a class="card" href="https://ya.ru"><span class="emoji">🔎</span><span class="name">Яндекс</span><span class="desc">Поиск по рунету</span></a>
        <a class="card" href="https://www.google.com"><span class="emoji">🌐</span><span class="name">Google</span><span class="desc">Всемирный поиск</span></a>
        <a class="card" href="https://github.com"><span class="emoji">💻</span><span class="name">GitHub</span><span class="desc">Код и проекты</span></a>
        <a class="card" href="https://www.youtube.com"><span class="emoji">▶</span><span class="name">YouTube</span><span class="desc">Видео</span></a>
        <a class="card" href="https://vk.com"><span class="emoji">💬</span><span class="name">VK</span><span class="desc">Соцсеть</span></a>
        <a class="card" href="https://ru.wikipedia.org"><span class="emoji">📚</span><span class="name">Wikipedia</span><span class="desc">Энциклопедия</span></a>
        </div><div class="footer">JILP 65 • {uid} • VERSION 3.0</div></div>
        </body></html>"""

    # ---------- ЗАГРУЗКИ ----------
    def _make_downloads_view(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(14)
        title = QLabel("⬇  Загрузки")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #38bdf8;")
        lay.addWidget(title)

        dl_list = QListWidget()
        dl_list.setStyleSheet("background:#151d2e; border-radius:12px; padding:8px;")
        lay.addWidget(dl_list, 1)

        row = QHBoxLayout()
        b1 = QPushButton("📂 Открыть папку загрузок")
        b1.clicked.connect(lambda: subprocess.Popen(["explorer", DL_DIR]))
        b2 = QPushButton("🗑 Очистить список")
        b2.clicked.connect(dl_list.clear)
        row.addWidget(b1); row.addWidget(b2); row.addStretch()
        lay.addLayout(row)

        w.dl_list = dl_list
        return w

    # ---------- РАСШИРЕНИЕ СТРАНИЦА ----------
    def _make_ext_view(self, name):
        exts = [e for e in load_exts() if e["name"] == name]
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(32, 28, 32, 28)
        lay.setSpacing(14)
        if not exts:
            lay.addWidget(QLabel(f"Расширение «{name}» не найдено."))
            return w
        e = exts[0]
        header = QHBoxLayout()
        title = QLabel(f"🧩  {e['name']}")
        title.setStyleSheet("font-size: 26px; font-weight: bold; color: #38bdf8;")
        header.addWidget(title); header.addStretch()
        btn_pin = QPushButton("📌 Закрепить" if not e.get("pinned") else "📌 Открепить")
        def toggle_pin():
            ex = load_exts()
            for x in ex:
                if x["name"] == name: x["pinned"] = not x.get("pinned", False)
            save_exts(ex)
            btn_pin.setText("📌 Закрепить" if not x.get("pinned") else "📌 Открепить")
        btn_pin.clicked.connect(toggle_pin)
        header.addWidget(btn_pin)
        lay.addLayout(header)
        desc = QLabel(e["desc"]); desc.setStyleSheet("color:#94a3b8; font-size:14px;")
        lay.addWidget(desc)

        et = e.get("type", "chrome")
        if et == "notes":
            te = QTextEdit()
            nf = os.path.join(DATA_DIR, "notes.txt")
            if os.path.exists(nf):
                with open(nf, "r", encoding="utf-8") as f: te.setText(f.read())
            lay.addWidget(te, 1)
            b = QPushButton("💾 Сохранить заметки")
            b.clicked.connect(lambda: (open(nf, "w", encoding="utf-8").write(te.toPlainText()),
                                       self.statusBar().showMessage("Заметки сохранены", 3000)))
            lay.addWidget(b)
        elif et == "screenshot":
            b = QPushButton("📸 Сделать скриншот")
            def shot():
                for i in range(self.tabs.count()):
                    v = self.tabs.widget(i)
                    if isinstance(v, QWebEngineView):
                        pix = v.grab()
                        out = os.path.join(DATA_DIR, "screenshot.png")
                        pix.save(out)
                        self.statusBar().showMessage(f"Скриншот: {out}", 5000)
                        QMessageBox.information(w, "Готово", f"Сохранено: {out}")
                        return
            b.clicked.connect(shot); lay.addWidget(b)
        elif et == "vault":
            le = QLineEdit(); le.setPlaceholderText("Пароль...")
            lay.addWidget(le)
            b = QPushButton("💾 Сохранить пароль")
            b.clicked.connect(lambda: (open(os.path.join(DATA_DIR, "vault.txt"), "a", encoding="utf-8").write(le.text()+"\n"),
                                       self.statusBar().showMessage("Пароль сохранён", 3000)))
            lay.addWidget(b)
        elif et == "theme":
            cb = QCheckBox("Включить тёмную тему для сайтов"); cb.setChecked(True)
            lay.addWidget(cb)
        elif et == "blocker":
            lay.addWidget(QLabel("🛡 AdBlock Lite активен (демо)."))
        elif et == "vpn":
            lay.addWidget(QLabel("🌍 VPN Lite — демо-режим."))
        else:
            lay.addWidget(QLabel("Импортировано из Chrome Web Store. Полные Chrome API не поддерживаются."))
        lay.addStretch()
        return w

    # ---------- ДИАЛОГ РАСШИРЕНИЙ ----------
    def _show_extensions(self):
        dlg = QDialog(self); dlg.setWindowTitle("Расширения")
        dlg.resize(640, 540); dlg.setStyleSheet(NEON_STYLE)
        lay = QVBoxLayout(dlg); lay.setContentsMargins(24, 24, 24, 24); lay.setSpacing(14)
        title = QLabel("🧩  Выберите расширение")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #38bdf8;")
        lay.addWidget(title)
        lst = QListWidget()
        for e in load_exts():
            pin = "📌 " if e.get("pinned") else ""
            st = "🟢 " if e["enabled"] else "🔴 "
            lst.addItem(f"{pin}{st}{e['name']} — {e['desc']}")
        lay.addWidget(lst)

        row = QHBoxLayout()
        b_open = QPushButton("▶ Открыть расширение")
        b_open.clicked.connect(lambda: self._open_selected_ext(lst, dlg))
        b_pin = QPushButton("📌 Закрепить / Открепить")
        b_pin.clicked.connect(lambda: self._toggle_pin_selected(lst, dlg))
        b_tog = QPushButton("Вкл/Выкл")
        b_tog.clicked.connect(lambda: self._toggle_enabled_selected(lst, dlg))
        b_del = QPushButton("Удалить"); b_del.setStyleSheet("background:#dc2626;")
        b_del.clicked.connect(lambda: self._remove_selected_ext(lst, dlg))
        row.addWidget(b_open); row.addWidget(b_pin); row.addWidget(b_tog)
        row.addStretch(); row.addWidget(b_del)
        lay.addLayout(row)
        row2 = QHBoxLayout()
        b_i = QPushButton("📥 Импорт из Chrome (.crx/.zip)")
        b_i.clicked.connect(self._import_crx)
        row2.addWidget(b_i); row2.addStretch()
        lay.addLayout(row2)
        dlg.exec()

    def _ext_name_from_item(self, lst):
        it = lst.currentItem()
        if not it: return None
        return it.text().replace("📌 ","").replace("🟢 ","").replace("🔴 ","").split(" — ")[0]

    def _open_selected_ext(self, lst, dlg):
        n = self._ext_name_from_item(lst)
        if not n: return
        dlg.close()
        self.new_tab(f"jilp://ext/{n}")

    def _toggle_pin_selected(self, lst, dlg):
        n = self._ext_name_from_item(lst)
        if not n: return
        ex = load_exts()
        for e in ex:
            if e["name"] == n: e["pinned"] = not e.get("pinned", False)
        save_exts(ex); dlg.close(); self._show_extensions()

    def _toggle_enabled_selected(self, lst, dlg):
        n = self._ext_name_from_item(lst)
        if not n: return
        ex = load_exts()
        for e in ex:
            if e["name"] == n: e["enabled"] = not e["enabled"]
        save_exts(ex); dlg.close(); self._show_extensions()

    def _remove_selected_ext(self, lst, dlg):
        n = self._ext_name_from_item(lst)
        if not n: return
        save_exts([e for e in load_exts() if e["name"] != n])
        dlg.close(); self._show_extensions()

    # ---------- ЗАГРУЗКИ ОБРАБОТКА ----------
    def _on_download(self, request: QWebEngineDownloadRequest):
        try:
            filename = request.downloadFileName()
            target = os.path.join(DL_DIR, filename)
            base, ext = os.path.splitext(target)
            i = 1
            while os.path.exists(target): target = f"{base}_{i}{ext}"; i += 1
            request.setDownloadDirectory(DL_DIR)
            request.setDownloadFileName(os.path.basename(target))
            request.accept()
            item_w = DownloadItem(request)
            for j in range(self.tabs.count()):
                v = self.tabs.widget(j)
                if isinstance(v, QWidget) and hasattr(v, "dl_list"):
                    li = QListWidgetItem(v.dl_list)
                    li.setSizeHint(item_w.sizeHint())
                    v.dl_list.addItem(li)
                    v.dl_list.setItemWidget(li, item_w)
                    break
            self.statusBar().showMessage(f"Скачивание: {os.path.basename(target)}", 5000)
        except Exception as e:
            self.statusBar().showMessage(f"Ошибка загрузки: {e}", 5000)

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

    # ---------- МАГАЗИН ----------
    def _show_store(self):
        dlg = QDialog(self); dlg.setWindowTitle("Магазин расширений")
        dlg.resize(680, 560); dlg.setStyleSheet(NEON_STYLE)
        lay = QVBoxLayout(dlg); lay.setContentsMargins(24, 24, 24, 24); lay.setSpacing(14)
        title = QLabel("🛒  Магазин расширений")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #38bdf8;")
        lay.addWidget(title)
        lay.addWidget(QLabel("Установи расширения одним кликом"))
        installed = {e["name"] for e in load_exts()}
        for item in CATALOG:
            card = QFrame()
            card.setStyleSheet("QFrame { background:#151d2e; border-radius:12px; border:1px solid #1e293b; }")
            h = QHBoxLayout(card); h.setContentsMargins(18, 14, 18, 14); h.setSpacing(14)
            lbl = QLabel(f"<b>{item['icon']} {item['name']}</b><br><span style='color:#64748b;font-size:12px'>{item['desc']}</span>")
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

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Jilp 65")
    app.setStyleSheet(NEON_STYLE)
    win = BrowserWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()