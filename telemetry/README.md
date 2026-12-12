# telemetry

An OpenTelemetry collector taking OTLP from Claude Code, with metrics kept in
VictoriaMetrics and logs and events in VictoriaLogs, and a Grafana over both
(apart from the boat stack's). The folder stands alone:
copy it to any Docker host and it comes up empty and starts taking data.

```bash
docker compose up -d      # from this folder
docker compose down       # stop; data stays in the named volumes
```

## Settings

| Env var | Default | What it does |
|---|---|---|
| `GRAFANA_ADMIN_PASSWORD` | required | Grafana `admin` password, set on first start only; later, change it in the UI. |
| `TELEMETRY_BIND` | `127.0.0.1` | Address the collector and Grafana listen on; `0.0.0.0` to open them to the LAN. |
| `PLAN_WEEK_USD` | required | `plan.week_usd` from the claude layer's `~/.claude/config.json`; the weekly spend rule's yardstick. Refresh with `jq .plan.week_usd ~/.claude/config.json`. |
| `NTFY_URL` | `http://host.docker.internal:8090` | The ntfy server alerts are sent to. |
| `CLAUDE_CHECKOUT` | unset | Path to a `mark-brannan/claude` checkout; Grafana loads its `dashboards/`. |
| `CLAUDE_METRICS_DB_DIR` | unset | Folder holding `metrics.db` from `bin/metrics-db`; unset, the SQLite panels show nothing. |

## Ports

| Port | Service |
|---|---|
| 3030 | Grafana, on `TELEMETRY_BIND`; anonymous viewers; `admin` with `GRAFANA_ADMIN_PASSWORD` |
| 4317, 4318 | Collector, OTLP gRPC and HTTP, on `TELEMETRY_BIND` |
| 8428 | VictoriaMetrics, query API, localhost only |
| 9428 | VictoriaLogs, query API, localhost only |

Grafana's data sources and dashboard provider are files under `grafana/provisioning/`;
its three plugins are pinned in `compose.yaml` and fetched on first start.
Metrics are kept 12 months and logs 90 days, set in `compose.yaml`.

## Alerts

Grafana alerting is provisioned from `grafana/provisioning/alerting/` and sends
to the ntfy already running on this box, on topics of their own
(`claude-telemetry-alerts` and `claude-telemetry-nudges`); the boat's topics stay
apart. Subscribe the phone's ntfy app to both.

| Rule | What it is for | Topic |
|---|---|---|
| Weekly spend near plan | Last 7 days of Claude Code cost passed 80% of `PLAN_WEEK_USD` | alerts |
| Telemetry collector silent | No Claude Code samples for 60 minutes (also fires when idle, or when the machine sleeps) | alerts |
| Long unbroken sitting | Claude Code active in every 10 minutes for 3 hours; a stand-in until the desk-input exporter's away-from-keyboard spans are in the store | nudges |

To silence one: Grafana, Alerting, Silences, New silence, match `alertname`; or set
`isPaused: true` on the rule in `rules.yaml`. Retune a threshold or window in the rule's
query there. Each alert's ntfy message carries its purpose and these steps.
