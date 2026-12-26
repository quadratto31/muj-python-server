# VaultGrid OS (`v32.0.0-CORE-HARDENED`)

Self-hosted infrastructure platform combining **P2P WebRTC remote desktop**, **content-addressed block-level delta sync**, **reverse HTTPS tunnels**, and a **multi-tenant control plane** in a single lightweight FastAPI + Docker stack.

---

## Core Architecture

```text
                        ┌──────────────────────────────────┐
                        │  Caddy 2 (Auto Let's Encrypt)    │
                        │  HTTP/3 • zstd • WebSockets      │
                        └───────────────┬──────────────────┘
                                        │
                        ┌───────────────▼──────────────────┐
                        │  VaultGrid Core (FastAPI)        │
                        │  Auto-Discovery Module Loader    │
                        │  Postgres 16  •  Redis 7         │
                        └─────┬──────────────────┬─────────┘
                              │                  │
            ┌─────────────────▼────┐     ┌───────▼───────────────┐
            │ /ws/webrtc (~2 KB)   │     │ /api/delta/*          │
            │ Signalling + TURN    │     │ 4 MB SHA-256 chunks   │
            └─────────┬────────────┘     │ Atomic writes + HTTP  │
                      │                  │ 206 Range streaming   │
                      ▼                  └───────────────────────┘
     [Windows Host (aiortc + mss)] ══ P2P SRTP/DTLS ══▶ [Browser (/rtc-pc)]
         2 DataChannels: 'move' (unordered) & 'ctrl' (ordered + ScanCode)
```

---

## Key Engineering Features

### 1. P2P WebRTC Remote Desktop (`/rtc-pc`)
- **Zero video bandwidth through the server:** The server only relays SDP offer/answer and ICE candidates (~2 KB JSON).
- **Host:** `desktop_app/vaultgrid_rtc_host.py` built on `aiortc`, `PyAV` (`BGRA → YUV420p` scaling in C), and `mss`.
- **Dual DataChannels:**
  - `move` (`ordered: false, maxRetransmits: 0`) for non-blocking cursor updates.
  - `ctrl` (`ordered: true`) for reliable clicks, wheel, and hardware ScanCode key states (`MapVirtualKeyW`).
- **Live Telemetry:** Real-time `getStats()` HUD showing FPS, bitrate (kbps), RTT (ms), and ICE candidate type (`HOST` / `SRFLX` / `RELAY`).
- **Fallback:** WebSocket bridge (`/my-pc`) + Wake-on-LAN relay for environments behind strict firewalls.
- **Optional Self-Hosted TURN:** Built-in `coturn` Docker Compose profile (`--profile turn`).

### 2. Block-Level Delta Sync & Resumable Uploads (`/delta`)
- **Content-Addressed Storage:** Files are split into fixed **4 MB SHA-256 chunks** stored under `/data/chunks/<node>/<aa>/<sha256>.blk`.
- **Deduplication:** `POST /api/delta/plan` returns only missing chunk hashes — unchanged blocks are never re-uploaded.
- **Atomic & Verified:** Every `PUT /api/delta/chunk/{sha256}` streams to a temp file, verifies the SHA-256 digest on the fly, and commits via `os.replace()`.
- **Constant-Memory Streaming:** `GET /api/delta/stream/{id}` serves HTTP `206 Partial Content` directly from the required 4 MB chunk (~4 MB RAM footprint even on multi-GB files).
- **Zero-Dependency CLI Client:** `desktop_app/vaultgrid_delta_sync.py` (`push`, `watch`, `list`) uses Python stdlib only.

### 3. Production Security Hardening (`v32.0.0-CORE-HARDENED`)
- **No hardcoded session secrets:** Generates and persists a CSPRNG secret (`DATA_DIR/.vg_secret_<node>`) if `FLEET_SYNC_TOKEN` is unset.
- **Signed expiring sessions:** Full 64-hex HMAC-SHA256 cookies with 7-day TTL, `HttpOnly`, `SameSite=Lax`, and `Secure` over HTTPS.
- **PBKDF2-HMAC-SHA256 passwords:** 200,000 iterations with per-user 16-byte random salt (backwards-compatible verification for legacy rows).
- **ACL enforcement on downloads:** `/api/files/raw/{id}` enforces `acl == "public"`, valid share token, or authenticated `can_access_item()`.
- **Streaming uploads & atomic state writes:** Bounded chunked file writes (`MAX_DIRECT_UPLOAD_MB`) and `tmp → fsync → os.replace` for state persistence.
- **Multi-tenant isolation:** Strict `node_id` filtering across `users` and storage namespaces.

---

## 1-Command Self-Hosted Deployment

On Ubuntu / Debian / Raspberry Pi OS / VPS:

```bash
curl -fsSL https://raw.githubusercontent.com/quadratto31/muj-python-server/main/install.sh | sudo bash
```

Non-interactive deployment with automatic Let's Encrypt HTTPS + self-hosted `coturn` TURN server:

```bash
VG_DOMAIN=cloud.example.com ENABLE_TURN=1 sudo -E bash install.sh
```

### Manual Docker Compose

```bash
git clone https://github.com/quadratto31/muj-python-server.git
cd muj-python-server
# Create .env with POSTGRES_PASSWORD, FLEET_SYNC_TOKEN, ADMIN_PASS, VG_DOMAIN
docker compose up -d --build
```

---

## Running the Desktop Clients

### WebRTC Host (Windows 10/11)

```bash
pip install aiortc av mss numpy websockets
python desktop_app/vaultgrid_rtc_host.py --server https://cloud.example.com --token <YOUR_TOKEN> --fps 30
```

*(Reads `%LOCALAPPDATA%\VaultGrid\config.json` automatically if already paired via `VaultGrid-Agent.exe`.)*

### Block-Level Delta Sync CLI (Windows / Linux / macOS)

```bash
python desktop_app/vaultgrid_delta_sync.py --server https://cloud.example.com --token <YOUR_TOKEN> push ./large-backup.iso
python desktop_app/vaultgrid_delta_sync.py watch ./Documents
python desktop_app/vaultgrid_delta_sync.py list
```

---

## Repository Structure

```text
main.py                           # Hardened FastAPI core + auto-discovery loader
Dockerfile / docker-compose.yml   # Production stack (Core, Postgres, Redis, Caddy, coturn)
Caddyfile                         # Auto-HTTPS, HTTP/3, WebSockets, 50 GB body limit
install.sh                        # 1-command installer
app/
  ├── webrtc_engine.py            # P2P WebRTC signalling & /rtc-pc viewer
  ├── delta_engine.py             # 4 MB SHA-256 delta storage & HTTP 206 streaming
  ├── vaultgrid_unified_core.py   # Clean dashboard UI & Ctrl+K Omnibar
  ├── pc_bridge.py                # WebSocket fallback remote desktop + WoL
  ├── core_byos.py                # 6-digit device pairing & external storage pools
  ├── time_machine.py             # WORM folder & VFS snapshots
  └── ...                         # Additional modular extensions
desktop_app/
  ├── vaultgrid_rtc_host.py       # Native Windows P2P WebRTC host (aiortc + mss)
  ├── vaultgrid_delta_sync.py     # Zero-dependency delta sync CLI
  └── vaultgrid_pc_agent.py       # Windows Tray Agent + virtual drive V:\
```

---

## Health & Diagnostics

- `GET /api/modules/status` — reports loaded extension modules and core version.
- `GET /api/webrtc/ice-config` — verifies configured STUN/TURN servers.
- `GET /api/delta/files` — reports unique chunk count, physical vs. logical size, and deduplication savings.
