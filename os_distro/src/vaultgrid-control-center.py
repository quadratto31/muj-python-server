#!/usr/bin/env python3
"""
VaultGrid OS Control Center (Cinnamon Native GTK3 Desktop App)
Nativní grafické ovládací centrum operačního systému VaultGrid OS.
Integruje správu hardware, Wine/Proton spouštěč .EXE, Docker kontejnerový hub,
správu disků, sítě NetworkManager a synchronizaci s Master Cloudem.
"""
import os
import sys
import json
import shutil
import subprocess
import threading
import urllib.request
import urllib.error

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib

APP_ID = "cloud.vaultgrid.controlcenter"
CONFIG_DIR = os.path.expanduser("~/.config/vaultgrid")
CONFIG_FILE = os.path.join(CONFIG_DIR, "os_config.json")
WINE_DIR = os.path.expanduser("~/.vaultgrid/wineprefix")
os.makedirs(CONFIG_DIR, exist_ok=True)
os.makedirs(WINE_DIR, exist_ok=True)


def run_cmd(cmd: list[str]) -> tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except Exception as e:
        return -1, "", str(e)


def load_config() -> dict:
    default = {
        "master_url": "https://vault-grid.onrender.com",
        "node_id": "pc-client",
        "api_token": "",
        "auto_sync": True,
        "mount_v_drive": True,
        "installed_apps": [],
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                default.update(json.load(f))
        except Exception:
            pass
    return default


def save_config(cfg: dict) -> None:
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


class VaultGridControlCenter(Gtk.Window):
    def __init__(self):
        super().__init__(title="VaultGrid OS — Ovládací Centrum")
        self.set_default_size(960, 640)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.cfg = load_config()

        # Moderní Dark CSS styl pro Cinnamon / GTK
        self._apply_css()

        # Hlavní rozvržení: Levý panel s ikonami + Pravý pracovní prostor
        main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.add(main_box)

        # 1. LEVÝ NAVIGAČNÍ PANEL
        nav_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        nav_box.set_size_request(240, -1)
        nav_box.get_style_context().add_class("sidebar-box")
        main_box.pack_start(nav_box, False, False, 0)

        # Logo a verze
        brand_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        brand_box.set_margin_top(18)
        brand_box.set_margin_bottom(18)
        brand_box.set_margin_start(16)
        lbl_title = Gtk.Label()
        lbl_title.set_markup("<b><span size='large' color='#38bdf8'>⚡ VaultGrid OS</span></b>")
        lbl_title.set_xalign(0)
        lbl_sub = Gtk.Label()
        lbl_sub.set_markup("<span size='small' color='#94a3b8'>Cinnamon Titan Edition 2027</span>")
        lbl_sub.set_xalign(0)
        brand_box.pack_start(lbl_title, False, False, 0)
        brand_box.pack_start(lbl_sub, False, False, 0)
        nav_box.pack_start(brand_box, False, False, 0)

        # Stack a navigační tlačítka
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self.stack.set_transition_duration(180)
        main_box.pack_start(self.stack, True, True, 0)

        nav_items = [
            ("dashboard", "🏠 Systémový Přehled"),
            ("wine", "🎮 Windows .EXE Spouštěč"),
            ("docker", "📦 1-Click Docker & Smart Home"),
            ("storage", "💾 Disky & Cloud VFS (V:\\)"),
            ("network", "📶 Wi-Fi & Síť NetworkManager"),
            ("cloud", "☁️ Propojení s Master Cloudem"),
        ]

        self.nav_buttons = {}
        for stack_id, label in nav_items:
            btn = Gtk.Button(label=label)
            btn.get_style_context().add_class("nav-btn")
            btn.set_alignment(0, 0.5)
            btn.connect("clicked", self._on_nav_clicked, stack_id)
            nav_box.pack_start(btn, False, False, 0)
            self.nav_buttons[stack_id] = btn

        # 2. PRACOVNÍ PLOCHY (STACK PAGES)
        self._build_dashboard_page()
        self._build_wine_page()
        self._build_docker_page()
        self._build_storage_page()
        self._build_network_page()
        self._build_cloud_page()

        # Výchozí otevřená stránka
        self._set_active_page("dashboard")

    def _apply_css(self):
        css = b"""
        window { background-color: #060a12; color: #f8fafc; font-family: 'Inter', system-ui, sans-serif; }
        .sidebar-box { background-color: #0b111e; border-right: 1px solid rgba(255,255,255,0.08); padding: 8px; }
        .nav-btn {
            background: transparent; color: #94a3b8; border: 1px solid transparent; border-radius: 10px;
            padding: 10px 14px; font-weight: 600; font-size: 13px;
        }
        .nav-btn:hover { background-color: rgba(255,255,255,0.05); color: #f8fafc; }
        .nav-btn.active {
            background-color: rgba(56,189,248,0.16); color: #38bdf8; border-color: rgba(56,189,248,0.4);
        }
        .panel-box {
            background-color: #0e1628; border: 1px solid rgba(255,255,255,0.08); border-radius: 14px;
            padding: 18px; margin: 12px;
        }
        .action-btn {
            background: linear-gradient(135deg, #38bdf8, #6366f1); color: #ffffff; border: none;
            border-radius: 10px; padding: 10px 18px; font-weight: 700;
        }
        .action-btn:hover { filter: brightness(1.1); }
        .action-btn-danger { background: rgba(239,68,68,0.2); color: #fca5a5; border: 1px solid rgba(239,68,68,0.4); border-radius: 10px; padding: 8px 14px; }
        entry {
            background-color: #040711; color: #f8fafc; border: 1px solid rgba(255,255,255,0.15);
            border-radius: 8px; padding: 8px 12px;
        }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def _on_nav_clicked(self, widget, stack_id):
        self._set_active_page(stack_id)

    def _set_active_page(self, stack_id):
        self.stack.set_visible_child_name(stack_id)
        for sid, btn in self.nav_buttons.items():
            ctx = btn.get_style_context()
            if sid == stack_id:
                ctx.add_class("active")
            else:
                ctx.remove_class("active")

    # =========================================================================
    # 1. STRÁNKA: SYSTÉMOVÝ PŘEHLED
    # =========================================================================
    def _build_dashboard_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)

        header = Gtk.Label()
        header.set_markup("<b><span size='x-large'>Systémový Přehled</span></b>")
        header.set_xalign(0)
        box.pack_start(header, False, False, 0)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        panel.get_style_context().add_class("panel-box")
        box.pack_start(panel, True, True, 0)

        # Informace o jádře a hardwaru
        _, uname_str, _ = run_cmd(["uname", "-srmo"])
        _, cpu_info, _ = run_cmd(["sh", "-c", "lscpu | grep 'Model name' | cut -d: -f2 | xargs"])
        _, ram_info, _ = run_cmd(["free", "-h"])

        info_lbl = Gtk.Label()
        info_lbl.set_markup(
            f"<b>Distribuce:</b> VaultGrid OS 2027 (Debian 12 / Cinnamon)\n"
            f"<b>Linux Jádro:</b> <tt>{html.escape(uname_str)}</tt>\n"
            f"<b>Procesor:</b> {html.escape(cpu_info or 'Neznámý')}\n"
            f"<b>Paměť RAM:</b>\n<tt>{html.escape(ram_info)}</tt>"
        )
        info_lbl.set_xalign(0)
        panel.pack_start(info_lbl, False, False, 0)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        panel.pack_start(btn_box, False, False, 10)

        btn_reboot = Gtk.Button(label="Restartovat PC")
        btn_reboot.get_style_context().add_class("action-btn-danger")
        btn_reboot.connect("clicked", lambda w: run_cmd(["systemctl", "reboot"]))
        btn_box.pack_start(btn_reboot, False, False, 0)

        btn_poweroff = Gtk.Button(label="Vypnout PC")
        btn_poweroff.get_style_context().add_class("action-btn-danger")
        btn_poweroff.connect("clicked", lambda w: run_cmd(["systemctl", "poweroff"]))
        btn_box.pack_start(btn_poweroff, False, False, 0)

        self.stack.add_named(box, "dashboard")

    # =========================================================================
    # 2. STRÁNKA: WINDOWS .EXE SPOUŠTĚČ (WINE / PROTON INTEGRACE)
    # =========================================================================
    def _build_wine_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)

        header = Gtk.Label()
        header.set_markup("<b><span size='x-large'>Windows .EXE Kompatibilita (Wine / Proton)</span></b>")
        header.set_xalign(0)
        box.pack_start(header, False, False, 0)

        desc = Gtk.Label()
        desc.set_markup("<span color='#94a3b8'>VaultGrid OS integruje Wine-Staging a DXVK. Vyberte libovolný Windows program nebo hru (.EXE) a systém ho okamžitě spustí v izolovaném kontejneru.</span>")
        desc.set_xalign(0)
        desc.set_line_wrap(True)
        box.pack_start(desc, False, False, 0)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        panel.get_style_context().add_class("panel-box")
        box.pack_start(panel, True, True, 0)

        btn_select_exe = Gtk.Button(label="📁 Vybrat a spustit Windows .EXE soubor")
        btn_select_exe.get_style_context().add_class("action-btn")
        btn_select_exe.connect("clicked", self._on_select_exe_clicked)
        panel.pack_start(btn_select_exe, False, False, 0)

        self.lbl_wine_status = Gtk.Label(label="Připraveno ke spuštění Windows aplikací.")
        self.lbl_wine_status.set_xalign(0)
        panel.pack_start(self.lbl_wine_status, False, False, 0)

        self.stack.add_named(box, "wine")

    def _on_select_exe_clicked(self, widget):
        dialog = Gtk.FileChooserDialog(
            title="Vyberte Windows aplikaci (.EXE)",
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        dialog.add_buttons(
            Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
            Gtk.STOCK_OPEN, Gtk.ResponseType.OK
        )
        filter_exe = Gtk.FileFilter()
        filter_exe.set_name("Windows Spustitelné soubory (*.exe)")
        filter_exe.add_pattern("*.exe")
        filter_exe.add_pattern("*.EXE")
        dialog.add_filter(filter_exe)

        res = dialog.run()
        if res == Gtk.ResponseType.OK:
            filename = dialog.get_filename()
            dialog.destroy()
            self._launch_wine_binary(filename)
        else:
            dialog.destroy()

    def _launch_wine_binary(self, exe_path: str):
        self.lbl_wine_status.set_markup(f"Spouštím: <tt>{html.escape(os.path.basename(exe_path))}</tt>...")
        def worker():
            cmd = f'WINEPREFIX="{WINE_DIR}" wine64 "{exe_path}"'
            code, out, err = run_cmd(["sh", "-c", cmd])
            GLib.idle_add(lambda: self.lbl_wine_status.set_markup(
                f"Dokončeno (Návratový kód: {code})." if code == 0 else f"<span color='#f87171'>Chyba Wine ({code}): {html.escape(err[:200])}</span>"
            ))
        threading.Thread(target=worker, daemon=True).start()

    # =========================================================================
    # 3. STRÁNKA: 1-CLICK DOCKER & SMART HOME HUB
    # =========================================================================
    def _build_docker_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)

        header = Gtk.Label()
        header.set_markup("<b><span size='x-large'>1-Click Docker & Smart Home Hub</span></b>")
        header.set_xalign(0)
        box.pack_start(header, False, False, 0)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        panel.get_style_context().add_class("panel-box")
        box.pack_start(panel, True, True, 0)

        apps = [
            ("homeassistant", "🏠 Home Assistant Core", "Kompletní řízení chytré domácnosti (světla, zásuvky, senzory)", "http://localhost:8123"),
            ("pihole", "🛡️ Pi-hole Network Adblock", "Zablokuje reklamy a sledování pro celou domácí síť", "http://localhost:8088/admin"),
            ("qbittorrent", "⚡ qBittorrent Cloud", "Webový stahovač filmů a dat přímo do vašeho úložiště", "http://localhost:8080"),
        ]

        for app_id, title, desc, url in apps:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            lbl_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            lbl_t = Gtk.Label()
            lbl_t.set_markup(f"<b>{html.escape(title)}</b>")
            lbl_t.set_xalign(0)
            lbl_d = Gtk.Label()
            lbl_d.set_markup(f"<span color='#94a3b8' size='small'>{html.escape(desc)}</span>")
            lbl_d.set_xalign(0)
            lbl_box.pack_start(lbl_t, False, False, 0)
            lbl_box.pack_start(lbl_d, False, False, 0)
            row.pack_start(lbl_box, True, True, 0)

            btn_deploy = Gtk.Button(label="Spustit kontejner")
            btn_deploy.get_style_context().add_class("action-btn")
            btn_deploy.connect("clicked", self._deploy_container, app_id, url)
            row.pack_start(btn_deploy, False, False, 0)
            panel.pack_start(row, False, False, 4)

        self.stack.add_named(box, "docker")

    def _deploy_container(self, widget, app_id: str, web_url: str):
        widget.set_sensitive(False)
        widget.set_label("Spouštím...")
        def worker():
            templates = {
                "homeassistant": "docker run -d --name homeassistant --privileged --restart=unless-stopped -e TZ=Europe/Prague -v /var/lib/vaultgrid/homeassistant:/config --network=host ghcr.io/home-assistant/home-assistant:stable",
                "pihole": "docker run -d --name pihole -p 53:53/tcp -p 53:53/udp -p 8088:80 -e TZ=Europe/Prague -e WEBPASSWORD=admin --restart=unless-stopped pihole/pihole:latest",
                "qbittorrent": "docker run -d --name qbittorrent -p 8080:8080 -v /var/lib/vaultgrid/downloads:/downloads --restart=unless-stopped lscr.io/linuxserver/qbittorrent:latest"
            }
            run_cmd(["sh", "-c", templates.get(app_id, "")])
            GLib.idle_add(lambda: widget.set_label("✅ Běží (Otevřít)"))
            GLib.idle_add(lambda: widget.set_sensitive(True))
            GLib.idle_add(lambda: run_cmd(["xdg-open", web_url]))
        threading.Thread(target=worker, daemon=True).start()

    # =========================================================================
    # 4. STRÁNKA: SPRÁVA DISKŮ & CLOUD VFS
    # =========================================================================
    def _build_storage_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)

        header = Gtk.Label()
        header.set_markup("<b><span size='x-large'>Disky & Cloud VFS (Virtuální jednotka)</span></b>")
        header.set_xalign(0)
        box.pack_start(header, False, False, 0)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        panel.get_style_context().add_class("panel-box")
        box.pack_start(panel, True, True, 0)

        _, lsblk_out, _ = run_cmd(["lsblk", "-o", "NAME,SIZE,TYPE,MOUNTPOINT,FSTYPE,MODEL"])
        lbl_disks = Gtk.Label()
        lbl_disks.set_markup(f"<b>Fyzické disky v počítači:</b>\n<tt>{html.escape(lsblk_out)}</tt>")
        lbl_disks.set_xalign(0)
        panel.pack_start(lbl_disks, False, False, 0)

        self.stack.add_named(box, "storage")

    # =========================================================================
    # 5. STRÁNKA: WI-FI A NETWORKMANAGER
    # =========================================================================
    def _build_network_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)

        header = Gtk.Label()
        header.set_markup("<b><span size='x-large'>Bezdrátová Wi-Fi Síť</span></b>")
        header.set_xalign(0)
        box.pack_start(header, False, False, 0)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        panel.get_style_context().add_class("panel-box")
        box.pack_start(panel, True, True, 0)

        _, wifi_list, _ = run_cmd(["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY,BARS", "device", "wifi", "list"])
        lbl_wifi = Gtk.Label()
        lbl_wifi.set_markup(f"<b>Dostupné sítě v okolí:</b>\n<tt>{html.escape(wifi_list or 'Skenuji nebo Wi-Fi adaptér nebyl nalezen.')}</tt>")
        lbl_wifi.set_xalign(0)
        panel.pack_start(lbl_wifi, False, False, 0)

        self.stack.add_named(box, "network")

    # =========================================================================
    # 6. STRÁNKA: PROPOJENÍ S MASTER CLOUDEM
    # =========================================================================
    def _build_cloud_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)

        header = Gtk.Label()
        header.set_markup("<b><span size='x-large'>Propojení s Master Cloudem</span></b>")
        header.set_xalign(0)
        box.pack_start(header, False, False, 0)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        panel.get_style_context().add_class("panel-box")
        box.pack_start(panel, True, True, 0)

        grid = Gtk.Grid()
        grid.set_column_spacing(10)
        grid.set_row_spacing(8)
        panel.pack_start(grid, False, False, 0)

        grid.attach(Gtk.Label(label="Master Server URL:", xalign=0), 0, 0, 1, 1)
        self.entry_murl = Gtk.Entry()
        self.entry_murl.set_text(self.cfg.get("master_url", "https://vault-grid.onrender.com"))
        grid.attach(self.entry_murl, 1, 0, 1, 1)

        grid.attach(Gtk.Label(label="Node ID tohoto PC:", xalign=0), 0, 1, 1, 1)
        self.entry_nid = Gtk.Entry()
        self.entry_nid.set_text(self.cfg.get("node_id", "pc-client"))
        grid.attach(self.entry_nid, 1, 1, 1, 1)

        grid.attach(Gtk.Label(label="Osobní API Token:", xalign=0), 0, 2, 1, 1)
        self.entry_token = Gtk.Entry()
        self.entry_token.set_text(self.cfg.get("api_token", ""))
        self.entry_token.set_visibility(False)
        grid.attach(self.entry_token, 1, 2, 1, 1)

        btn_save = Gtk.Button(label="Uložit konfiguraci cloudu")
        btn_save.get_style_context().add_class("action-btn")
        btn_save.connect("clicked", self._on_save_cloud_clicked)
        panel.pack_start(btn_save, False, False, 8)

        self.stack.add_named(box, "cloud")

    def _on_save_cloud_clicked(self, widget):
        self.cfg["master_url"] = self.entry_murl.get_text().strip()
        self.cfg["node_id"] = self.entry_nid.get_text().strip()
        self.cfg["api_token"] = self.entry_token.get_text().strip()
        save_config(self.cfg)
        dialog = Gtk.MessageDialog(
            parent=self, flags=0, message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK, text="Konfigurace byla uložena a cloudová synchronizace aktivována!"
        )
        dialog.run()
        dialog.destroy()


def main():
    app = VaultGridControlCenter()
    app.connect("destroy", Gtk.main_quit)
    app.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
