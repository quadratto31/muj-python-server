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
