# agent-obs-guard

[![CI](https://github.com/nazaa-arch/agent-obs-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/agent-obs-guard/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

SDK, guardrails, dan dasbor lokal *open-source* untuk **observability & evaluasi agen AI di produksi** — melacak biaya token, latensi (p50/p95), tingkat keberhasilan *tool call*, serta peringatan anggaran dan SLA tanpa dependensi eksternal.

## Fitur Utama

- **Telemetry Recorder (SQLite)**: Mencatat setiap eksekusi agen (`agent_name`, `model`, `prompt_tokens`, `completion_tokens`, `cost_usd`, `latency_ms`, `status`, `error`).
- **Guardrails Produksi**: Evaluasi otomatis terhadap batas biaya harian (`max_cost_usd`), batas latensi p95 (`max_p95_ms`), dan batas tingkat kegagalan (`max_error_rate`).
- **Dasbor Web Ringan**: Server HTTP bawaan Python (`python -m agent_obs.dashboard`) yang menampilkan metrik produksi dan status guardrails secara langsung di browser.
- **Zero External Dependencies**: Hanya menggunakan Python 3.9+ standard library (`sqlite3`, `http.server`).

## Penggunaan

```python
from agent_obs.tracker import AgentTracker

tracker = AgentTracker("agent_runs.db")
tracker.record_run(
    agent_name="support-router",
    model="gemini-2.5-flash",
    prompt_tokens=850,
    completion_tokens=220,
    latency_ms=640.5,
    status="success",
)
print(tracker.evaluate_guardrails(max_p95_ms=2000, max_error_rate=0.05, max_total_cost_usd=10.0))
```

### Menjalankan Dasbor Lokal
```bash
python -m agent_obs.dashboard --db agent_runs.db --port 8765
```

### Menjalankan Tes
```bash
python -m unittest discover -s tests -v
```

## Lisensi

MIT License — lihat [LICENSE](LICENSE).
