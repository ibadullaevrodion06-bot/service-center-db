import os
import subprocess
from tkinter import messagebox, filedialog
from datetime import datetime
from database import SessionLocal
from models import AppUser, Client
ctk = __import__("customtkinter")

PG_BIN_PATH = r"C:\Program Files\PostgreSQL\19\bin"
for v in ["19", "18", "17", "16", "15"]:
    p = f"C:\Program Files\PostgreSQL\\{v}\\bin"
    if os.path.exists(p):
        PG_BIN_PATH = p
        break

def build_admin_ui(parent, create_tree_fn, reload_orders_fn):
    ctrl = ctk.CTkFrame(parent)
    ctrl.pack(fill="x", padx=10, pady=5)

    cols = [("id", "ID", 60), ("login", "Ð›Ð¾Ð³Ð¸Ð½", 180), ("role", "Ð Ð¾Ð»ÑŒ", 180), ("blocked", "Ð¡Ð²Ð°Ñ‚ÑƒÑ Ð±Ð»Ð¾ÐºÐ¸Ñ€Ð¾Ð²ÐºÐ¸", 180)]
    tree_users = create_tree_fn(parent, cols)

    def load_users():
        for r in tree_users.get_children(): tree_users.delete(r)
        db = SessionLocal()
        for u in db.query(AppUser).order_by(AppUser.id).all():
            tree_users.insert("", "end", values=(u.id, u.username, u.role, "Ð—ÐÐ‘Ð›ÐžÐšÐ˜Ð ÐžÐ’ÐÐ" if u.is_blocked else "ÐÐºÑ‚Ð¸Ð²ÐµÐ½"))
        db.close()

    def toggle_block():
        sel = tree_users.selection()
        if not sel: return
        uid = tree_users.item(sel[0],["values"][0]
        db = SessionLocal()
        u = db.query(AppUser).filter(AppUser.id == uid).first()
        if u.username == "admin":
            messagebox.showwarning("ÐžÑˆÐ¸Ð±ÐºÐ°", "ÐœÐµÐ»ÑŒÐ·Ñ Ð·Ð°Ð±Ð»Ð¾ÐºÐ¸Ñ€Ð¾Ð²Ð°Ñ‚ÑŒ Ð³Ð»Ð°Ð²Ð½Ð¾Ð³Ð¾ Ð°Ð´Ð¼Ð¸Ð½Ð¸ÑÑ‚Ñ€Ð°Ñ‚Ð¾Ñ€Ð°!")
            db.close()
            return
        u.is_blocked = not u.is_blocked
        db.commit()
        db.close()
        load_users()

    def test_restrict():
        db = SessionLocal()
        try:
            c = db.query(Client).first()
            db.delete(c)
            db.commit()
        except Exception:
            db.rollback()
            messagebox.showinfo("Ð¡ÑÑ‹Ð»Ð¾Ñ‡Ð½Ð°Ñ Ñ†ÐµÐ»Ð¾ÑÑ‚Ð½Ð¾ÑÑ‚ÑŒ (ON DELETE RESTRICT)", "Ð¡Ð¸ÑÑ‚ÐµÐ¼Ð° Ð·Ð°Ñ‰Ð¸Ñ‚Ð¸Ð»Ð° ÐºÐ»Ð¸ÐµÐ½Ñ‚Ð° Ð¾Ñ‚ ÑƒÐ´Ð°Ð»ÐµÐ½Ð¸Ñ: ÑƒÐ½Ðµ ÐµÑÑ‚ÑŒ Ð·Ð°Ñ€ÐµÐ³Ð¸ÑÑ‚Ñ€Ð¸Ñ€Ð¾Ð²Ð°Ð½Ð½Ñ‹Ðµ ÑƒÑÑ‚Ñ€Ð¾Ð¹ÑÑ‚Ð²Ð° Ð¸ Ð·Ð°ÐºÐ°Ð·Ñ‹!")
        finally:
            db.close()

    def backup_db():
        os.makedirs("backups", exist_ok=True)
        fname = f"backups/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dump"
        pg_dump_exe = os.path.join(PG_BIN_PATH, "pg_dump.exe")
        env = os.environ.copy()
        env["PGPASSWORD"] = os.getenv("PG_PASSWORD", "1234")
        try:
            subprocess.run([pg_dump_exe, "-U", "postgres", "-h", "localhost", "-F", "c", "-f", fname, "service_center_db"], env=env, check=True)
            now = datetime.now().timestamp()
            for f in os.listdir("backups"):
                fp = os.path.join("backups", f)
                if os.path.isfile(fp) and now - os.path.getmtime(fp) > 7 * 86400:
                    os.remove(fp)
            with open("backups/backup_log.txt", "a", encoding="utf-8") as log:
                log.write(f"[{datetime.now()}] SUCCESS: {fname}\n")
            messagebox.showinfo("Ð ÐµÐ·ÐµÑ€Ð²Ð½Ð¾Ðµ ÐºÐ¾Ð¿Ð¸Ñ€Ð¾Ð²Ð°Ð½Ð¸Ðµ", f"Ð‘ÑÐºÐ°Ð¿ ÑÐ¾Ð·Ð´Ð°Ð½:\n{fname}")
        except Exception as e:
            with open("backups/backup_log.txt", "a", encoding="utf-8") as log:
                log.w&—FR†b%·¶FFWF–ÖRææ÷r‚—ÕÒU%$õ#¢¶WÕÆâ"¢ÖW76vV&÷‚ç6†÷vW'&÷"‚-	í­uöGV×"Âb-	ÍR=M½íÂí}M-ÂÝ­ó¢¶WÒ" ¢FVb&W7F÷&UöF"‚“ ¢F‚Òf–ÆVF–Æöræ6¶÷Væf–ÆVæÖR†–æ—F–ÆF—#Ò&&6·W2"Âf–ÆWG—W3Õ²‚$&6·Wf–ÆW2"Â"¢æGV×"•Ò¢–bæ÷BFƒ¢&WGW&à¢u÷&W7F÷&UöW†RÒ÷2çF‚æ¦ö–â…uô$”åõD‚Â'u÷&W7F÷&RæW†R"¢VçbÒ÷2æVçf—&öâæ6÷’‚¢Vçe²%u55tõ$B%ÒÒ÷2ævWFVçb‚%uõ55tõ$B"Â##3B"¢G'“ ¢7V'&ö6W72ç'Vâ…·u÷&W7F÷&UöW†RÂ"ÕR"Â'÷7Fw&W2"Â"Ö‚"Â&Æö6Æ†÷7B"Â"ÒÖ6ÆVâ"Â"ÒÖ–bÖW†—7G2"Â"ÖB"Â'6W'f–6Uö6VçFW%öF""ÂF…ÒÂVçcÖVçbÂ6†V6³ÕG'VR¢&VÆöEö÷&FW'5öfâ‚¢ÖW76vV&÷‚ç6†÷v–æfò‚-	-í-Ýí-½]ÝR		B"Â-	}MÝÝ½R=ý]Ýâ-í-Ýí-½]Ýr]}]-Ýí’­íý‚"¢W†6WBW†6WF–öâ2S ¢ÖW76vV&÷‚ç6†÷vW'&÷"‚-	í­u÷&W7F÷&R"Âb-	í­-í-Ýí-½]Ýó¢¶WÒ" ¢7F²ä5F´'WGFöâ†7G&ÂÂFW‡CÒ-	}½í­í--Âò
}½í­í--Â"Âfuö6öÆ÷#Ò"6#33“3’"Â6öÖÖæC×FövvÆUö&Æö6²’ç6²‡6–FSÒ&ÆVgB"ÂGƒÓRÂG“Ó‚¢7F²ä5F´'WGFöâ†7G&ÂÂFW‡CÒ-
=M½-Â}ý‚­½]Ý-„ôâDTÄUDR’"Â6öÖÖæC×FW7E÷&W7G&–7B’ç6²‡6–FSÒ&ÆVgB"ÂGƒÓRÂG“Ó‚¢7F²ä5F´'WGFöâ†7G&ÂÂFW‡CÒ-
í}M-ÂÝ­ò‡uöGV×’"Âfuö6öÆ÷#Ò"3cS3†B"Â6öÖÖæCÖ&6·WöF"’ç6²‡6–FSÒ'&–v‡B"ÂGƒÓRÂG“Ó‚¢7F²ä5F´'WGFöâ†7G&ÂÂFW‡CÒ-	-í-Ýí--Â‡u÷&W7F÷&R’"Âfuö6öÆ÷#Ò"3&SvC3""Â6öÖÖæC×&W7F÷&UöF"’ç6²‡6–FSÒ'&–v‡B"ÂGƒÓRÂG“Ó‚¢ÆöE÷W6W'2‚ 