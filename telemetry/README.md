# telemetry

An OpenTelemetry collector taking OTLP from Claude Code, with metrics kept in
VictoriaMetrics and logs and events in VictoriaLogs, and a Grafana over both
(apart from the boat stack's). The folder stands alone:
copy it to any Docker host and it comes up empty and starts taking data.

Grafana here is for alerts and for zooming into live data. The dashboard for
everyday reading is the page `bin/metrics-dashboard` builds in `mark-brannan/claude`.

```bash
docker compose up -d      # from this folder
docker compose down       # stop; data stays in the named volumes
```

## Settings

| Env var | Default | What it does |
|---|---|---|
| `GRAFANA_ADMIN_PASSWORD` | required | Grafana `admin` password, set on first start only; later, change it in the UI. |
| `TELEMETRY_BIND` | `127.0.0.1` | Address the collector and Grafana listen on; `0.0.0.0` to open them to the LAN. |
| `PLAN_WEEK_USD` | required | `plan.week_usd` from `~/.claude/config.json`; the weekly spend rule's yardstick. |
| `NTFY_URL` | `http://host.docker.internal:8090` | The ntfy server alerts are sent to. |
| `CLAUDE_CHECKOUT` | unset | Path to a `mark-brannan/claude` checkout; Grafana loads its `dashboards/`. |
| `HA_HOST` | `192.168.0.142:80` | Home Assistant, host and port, for the Home Assistant scrape. |
| `HA_TOKEN_FILE` | unset | File holding a long-lived HA token made for this scrape; unset, the scrape fails quietly. |
| `CLAUDE_METRICS_DB_DIR` | required | Folder holding `metrics.db` from `bin/metrics-db`; `./sqlite`, an empty folder, where there is no `metrics.db`. |

## Ports

| Port | Service |
|---|---|
| 3030 | Grafana, on `TELEMETRY_BIND`; anonymous viewers; `admin` with `GRAFANA_ADMIN_PASSWORD` |
| 4317, 4318 | Collector, OTLP gRPC and HTTP, on `TELEMETRY_BIND` |
| 8428 | VictoriaMetrics, query API, localhost only |
| 9428 | VictoriaLogs, query API, localhost only |

Grafana's data sources and dashboard providers are files under `grafana/provisioning/`;
its three plugins are pinned in `compose.yaml` and fetched on first start.
Metrics are kept for good (100 years, the maximum) and logs 90 days, set in `compose.yaml`.

## Alerts

Grafana alerting is provisioned from `grafana/provisioning/alerting/` and sends
to the ntfy already running on this box, on topics of their own
(`claude-telemetry-alerts` and `claude-telemetry-nudges`); the boat's topics stay
apart. Subscribe the phone's ntfy app to both.

| Rule | What it is for | Topic |
|---|---|---|
| Weekly spend near plan | Last 7 days of Claude Code cost passed 80% of `PLAN_WEEK_USD` | alerts |
| Telemetry collector silent | No Claude Code samples for 60 minutes | alerts |
| Long unbroken sitting | Claude Code active in every 10 minutes for 3 hours | nudges |
| Long sitting at the desk | Desk presence radar saw someone in the chair for 50 minutes straight | nudges |

To silence one: Grafana, Alerting, Silences, New silence, match `alertname`; or set
`isPaused: true` on the rule in `rules.yaml` and restart Grafana. Retune a threshold or window in the rule's
query there. Each alert's ntfy message carries its purpose and these steps.

## Home Assistant

VictoriaMetrics also pulls Home Assistant's Prometheus endpoint (`promscrape.yaml`),
limited to the desk presence and Google Health sensors by `homeassistant/packages/telemetry_export.yaml`.
Setup: drop that package into HA's `packages/` and restart HA; make a long-lived token
in HA (Profile, Security) for this scrape alone and point `HA_TOKEN_FILE` at its file.

The Desk and home dashboard (`grafana/provisioning/dashboards/home/`) shows that sensor over typing rate.
