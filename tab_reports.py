import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime, timedelta
import openpyxl
from sqlalchemy import text
from database import engine_app

ctk = __import__("customtkinter")

def build_reports_ui(parent, username):
    ctrl = ctk.CTkFrame(parent)
    ctrl.pack(fill="x", padx=10, pady=5)

    queries = {
        "1. Выработка и выручка по мастерам": """
            SELECT m.fio AS Мастер, m.specialization AS Специализация,
                   COUNT(wo.id) AS Заказов, COALESCE(SUM(wo.total_cost), 0) AS Выручка
            FROM masters m
            LEFT JOIN work_orders wo ON m.id = wo.master_id AND wo.date_in >= :d_from
            GROUP BY m.id, m.fio, m.specialization
            ORDER BY Выручка DESC;
        """,
        "2. Топ самых популярных услуг сервиса": """
            SELECT w.name AS Услуга, w.price AS Цена,
                   COUNT(pw.id) AS Количество_выполнений, SUM(pw.quantity * w.price) AS Общий_доход
            FROM works w
            JOIN performed_works pw ON w.id = pw.work_id
            JOIN work_orders wo ON pw.order_id = wo.id
            WHERE wo.date_in >= :d_from
            GROUP BY w.id, w.name, w.price
            ORDER BY Количество_выполнений DESC;
        """,
        "3. Запчасти с низким остатком (< 450 шт.)": """
            SELECT id AS Код, name AS Запчасть, price AS Цена, stock_quantity AS Остаток
            FROM parts
            WHERE stock_quantity < 450 AND :d_from IS NOT NULL
            ORDER BY stock_quantity ASC;
        """,
        "4. Статистика заказов по типам устройств": """
            SELECT dt.name AS Тип_устройства, COUNT(wo.id) AS Всего_ремонтов,
                   ROUND(AVG(wo.total_cost), 2) AS Средний_чек
            FROM device_types dt
            JOIN models m ON dt.id = m.type_id
            JOIN devices d ON m.id = d.model_id
            JOIN work_orders wo ON d.id = wo.device_id
            WHERE wo.date_in >= :d_from
            GROUP BY dt.name
            HAVING COUNT(wo.id) > 0
            ORDER BY Всего_ремонтов DESC;
        """,
        "5. Реестр выданных гарантийных талонов": """
            SELECT wc.id AS Талон_№, wo.id AS Заказ_№, c.fio AS Клиент,
                   d.serial_number AS Серийный_номер, wc.issue_date AS Дата_выдачи,
                   wc.warranty_months AS Срок_мес
            FROM warranty_cards wc
            JOIN work_orders wo ON wc.order_id = wo.id
            JOIN devices d ON wo.device_id = d.id
            JOIN clients c ON d.client_id = c.id
            WHERE wc.issue_date >= :d_from
            ORDER BY wc.issue_date DESC LIMIT 150;
        """
    }

    cb_rep = ctk.CTkComboBox(ctrl, values=list(queries.keys()), width=330)
    cb_rep.pack(side="left", padx=5, pady=8)

    ctk.CTkLabel(ctrl, text="С даты:").pack(side="left", padx=(5, 2))
    date_from = ctk.CTkEntry(ctrl, width=105)
    date_from.insert(0, str(date.today() - timedelta(days=365)))
    date_from.pack(side="left", padx=5)

    rep_frame = tk.Frame(parent, bg="#2b2b2b")
    rep_frame.pack(fill="both", expand=True, padx=10, pady=10)
    state = {"cols": [], "rows": []}

    def run_rep():
        for w in rep_frame.winfo_children():
            w.destroy()
        sql = queries[cb_rep.get()]
        df_v = date_from.get().strip() or "2020-01-01"
        try:
            with engine_app.connect() as conn:
                res = conn.execute(text(sql), {"d_from": df_v})
                state["cols"] = list(res.keys())
                state["rows"] = [list(r) for r in res.fetchall()]
        except Exception as e:
            messagebox.showerror("Ошибка", f"Проверьте формат даты (ГГГГ-ММ-ДД): {e}")
            return

        tree = ttk.Treeview(rep_frame, columns=state["cols"], show="headings")
        for c in state["cols"]:
            tree.heading(c, text=c)
            tree.column(c, width=180)
        for row in state["rows"]:
            tree.insert("", "end", values=[str(x) for x in row])
        tree.pack(fill="both", expand=True)

    def exp_xlsx():
        if not state["rows"]:
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")])
        if not path:
            return
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append([f"Отчёт: {cb_rep.get()}"])
        ws.append([f"Параметр: {date_from.get()} | Пользователь: {username} | Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}"])
        ws.append([])
        ws.append(state["cols"])
        for r in state["rows"]:
            ws.append([float(x) if hasattr(x, "is_finite") else str(x) for x in r])
        wb.save(path)
        messagebox.showinfo("Успех", "Отчёт сохранён в Excel!")

    def exp_json():
        if not state["rows"]:
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        payload = {
            "report": cb_rep.get(),
            "date_from": date_from.get(),
            "generated_by": username,
            "generated_at": datetime.now().isoformat(),
            "data": [dict(zip(state["cols"], [str(x) for x in r])) for r in state["rows"]]
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        messagebox.showinfo("Успех", "Отчёт сохранён в JSON!")

    ctk.CTkButton(ctrl, text="Сформировать", command=run_rep).pack(side="left", padx=5)
    ctk.CTkButton(ctrl, text="Excel (.xlsx)", fg_color="#2e7d32", width=100, command=exp_xlsx).pack(side="left", padx=5)
    ctk.CTkButton(ctrl, text="JSON (.json)", width=100, command=exp_json).pack(side="left", padx=5)
    run_rep()
