#!/usr/bin/env bash
# ==============================================================================
# VaultGrid OS (Cinnamon Edition) — Live ISO Builder
# Sestaví bootovatelný hybridní .ISO obraz (UEFI + Legacy BIOS)
# Základ: Debian 12 Bookworm + Linux Kernel 6.8+ + Cinnamon Desktop
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
WORK_DIR="/tmp/vaultgrid_iso_build"
DIST_DIR="${REPO_ROOT}/dist"

echo "=== [1/6] Příprava pracovních adresářů ==="
sudo rm -rf "${WORK_DIR}"
mkdir -p "${WORK_DIR}" "${DIST_DIR}"
cd "${WORK_DIR}"

echo "=== [2/6] Konfigurace Debian Live-Build pro Cinnamon Desktop ==="
lb config \
    --distribution bookworm \
    --architectures amd64 \
    --archive-areas "main contrib non-free non-free-firmware" \
    --bootloader syslinux \
    --bootappend-live "boot=live components locales=cs_CZ.UTF-8 keyboard-layouts=cz,us quiet splash" \
    --image-name "VaultGrid-OS-Cinnamon-x86_64" \
    --iso-application "VaultGrid OS Titan" \
    --iso-publisher "VaultGrid Cloud OS Project" \
    --memtest none

echo "=== [3/6] Definice balíčků (Kernel, Cinnamon, Ovladače, Wine, Docker) ==="
mkdir -p config/package-lists

cat << 'EOF' > config/package-lists/vaultgrid-core.list.chroot
# Linuxové jádro a základní hardware firmware
linux-image-amd64
linux-headers-amd64
live-boot
systemd-sysv
grub-efi-amd64-bin
isolinux
syslinux-common

# Kompletní proprietární ovladače pro Wi-Fi, Bluetooth a GPU
firmware-linux
firmware-linux-nonfree
firmware-misc-nonfree
firmware-iwlwifi
firmware-realtek
firmware-atheros
firmware-brcm80211
bluez
bluez-tools

# Nativní Cinnamon Desktop Environment
cinnamon-core
cinnamon-desktop-environment
muffin
lightdm
slick-greeter
desktop-base

# Zvukový subsystém PipeWire (moderní náhrada PulseAudio)
pipewire
pipewire-audio
pipewire-pulse
wireplumber
pavucontrol

# Správa sítě NetworkManager
network-manager
network-manager-gnome
nm-tray

# Windows .EXE Kompatibilita
wine
wine64
libwine
winetricks

# Kontejnerový subsystém Docker
docker.io
docker-compose

# Python 3 + GTK3 Binding pro ovládací centrum
python3
python3-pip
python3-gi
gir1.2-gtk-3.0
gir1.2-glib-2.0
python3-requests
python3-fastapi
python3-uvicorn

# Nástroje a prohlížeč
chromium
chromium-l10n
htop
neofetch
curl
wget
git
pciutils
usbutils
EOF

echo "=== [4/6] Integrace VaultGrid aplikací a systémových služeb ==="
# Cílové adresáře v chrootu
CHROOT_BIN="config/includes.chroot/usr/local/bin"
CHROOT_APPS="config/includes.chroot/usr/share/applications"
CHROOT_SYSTEMD="config/includes.chroot/etc/systemd/system"
CHROOT_SKEL="config/includes.chroot/etc/skel/Desktop"

mkdir -p "${CHROOT_BIN}" "${CHROOT_APPS}" "${CHROOT_SYSTEMD}" "${CHROOT_SKEL}"

# 1. Zkopírování nativního Control Centeru a Daemona
sudo cp "${REPO_ROOT}/os_distro/src/vaultgrid-control-center.py" "${CHROOT_BIN}/vaultgrid-control-center"
sudo cp "${REPO_ROOT}/os_distro/src/vaultgrid-core-daemon.py" "${CHROOT_BIN}/vaultgrid-core-daemon"
sudo chmod +x "${CHROOT_BIN}/vaultgrid-control-center" "${CHROOT_BIN}/vaultgrid-core-daemon"

# 2. Vytvoření desktop ikony (.desktop soubor)
cat << 'EOF' | sudo tee "${CHROOT_APPS}/vaultgrid-control-center.desktop" > /dev/null
[Desktop Entry]
Name=VaultGrid Ovládací Centrum
Comment=Nativní správa VaultGrid OS, Wine .EXE a Dockeru
Exec=/usr/local/bin/vaultgrid-control-center
Icon=preferences-system
Terminal=false
Type=Application
Categories=Settings;System;GTK;
EOF

sudo chmod +x "${CHROOT_APPS}/vaultgrid-control-center.desktop"
# Zástupce přímo na plochu pro každého nového uživatele
sudo cp "${CHROOT_APPS}/vaultgrid-control-center.desktop" "${CHROOT_SKEL}/VaultGrid.desktop"
sudo chmod +x "${CHROOT_SKEL}/VaultGrid.desktop"

# 3. Vytvoření a aktivace Systemd služby
cat << 'EOF' | sudo tee "${CHROOT_SYSTEMD}/vaultgrid-daemon.service" > /dev/null
[Unit]
Description=VaultGrid OS Core System Daemon
After=network.target docker.service

[Service]
Type=simple
ExecStart=/usr/local/bin/vaultgrid-core-daemon
Restart=always
RestartSec=5
User=root

[Install]
WantedBy=multi-user.target
EOF

# Chroot hook pro automatické povolení služeb při bootu
mkdir -p config/hooks/live
cat << 'EOF' > config/hooks/live/01-enable-services.hook.chroot
#!/bin/sh
systemctl enable systemd-networkd || true
systemctl enable NetworkManager || true
systemctl enable docker || true
systemctl enable vaultgrid-daemon.service || true
EOF
chmod +x config/hooks/live/01-enable-services.hook.chroot

echo "=== [5/6] Sestavování .ISO obrazu (live-build) ==="
sudo lb build

echo "=== [6/6] Dokončení a export do dist/ ==="
if [ -f live-image-amd64.hybrid.iso ]; then
    sudo mv live-image-amd64.hybrid.iso "${DIST_DIR}/VaultGrid-OS-Cinnamon-x86_64.iso"
    echo "ÚSPĚCH! Soubor vytvořen: ${DIST_DIR}/VaultGrid-OS-Cinnamon-x86_64.iso"
else
    echo "CHYBA: Sestavení selhalo, ISO nebylo nalezeno."
    exit 1
fi
