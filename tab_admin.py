import os
import subprocess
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

    def backup():
        os.makedirs("backups", exist_ok=True)
        fn = f"backups/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dump"
        env = os.environ.copy()
        env["PGPASSWORD"] = os.getenv("PG_PASSWORD", "1234")
        try:
            subprocess.run(
                [os.path.join(PG_BIN, "pg_dump.exe"), "-U", "postgres", "-h", "localhost", "-F", "c", "-f", fn, "service_center_db"],
                env=env, check=True
            )
            with open("backups/backup_log.txt", "a", encoding="utf-8") as f:
                f.write(f"[{datetime.now()}] OK: {fn}\n")
            messagebox.showinfo("Резервное копирование", f"Бэкап успешно создан:\n{fn}")
        except Exception as e:
            messagebox.showerror("Ошибка pg_dump", str(e))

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
    ctk.CTkButton(ctrl, text="Создать бэкап (pg_dump)", fg_color="#1f538d", command=backup).pack(side="right", padx=5, pady=8)
    ctk.CTkButton(ctrl, text="Восстановить (pg_restore)", fg_color="#2e7d32", command=restore).pack(side="right", padx=5, pady=8)
    load_u()
