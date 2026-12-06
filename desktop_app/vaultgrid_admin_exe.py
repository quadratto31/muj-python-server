#!/usr/bin/env python3
"""
VaultGrid Admin Console (.EXE) — Desktopová aplikace pro správce serverů a firemních PC
- Přihlášení k vlastnímu VaultGrid serveru (Master i klientský uzel)
- Přehled serveru, kvót, Audit Logu & otevření OS Desktopu v nativním okně
- Správa všech firemních PC (Online/Offline, Wake-on-LAN, Hromadný PowerShell, TeamViewer, Zamknout)
- Správa uživatelů a rolí přímo z Windows aplikace
- UniFi Fleet Control (pro Master správce: správa uzlů a zakládání nových serverů)
"""
import os
import json
import queue
import shutil
import threading
import subprocess
import webbrowser
import urllib.request
import urllib.error
import http.cookiejar
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

ADMIN_VERSION = "1.0.0"
APP_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "VaultGridAdmin")
os.makedirs(APP_DIR, exist_ok=True)
CFG_PATH = os.path.join(APP_DIR, "admin_cfg.json")


class ApiClient:
    def __init__(self) -> None:
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))
        self.base_url = ""

    def login(self, base_url: str, username: str, password: str, totp: str = "") -> dict:
        self.base_url = base_url.rstrip("/")
        req = urllib.request.Request(
            f"{self.base_url}/api/auth/login",
            data=json.dumps({"username": username, "password": password, "totp_code": totp}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with self.opener.open(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            body = he.read().decode("utf-8", errors="replace")
            try:
                return json.loads(body)
            except Exception:
                raise RuntimeError(body)

    def get(self, path: str) -> dict:
        with self.opener.open(f"{self.base_url}{path}", timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))

    def post(self, path: str, payload: dict | None = None) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload or {}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.opener.open(req, timeout=25) as r:
            return json.loads(r.read().decode("utf-8"))


def open_native_app_window(url: str) -> None:
    """Otevře rozhraní v čistém aplikačním okně Edge/Chrome bez adresního řádku."""
    for exe in (
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ):
        if os.path.exists(exe):
            subprocess.Popen([exe, f"--app={url}"])
            return
    webbrowser.open(url)


class VaultGridAdminApp:
    def __init__(self) -> None:
        self.api = ApiClient()
        self.boot: dict = {}
        self.pcs: list = []
        self.root = tk.Tk()
        self.root.title(f"VaultGrid Admin Console v{ADMIN_VERSION}")
        self.root.geometry("980x680")
        self.root.configure(bg="#060a12")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#060a12", borderwidth=0)
        style.configure("TNotebook.Tab", background="#111928", foreground="#cbd5e1", padding=[14, 7])
        style.map("TNotebook.Tab", background=[("selected", "#1e293b")], foreground=[("selected", "#38bdf8")])
        style.configure("Treeview", background="#0d1424", foreground="#f8fafc", fieldbackground="#0d1424", rowheight=26)
        style.configure("Treeview.Heading", background="#172133", foreground="#94a3b8")

        self._build_login_bar()
        self._build_tabs()
        self._load_saved_cfg()

    def _load_saved_cfg(self):
        if os.path.exists(CFG_PATH):
            try:
                d = json.load(open(CFG_PATH, "r", encoding="utf-8"))
                self.e_url.delete(0, "end"); self.e_url.insert(0, d.get("url", "https://vault-grid.onrender.com"))
                self.e_user.delete(0, "end"); self.e_user.insert(0, d.get("user", "admin"))
            except Exception:
                pass

    def _build_login_bar(self):
        bar = tk.Frame(self.root, bg="#0d1424", padx=14, pady=10)
        bar.pack(fill="x")
        tk.Label(bar, text="⚡ VaultGrid Admin", fg="#38bdf8", bg="#0d1424", font=("Segoe UI", 13, "bold")).pack(side="left", padx=(0, 12))

        tk.Label(bar, text="Server:", fg="#94a3b8", bg="#0d1424").pack(side="left")
        self.e_url = tk.Entry(bar, width=30, bg="#060a12", fg="#fff", insertbackground="#fff", relief="flat")
        self.e_url.insert(0, "https://vault-grid.onrender.com")
        self.e_url.pack(side="left", padx=5, ipady=4)

        tk.Label(bar, text="Účet:", fg="#94a3b8", bg="#0d1424").pack(side="left")
        self.e_user = tk.Entry(bar, width=14, bg="#060a12", fg="#fff", insertbackground="#fff", relief="flat")
        self.e_user.insert(0, "admin")
        self.e_user.pack(side="left", padx=5, ipady=4)

        tk.Label(bar, text="Heslo:", fg="#94a3b8", bg="#0d1424").pack(side="left")
        self.e_pass = tk.Entry(bar, width=14, show="*", bg="#060a12", fg="#fff", insertbackground="#fff", relief="flat")
        self.e_pass.pack(side="left", padx=5, ipady=4)

        tk.Button(bar, text="Připojit se", command=self.do_login, bg="#38bdf8", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=4).pack(side="left", padx=6)
        self.lbl_status = tk.Label(bar, text="Nepřipojeno", fg="#f59e0b", bg="#0d1424", font=("Segoe UI", 9, "bold"))
        self.lbl_status.pack(side="right")

    def _build_tabs(self):
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=12, pady=12)

        # TAB 1: SERVER & PŘEHLED
        t1 = tk.Frame(self.nb, bg="#060a12", padx=14, pady=14)
        self.nb.add(t1, text="🏠 Přehled Serveru")
        self.txt_info = tk.Text(t1, height=14, bg="#0d1424", fg="#e2e8f0", font=("Consolas", 10), relief="flat", padx=12, pady=12)
        self.txt_info.pack(fill="both", expand=True, pady=(0, 12))
        b1 = tk.Frame(t1, bg="#060a12")
        b1.pack(fill="x")
        tk.Button(b1, text="🔄 Obnovit data", command=self.refresh_all, bg="#1e293b", fg="#fff", relief="flat", padx=12, pady=7).pack(side="left", padx=(0, 8))
        tk.Button(b1, text="✨ Otevřít OS Desktop (App okno)", command=lambda: open_native_app_window(self.e_url.get().rstrip("/") + "/desktop"), bg="#38bdf8", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=7).pack(side="left", padx=(0, 8))
        tk.Button(b1, text="⚙️ Otevřít OMV Panel", command=lambda: open_native_app_window(self.e_url.get().rstrip("/") + "/"), bg="#6366f1", fg="#fff", relief="flat", padx=12, pady=7).pack(side="left")

        # TAB 2: SPRÁVA POČÍTAČŮ (BRIDGE + WOL + POWERSHELL)
        t2 = tk.Frame(self.nb, bg="#060a12", padx=14, pady=14)
        self.nb.add(t2, text="🖥️ Firemní Počítače")
        self.tree_pc = ttk.Treeview(t2, columns=("name", "state", "cpu", "ram", "mac", "ip"), show="headings", height=10)
        for col, txt, w in [("name", "Počítač", 200), ("state", "Stav", 90), ("cpu", "CPU %", 80), ("ram", "RAM %", 80), ("mac", "MAC Adresa", 160), ("ip", "Lokální IP", 130)]:
            self.tree_pc.heading(col, text=txt)
            self.tree_pc.column(col, width=w)
        self.tree_pc.pack(fill="both", expand=True, pady=(0, 10))

        pc_btns = tk.Frame(t2, bg="#060a12")
        pc_btns.pack(fill="x", pady=(0, 8))
        tk.Button(pc_btns, text="⚡ Zapnout PC (WoL)", command=self.pc_wake, bg="#10b981", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=6).pack(side="left", padx=(0, 6))
        tk.Button(pc_btns, text="🖱️ TeamViewer v okně", command=lambda: open_native_app_window(self.e_url.get().rstrip("/") + "/my-pc"), bg="#38bdf8", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=6).pack(side="left", padx=(0, 6))
        tk.Button(pc_btns, text="🔒 Zamknout PC", command=lambda: self.pc_cmd("lock_pc"), bg="#1e293b", fg="#fff", relief="flat", padx=10, pady=6).pack(side="left", padx=(0, 6))
        tk.Button(pc_btns, text="💿 Připojit Z:\\ na PC", command=lambda: self.pc_cmd("mount_webdav"), bg="#1e293b", fg="#fff", relief="flat", padx=10, pady=6).pack(side="left", padx=(0, 6))
        tk.Button(pc_btns, text="⌨️ Spustit PowerShell", command=self.pc_shell, bg="#6366f1", fg="#fff", relief="flat", padx=10, pady=6).pack(side="left")

        # TAB 3: UŽIVATELÉ & ROLE
        t3 = tk.Frame(self.nb, bg="#060a12", padx=14, pady=14)
        self.nb.add(t3, text="👥 Uživatelé & Role")
        self.tree_u = ttk.Treeview(t3, columns=("uname", "dname", "email", "role", "2fa"), show="headings", height=12)
        for col, txt, w in [("uname", "Login", 140), ("dname", "Jméno", 180), ("email", "E-mail", 220), ("role", "Role", 110), ("2fa", "2FA", 80)]:
            self.tree_u.heading(col, text=txt)
            self.tree_u.column(col, width=w)
        self.tree_u.pack(fill="both", expand=True, pady=(0, 10))
        ub = tk.Frame(t3, bg="#060a12")
        ub.pack(fill="x")
        tk.Button(ub, text="+ Nový uživatel", command=self.add_user, bg="#38bdf8", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=6).pack(side="left", padx=(0, 8))
        tk.Button(ub, text="Změnit roli vybranému", command=self.change_role, bg="#1e293b", fg="#fff", relief="flat", padx=12, pady=6).pack(side="left")

        # TAB 4: UNIFI FLEET CONTROL (MASTER)
        t4 = tk.Frame(self.nb, bg="#060a12", padx=14, pady=14)
        self.nb.add(t4, text="🌐 Flotila Serverů (Master)")
        self.tree_f = ttk.Treeview(t4, columns=("nid", "name", "plan", "status", "url"), show="headings", height=12)
        for col, txt, w in [("nid", "NODE_ID", 130), ("name", "Instance", 210), ("plan", "Tarif", 110), ("status", "Stav", 110), ("url", "URL", 280)]:
            self.tree_f.heading(col, text=txt)
            self.tree_f.column(col, width=w)
        self.tree_f.pack(fill="both", expand=True, pady=(0, 10))
        fb = tk.Frame(t4, bg="#060a12")
        fb.pack(fill="x")
        tk.Button(fb, text="+ Založit nový server", command=self.provision_node, bg="#10b981", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=6).pack(side="left", padx=(0, 8))
        tk.Button(fb, text="Otevřít vybraný server", command=self.open_node_url, bg="#1e293b", fg="#fff", relief="flat", padx=12, pady=6).pack(side="left")

    def do_login(self):
        url = self.e_url.get().strip().rstrip("/")
        user = self.e_user.get().strip()
        pw = self.e_pass.get()
        try:
            res = self.api.login(url, user, pw)
            if res.get("requires_2fa"):
                code = simpledialog.askstring("2FA Ověření", "Zadejte 6místný kód z Authenticatoru:", parent=self.root)
                if not code:
                    return
                res = self.api.login(url, user, pw, code.strip())
            if not res.get("ok"):
                messagebox.showerror("Přihlášení", res.get("detail", "Chyba přihlášení"))
                return
            json.dump({"url": url, "user": user}, open(CFG_PATH, "w", encoding="utf-8"))
            self.lbl_status.config(text=f"ONLINE ({user})", fg="#34d399")
            self.refresh_all()
        except Exception as exc:
            messagebox.showerror("Chyba", str(exc))

    def refresh_all(self):
        try:
            self.boot = self.api.get("/api/bootstrap")
            pc_res = self.api.get("/api/pc/status")
            self.pcs = pc_res.get("agents", [])

            c = self.boot.get("config", {})
            used_mb = round((self.boot.get("storage_used_bytes", 0)) / (1024 * 1024), 2)
            logs = "\n".join(f"  [{l.get('level','INFO')}] {l.get('actor')}: {l.get('detail', l.get('action'))}" for l in (self.boot.get("audit_logs") or [])[:10])
            self.txt_info.delete("1.0", "end")
            self.txt_info.insert("1.0", (
                f"Instance:     {c.get('instance_name')} ({c.get('edition_tag')})\n"
                f"NODE_ID:      {c.get('node_id')}  |  Tarif: {str(c.get('plan','')).upper()}\n"
                f"Úložiště:     {used_mb} MB / {c.get('quota_mb')} MB\n"
                f"Supabase:     {'ONLINE' if self.boot.get('supabase_connected') else 'FALLBACK'}  |  HF: {'ONLINE' if self.boot.get('hf_connected') else 'CACHE'}\n"
                f"Uživatelé:    {len(self.boot.get('users', []))}  |  Soubory/složky: {len(self.boot.get('files', []))}\n"
                f"Připojená PC: {sum(1 for p in self.pcs if p.get('online'))} online / {len(self.pcs)} celkem\n\n"
                f"Poslední události (Audit Log):\n{logs}"
            ))

            self.tree_pc.delete(*self.tree_pc.get_children())
            for p in self.pcs:
                st = p.get("stats") or {}
                self.tree_pc.insert("", "end", iid=p["agent_id"], values=(p["pc_name"], "ONLINE" if p.get("online") else "OFFLINE", st.get("cpu", "-"), st.get("ram", "-"), p.get("mac", "-"), p.get("local_ip", "-")))

            self.tree_u.delete(*self.tree_u.get_children())
            for u in self.boot.get("users", []):
                self.tree_u.insert("", "end", iid=u["username"], values=(u["username"], u.get("display_name", ""), u.get("email", ""), u.get("role", ""), "ANO" if u.get("totp_enabled") else "NE"))

            self.tree_f.delete(*self.tree_f.get_children())
            for nid, n in (self.boot.get("fleet_nodes") or {}).items():
                self.tree_f.insert("", "end", iid=nid, values=(nid, n.get("instance_name", ""), n.get("plan", ""), n.get("status", ""), n.get("base_url", "")))
        except Exception as exc:
            messagebox.showerror("Chyba načítání", str(exc))

    def _sel_pc(self) -> str | None:
        sel = self.tree_pc.selection()
        if not sel:
            messagebox.showwarning("Výběr", "Vyberte nejprve počítač v tabulce.")
            return None
        return sel[0]

    def pc_wake(self):
        aid = self._sel_pc()
        if aid:
            res = self.api.post("/api/pc/wake", {"agent_id": aid})
            messagebox.showinfo("Wake-on-LAN", res.get("message", "Odesláno."))

    def pc_cmd(self, cmd: str):
        aid = self._sel_pc()
        if aid:
            res = self.api.post("/api/pc/action", {"agent_id": aid, "action": cmd})
            messagebox.showinfo("Výsledek", res.get("message", "Hotovo."))

    def pc_shell(self):
        aid = self._sel_pc()
        if not aid:
            return
        cmd = simpledialog.askstring("PowerShell", f"Příkaz pro {aid}:", parent=self.root)
        if cmd:
            res = self.api.post("/api/pc/exec", {"agent_id": aid, "command": cmd})
            messagebox.showinfo("Výstup PowerShell", res.get("output", ""))

    def add_user(self):
        un = simpledialog.askstring("Nový uživatel", "Uživatelské jméno:", parent=self.root)
        if not un:
            return
        pw = simpledialog.askstring("Heslo", "Heslo:", show="*", parent=self.root) or "123456"
        role = simpledialog.askstring("Role", "Role (member / editor / teacher / student / admin):", initialvalue="member", parent=self.root) or "member"
        self.api.post("/api/users/create", {"username": un, "display_name": un, "password": pw, "role": role})
        self.refresh_all()

    def change_role(self):
        sel = self.tree_u.selection()
        if not sel:
            return
        role = simpledialog.askstring("Změna role", f"Nová role pro {sel[0]} (member/editor/teacher/student/admin):", parent=self.root)
        if role:
            self.api.post("/api/users/role", {"username": sel[0], "role": role})
            self.refresh_all()

    def provision_node(self):
        nid = simpledialog.askstring("Nový server", "NODE_ID (malá písmena a pomlčky):", parent=self.root)
        if not nid:
            return
        name = simpledialog.askstring("Název", "Název instance:", initialvalue=f"VaultGrid ({nid})", parent=self.root)
        plan = simpledialog.askstring("Tarif", "Tarif (free / pro / business / nxt_school / enterprise):", initialvalue="business", parent=self.root) or "business"
        res = self.api.post("/api/fleet/nodes/provision", {"node_id": nid, "instance_name": name, "plan": plan})
        messagebox.showinfo("Server založen", f"{res.get('render_status')}\nURL: {res.get('base_url')}")
        self.refresh_all()

    def open_node_url(self):
        sel = self.tree_f.selection()
        if sel:
            url = self.tree_f.item(sel[0], "values")[4]
            if url:
                open_native_app_window(url)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    VaultGridAdminApp().run()
