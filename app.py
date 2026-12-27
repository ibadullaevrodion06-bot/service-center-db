import os
import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import bcrypt
from database import SessionLocal
from models import (
    AppUser, Client, Device, Model, Master, OrderStatus,
    WorkOrder, WarrantyCard, Work, PerformedWork, Part, UsedPart
)

ctk = __import__("customtkinter")
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ServiceCenterApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("АИС Сервисного центра (PostgreSQL)")
        self.geometry("1220x760")
        self.current_user = None
        self.show_login_screen()

    def clear_window(self):
        for w in self.winfo_children():
            w.destroy()

    def show_login_screen(self):
        self.clear_window()
        f = ctk.CTkFrame(self, width=420, height=450, corner_radius=15)
        f.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(f, text="СЕРВИСНЫЙ ЦЕНТР", font=("Arial", 22, "bold")).pack(pady=(25, 5))
        ctk.CTkLabel(f, text="Войдите в систему", font=("Arial", 14), text_color="gray").pack(pady=(0, 20))

        self.e_login = ctk.CTkEntry(f, placeholder_text="Логин", width=280, height=38)
        self.e_login.pack(pady=10)
        self.e_pass = ctk.CTkEntry(f, placeholder_text="Пароль", show="*", width=280, height=38)
        self.e_pass.pack(pady=10)

        ctk.CTkButton(f, text="Войти", width=280, height=40, command=self.do_login).pack(pady=20)
        ctk.CTkLabel(
            f,
            text="Аккаунты:\nadmin / admin123\npriem / priem123\nmaster / master123\nblocked_user / 12345",
            font=("Arial", 11),
            text_color="#aaa"
        ).pack(pady=10)

    def do_login(self):
        u_name = self.e_login.get().strip()
        pwd = self.e_pass.get().strip()
        db = SessionLocal()
        try:
            u = db.query(AppUser).filter(AppUser.username == u_name).first()
            if not u or not bcrypt.checkpw(pwd.encode("utf-8"), u.password_hash.encode("utf-8")):
                messagebox.showerror("Ошибка", "Неверный логин или пароль")
                return
            if u.is_blocked:
                messagebox.showerror("Доступ запрещён", "Учётная запись заблокирована администратором!")
                return
            self.current_user = u
            self.show_main_screen()
        finally:
            db.close()

    def show_main_screen(self):
        self.clear_window()
        top = ctk.CTkFrame(self, height=50, corner_radius=0)
        top.pack(fill="x")
        rmap = {"admin": "Администратор", "receptionist": "Приёмщик", "master": "Мастер"}
        ctk.CTkLabel(
            top,
            text=f"Пользователь: {self.current_user.username} ({rmap.get(self.current_user.role)})",
            font=("Arial", 14, "bold")
        ).pack(side="left", padx=20, pady=10)

        ctk.CTkButton(top, text="Выйти", width=100, fg_color="#b33939", command=self.show_login_screen).pack(side="right", padx=20, pady=10)
        ctk.CTkButton(top, text="Сменить пароль", width=130, command=self.change_pwd_dlg).pack(side="right", padx=5, pady=10)

        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=15, pady=10)

        self.tab_orders = self.tabs.add("Заказ-наряды")
        self.build_orders_tab()

        self.tab_clients = self.tabs.add("Клиенты и техника")
        self.build_clients_tab()

        self.tab_parts = self.tabs.add("Склад и услуги")
        self.build_parts_tab()

        self.tab_reports = self.tabs.add("Отчёты (SQL / Excel / JSON)")
        from tab_reports import build_reports_ui
        build_reports_ui(self.tab_reports, self.current_user.username)

        if self.current_user.role == "admin":
            self.tab_admin = self.tabs.add("Администрирование и бэкапы")
            from tab_admin import build_admin_ui
            build_admin_ui(self.tab_admin, self.create_treeview, self.load_orders)

    def change_pwd_dlg(self):
        w = ctk.CTkToplevel(self)
        w.title("Смена пароля")
        w.geometry("350x200")
        w.grab_set()
        e = ctk.CTkEntry(w, show="*", placeholder_text="Новый пароль (от 4 симв.)", width=240)
        e.pack(pady=25)

        def sv():
            p = e.get().strip()
            if len(p) < 4:
                return
            db = SessionLocal()
            u = db.query(AppUser).filter(AppUser.id == self.current_user.id).first()
            u.password_hash = bcrypt.hashpw(p.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
            db.commit()
            db.close()
            messagebox.showinfo("Успех", "Пароль изменён!")
            w.destroy()

        ctk.CTkButton(w, text="Сохранить", command=sv).pack(pady=10)

    def create_treeview(self, parent, columns):
        st = ttk.Style()
        st.theme_use("default")
        st.configure("Treeview", background="#2b2b2b", foreground="white", fieldbackground="#2b2b2b", rowheight=26)
        st.configure("Treeview.Heading", background="#1f538d", foreground="white", font=("Arial", 10, "bold"))
        fr = tk.Frame(parent, bg="#2b2b2b")
        fr.pack(fill="both", expand=True, padx=10, pady=10)
        tr = ttk.Treeview(fr, columns=[c[0] for c in columns], show="headings")
        for cid, cname, cw in columns:
            tr.heading(cid, text=cname)
            tr.column(cid, width=cw)
        sb = ttk.Scrollbar(fr, orient="vertical", command=tr.yview)
        tr.configure(yscroll=sb.set)
        tr.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tr

    def build_orders_tab(self):
        c = ctk.CTkFrame(self.tab_orders)
        c.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(c, text="Обновить", command=self.load_orders).pack(side="left", padx=5, pady=8)
        if self.current_user.role in ["admin", "receptionist"]:
            ctk.CTkButton(c, text="+ Новый заказ", fg_color="#2e7d32", command=self.new_order_dlg).pack(side="left", padx=5, pady=8)
            ctk.CTkButton(c, text="Гарантия (1:1)", command=self.warranty_dlg).pack(side="left", padx=5, pady=8)
        ctk.CTkButton(c, text="Сменить статус", command=self.status_dlg).pack(side="left", padx=5, pady=8)
        ctk.CTkButton(c, text="+ Работа / Запчасть", command=self.work_part_dlg).pack(side="left", padx=5, pady=8)

        self.s_ord = ctk.CTkEntry(c, placeholder_text="Поиск (ФИО / SN)...", width=180)
        self.s_ord.pack(side="right", padx=5)
        ctk.CTkButton(c, text="Найти", width=60, command=self.load_orders).pack(side="right", padx=5)

        cols = [
            ("id", "№", 60), ("cl", "Клиент", 210), ("dev", "Устройство (SN)", 220),
            ("m", "Мастер", 190), ("st", "Статус", 130), ("din", "Принят", 95),
            ("dout", "Выдан", 95), ("cost", "Сумма (р.)", 110)
        ]
        self.tree_orders = self.create_treeview(self.tab_orders, cols)
        self.load_orders()

    def load_orders(self):
        for r in self.tree_orders.get_children():
            self.tree_orders.delete(r)
        db = SessionLocal()
        q = db.query(WorkOrder).join(Device).join(Client).order_by(WorkOrder.id.desc())
        if self.current_user.role == "master" and self.current_user.master_id:
            q = q.filter(WorkOrder.master_id == self.current_user.master_id)
        t = self.s_ord.get().strip() if hasattr(self, "s_ord") else ""
        if t:
            q = q.filter((Client.fio.ilike(f"%{t}%")) | (Device.serial_number.ilike(f"%{t}%")))
        for o in q.limit(150).all():
            dev_info = f"{o.device.model.manufacturer.name} {o.device.model.name} ({o.device.serial_number})"
            self.tree_orders.insert("", "end", values=(
                o.id, o.device.client.fio, dev_info, o.master.fio,
                o.status.name, o.date_in, o.date_out or "-", f"{o.total_cost:.2f}"
            ))
        db.close()

    def new_order_dlg(self):
        w = ctk.CTkToplevel(self)
        w.title("Новый заказ")
        w.geometry("420x280")
        w.grab_set()
        db = SessionLocal()
        dm = {f"{d.id}: {d.model.name} ({d.serial_number}) - {d.client.fio}": d.id for d in db.query(Device).limit(100).all()}
        mm = {f"{m.id}: {m.fio}": m.id for m in db.query(Master).all()}
        db.close()

        cbd = ctk.CTkComboBox(w, values=list(dm.keys()), width=360)
        cbd.pack(pady=15)
        cbm = ctk.CTkComboBox(w, values=list(mm.keys()), width=360)
        cbm.pack(pady=15)

        def sv():
            db = SessionLocal()
            st = db.query(OrderStatus).filter(OrderStatus.name == "Принят").first()
            db.add(WorkOrder(device_id=dm[cbd.get()], master_id=mm[cbm.get()], status_id=st.id, date_in=date.today(), total_cost=0))
            db.commit()
            db.close()
            self.load_orders()
            w.destroy()

        ctk.CTkButton(w, text="Создать заказ", command=sv).pack(pady=20)
    def status_dlg(self):
        sel = self.tree_orders.selection()
        if not sel:
            return
        oid = self.tree_orders.item(sel[0])["values"][0]
        w = ctk.CTkToplevel(self)
        w.title(f"Статус заказа №{oid}")
        w.geometry("320x200")
        w.grab_set()
        db = SessionLocal()
        sm = {s.name: s.id for s in db.query(OrderStatus).all()}
        db.close()

        cb = ctk.CTkComboBox(w, values=list(sm.keys()), width=240)
        cb.pack(pady=25)

        def sv():
            db = SessionLocal()
            o = db.query(WorkOrder).filter(WorkOrder.id == oid).first()
            o.status_id = sm[cb.get()]
            if cb.get() == "Выдан" and not o.date_out:
                o.date_out = date.today()
            db.commit()
            db.close()
            self.load_orders()
            w.destroy()

        ctk.CTkButton(w, text="Сохранить", command=sv).pack(pady=10)

    def work_part_dlg(self):
        sel = self.tree_orders.selection()
        if not sel:
            return
        oid = self.tree_orders.item(sel[0])["values"][0]
        w = ctk.CTkToplevel(self)
        w.title(f"Заказ №{oid}")
        w.geometry("420x300")
        w.grab_set()
        db = SessionLocal()
        wm = {f"{x.name} ({x.price} р.)": x.id for x in db.query(Work).all()}
        pm = {f"{x.name} ({x.price} р. | ост: {x.stock_quantity})": x.id for x in db.query(Part).all()}
        db.close()

        cbw = ctk.CTkComboBox(w, values=list(wm.keys()), width=360)
        cbw.pack(pady=10)

        def aw():
            db = SessionLocal()
            db.add(PerformedWork(order_id=oid, work_id=wm[cbw.get()], quantity=1))
            db.commit()
            db.close()
            self.load_orders()
            messagebox.showinfo("OK", "Работа добавлена, сумма пересчитана триггером!")

        ctk.CTkButton(w, text="+ Добавить работу", command=aw).pack(pady=5)

        cbp = ctk.CTkComboBox(w, values=list(pm.keys()), width=360)
        cbp.pack(pady=10)

        def ap():
            db = SessionLocal()
            try:
                db.add(UsedPart(order_id=oid, part_id=pm[cbp.get()], quantity=1))
                db.commit()
                self.load_orders()
                self.load_parts()
                messagebox.showinfo("OK", "Запчасть списана со склада!")
            except Exception:
                db.rollback()
                messagebox.showerror("Ошибка", "Нет в наличии!")
            finally:
                db.close()

        ctk.CTkButton(w, text="+ Добавить запчасть", command=ap).pack(pady=5)

    def warranty_dlg(self):
        sel = self.tree_orders.selection()
        if not sel:
            return
        oid = self.tree_orders.item(sel[0])["values"][0]
        db = SessionLocal()
        if db.query(WarrantyCard).filter(WarrantyCard.order_id == oid).first():
            messagebox.showinfo("Инфо", "Гарантия на этот заказ уже выдана (связь 1:1)!")
            db.close()
            return
        db.add(WarrantyCard(order_id=oid, issue_date=date.today(), warranty_months=6))
        db.commit()
        db.close()
        messagebox.showinfo("Успех", f"Гарантийный талон оформлен для заказа №{oid}!")

    def build_clients_tab(self):
        c = ctk.CTkFrame(self.tab_clients)
        c.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(c, text="Обновить", command=self.load_clients).pack(side="left", padx=5, pady=8)
        if self.current_user.role in ["admin", "receptionist"]:
            ctk.CTkButton(c, text="+ Новый клиент и устройство", fg_color="#2e7d32", command=self.add_cl_dlg).pack(side="left", padx=5, pady=8)

        cols = [("id", "ID", 60), ("fio", "ФИО Клиента", 240), ("ph", "Телефон", 160), ("em", "Email", 190), ("dev", "Устройство", 220), ("sn", "SN", 170)]
        self.tree_clients = self.create_treeview(self.tab_clients, cols)
        self.load_clients()

    def load_clients(self):
        for r in self.tree_clients.get_children():
            self.tree_clients.delete(r)
        db = SessionLocal()
        for d in db.query(Device).order_by(Device.id.desc()).limit(150).all():
            self.tree_clients.insert("", "end", values=(
                d.client.id, d.client.fio, d.client.phone, d.client.email or "-",
                f"{d.model.manufacturer.name} {d.model.name}", d.serial_number
            ))
        db.close()

    def add_cl_dlg(self):
        w = ctk.CTkToplevel(self)
        w.title("Новый клиент")
        w.geometry("380x350")
        w.grab_set()
        db = SessionLocal()
        mm = {f"{m.manufacturer.name} {m.name}": m.id for m in db.query(Model).all()}
        db.close()

        ef = ctk.CTkEntry(w, placeholder_text="ФИО", width=300)
        ef.pack(pady=8)
        ep = ctk.CTkEntry(w, placeholder_text="Телефон", width=300)
        ep.pack(pady=8)
        ee = ctk.CTkEntry(w, placeholder_text="Email", width=300)
        ee.pack(pady=8)
        cb = ctk.CTkComboBox(w, values=list(mm.keys()), width=300)
        cb.pack(pady=8)
        es = ctk.CTkEntry(w, placeholder_text="Серийный номер", width=300)
        es.pack(pady=8)

        def sv():
            if not ef.get() or not es.get():
                return
            db = SessionLocal()
            try:
                cl = Client(fio=ef.get().strip(), phone=ep.get().strip(), email=ee.get().strip())
                db.add(cl)
                db.flush()
                db.add(Device(client_id=cl.id, model_id=mm[cb.get()], serial_number=es.get().strip()))
                db.commit()
                self.load_clients()
                w.destroy()
            except Exception:
                db.rollback()
                messagebox.showerror("Ошибка", "Такой SN уже существует!")
            finally:
                db.close()

        ctk.CTkButton(w, text="Сохранить", command=sv).pack(pady=15)

    def build_parts_tab(self):
        c = ctk.CTkFrame(self.tab_parts)
        c.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(c, text="Обновить склад", command=self.load_parts).pack(side="left", padx=5, pady=8)
        if self.current_user.role == "admin":
            ctk.CTkButton(c, text="Импорт запчастей из CSV (Задание 4)", command=self.imp_csv).pack(side="left", padx=5, pady=8)

        cols = [("id", "ID", 70), ("name", "Наименование запчасти", 450), ("pr", "Цена (руб.)", 150), ("st", "Остаток (шт.)", 180)]
        self.tree_parts = self.create_treeview(self.tab_parts, cols)
        self.load_parts()

    def load_parts(self):
        for r in self.tree_parts.get_children():
            self.tree_parts.delete(r)
        db = SessionLocal()
        for p in db.query(Part).order_by(Part.id).all():
            self.tree_parts.insert("", "end", values=(p.id, p.name, f"{p.price:.2f}", p.stock_quantity))
        db.close()

    def imp_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path:
            return
        db = SessionLocal()
        ok, err = 0, 0
        with open(path, "r", encoding="utf-8-sig") as f:
            for r in csv.reader(f, delimiter=";"):
                try:
                    if len(r) < 3 or r[0].lower() == "name":
                        continue
                    n, pr, q = r[0].strip(), float(r[1]), int(r[2])
                    ex = db.query(Part).filter(Part.name == n).first()
                    if ex:
                        ex.price = pr
                        ex.stock_quantity += q
                    else:
                        db.add(Part(name=n, price=pr, stock_quantity=q))
                    ok += 1
                except Exception:
                    err += 1
        db.commit()
        db.close()
        self.load_parts()
        messagebox.showinfo("Импорт CSV", f"Загружено: {ok}, ошибок: {err}")


if __name__ == "__main__":
    ServiceCenterApp().mainloop()
