import os
import json
import threading
import subprocess
import urllib.request
import urllib.parse
from tkinter import messagebox, filedialog
from datetime import datetime
from database import SessionLocal
from models import AppUser, Client

ctk = __import__("customtkinter")

PG_BIN = r"C:\Program Files\PostgreSQL\19\bin"
for v in ["19", "18", "17", "16", "15"]:
    p = f"C:\\Program Files\\PostgreSQL\\{v}\\bin"
    if os.path.exists(p):
        PG_BIN = p
        break

def upload_to_yandex_https(local_path, filename):
    token = os.getenv("YANDEX_DISK_TOKEN", "").strip()
    if not token:
        return "Локально (токен облака не задан в .env)"
    headers = {"Authorization": f"OAuth {token}"}
    # 1. Создаём папку на Яндекс.Диске по HTTPS
    mk_url = "https://yandex.net"
    try:
        urllib.request.urlopen(urllib.request.Request(mk_url, headers=headers, method="PUT"))
    except Exception:
        pass
    # 2. Получаем защищённую ссылку для загрузки (HTTPS)
    get_url = f"https://yandex.net{urllib.parse.quote(filename)}&overwrite=true"
    req = urllib.request.Request(get_url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=15) as resp:
        href = json.loads(resp.read().decode("utf-8"))["href"]
    # 3. Загружаем дамп по HTTPS методом PUT
    with open(local_path, "rb") as f:
        put_req = urllib.request.Request(href, data=f.read(), method="PUT")
        urllib.request.urlopen(put_req, timeout=30)
    return "Загружено в облако по HTTPS"

def build_admin_ui(parent, create_tree_fn, reload_orders_fn):
    ctrl = ctk.CTkFrame(parent)
    ctrl.pack(fill="x", padx=10, pady=5)
    cols = [("id", "ID", 60), ("login", "Логин", 180), ("role", "Роль", 180), ("blocked", "Статус блокировки", 180)]
    tree = create_tree_fn(parent, cols)

    def load_u():
        for r in tree.get_children():
            tree.delete(r)
        db = SessionLocal()
        for u in db.query(AppUser).order_by(AppUser.id).all():
            tree.insert("", "end", values=(u.id, u.username, u.role, "ЗАБЛОКИРОВАН" if u.is_blocked else "Активен"))
        db.close()

    def toggle_blk():
        sel = tree.selection()
        if not sel:
            return
        uid = tree.item(sel[0])["values"][0]
        db = SessionLocal()
        u = db.query(AppUser).filter(AppUser.id == uid).first()
        if u.username == "admin":
            messagebox.showwarning("Ошибка", "Нельзя заблокировать главного администратора!")
            db.close()
            return
        u.is_blocked = not u.is_blocked
        db.commit()
        db.close()
        load_u()

    def test_restrict():
        db = SessionLocal()
        try:
            c = db.query(Client).first()
            db.delete(c)
            db.commit()
        except Exception:
            db.rollback()
            messagebox.showinfo(
                "Ссылочная целостность (RESTRICT)",
                "Система запретила удаление клиента: у него есть зарегистрированные устройства и заказы!"
            )
        finally:
            db.close()

    def backup(silent=False):
        os.makedirs("backups", exist_ok=True)
        fname = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dump"
        fpath = os.path.join("backups", fname)
        env = os.environ.copy()
        env["PGPASSWORD"] = os.getenv("PG_PASSWORD", "1234")
        try:
            subprocess.run(
                [os.path.join(PG_BIN, "pg_dump.exe"), "-U", "postgres", "-h", "localhost", "-F", "c", "-f", fpath, "service_center_db"],
                env=env, check=True
            )
            # Ротация: удаление локальных копий старше 7 суток
            now_ts = datetime.now().timestamp()
            for old_f in os.listdir("backups"):
                op = os.path.join("backups", old_f)
                if old_f.endswith(".dump") and (now_ts - os.path.getmtime(op)) > 7 * 86400:
                    os.remove(op)
            # Отправка на удалённый узел по HTTPS
            cloud_status = upload_to_yandex_https(fpath, fname)
            with open("backups/backup_log.txt", "a", encoding="utf-8") as f:
                f.write(f"[{datetime.now()}] OK: {fpath} | {cloud_status}\n")
            if not silent:
                messagebox.showinfo("Резервное копирование", f"Бэкап создан:\n{fpath}\nСтатус удалённого узла: {cloud_status}")
        except Exception as e:
            with open("backups/backup_log.txt", "a", encoding="utf-8") as f:
                f.write(f"[{datetime.now()}] ERROR: {e}\n")
            if not silent:
                messagebox.showerror("Ошибка pg_dump", str(e))

    # Фоновый планировщик резервного копирования (каждые 24 часа)
    def schedule_daily_backup():
        timer = threading.Timer(86400.0, lambda: (backup(silent=True), schedule_daily_backup()))
        timer.daemon = True
        timer.start()

    schedule_daily_backup()

    def restore():
        path = filedialog.askopenfilename(initialdir="backups", filetypes=[("Backup", "*.dump")])
        if not path:
            return
        env = os.environ.copy()
        env["PGPASSWORD"] = os.getenv("PG_PASSWORD", "1234")
        try:
            subprocess.run(
                [os.path.join(PG_BIN, "pg_restore.exe"), "-U", "postgres", "-h", "localhost", "--clean", "--if-exists", "-d", "service_center_db", path],
                env=env, check=True
            )
            reload_orders_fn()
            messagebox.showinfo("Восстановление", "База данных успешно восстановлена из бэкапа!")
        except Exception as e:
            messagebox.showerror("Ошибка pg_restore", str(e))

    ctk.CTkButton(ctrl, text="Блокировать / Разблокировать", fg_color="#b33939", command=toggle_blk).pack(side="left", padx=5, pady=8)
    ctk.CTkButton(ctrl, text="Тест удаления клиента (RESTRICT)", command=test_restrict).pack(side="left", padx=5, pady=8)
    ctk.CTkButton(ctrl, text="Создать бэкап (pg_dump + HTTPS)", fg_color="#1f538d", command=backup).pack(side="right", padx=5, pady=8)
    ctk.CTkButton(ctrl, text="Восстановить (pg_restore)", fg_color="#2e7d32", command=restore).pack(side="right", padx=5, pady=8)
    load_u()
