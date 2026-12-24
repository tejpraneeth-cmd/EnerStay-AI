# EnerStay AI — Phase 7 Design System (Light Theme)

Inspired by the warm, high-clarity light energy dashboard aesthetic, adapted specifically for **EnerStay AI — Hotel Energy Intelligence** (AI-Based Smart Hotel Energy Monitoring, Voltage Anomaly Detection and Intelligent Power Management System).

## 1. Color Palette

| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--bg-main` | `#F5F3ED` | Warm ivory main application canvas |
| `--bg-card` | `#FFFFFF` | Primary card surface (with subtle shadow & border) |
| `--bg-secondary` | `#EEECE5` | Secondary tiles, pill containers, inactive controls |
| `--accent-amber` | `#F2AC19` | Primary energy highlight, gauge arc, active flow |
| `--accent-gold` | `#D9B44A` | Secondary gold gradient & chart accents |
| `--text-primary` | `#262626` | Primary headings & numerical KPIs (`tabular-nums`) |
| `--text-secondary` | `#737373` | Captions, axis labels, secondary metadata |
| `--status-success` | `#31966D` | Normal electrical operation & energy savings |
| `--status-success-bg` | `#E8F5ED` | Success pill & card tint |
| `--status-warning` | `#E9A319` | Consumption anomaly, vacancy wastage, warm-up |
| `--status-fault` | `#DC5050` | Critical electrical fault (OV / UV / OC) |
| `--status-fault-bg` | `#FDECEC` | Critical fault pill & alert surface |
| `--border-subtle` | `#E5E2D9` | 1px card & divider borders |

## 2. Architecture

- **Backend (`src/smart_hotel_energy/api/`)**: FastAPI on `127.0.0.1:8000` wrapping a single server-side `SimulationRuntime` instance.
- **Frontend (`frontend/`)**: React + TypeScript + Vite + Tailwind CSS + Lucide icons + Apache ECharts + custom interactive SVG isometric room cutaway & virtual hotel floor grid.
- **Fallback**: `app.py` (Streamlit) preserved with `width="stretch"` and nullable `PF` fixes.
