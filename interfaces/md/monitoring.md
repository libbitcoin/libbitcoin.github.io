# Monitoring

`bs` collects metrics of the chain, the transaction pool, the network,
the mining pool, the store and the process, from the `[metrics]`
settings. Two adapters deliver them: the [Admin Console](admin#metrics)
serves them to Prometheus, and the [StatsD](statsd) interface sends them
to StatsD servers. The [Grafana dashboard](#3-grafana-dashboard) of
`libbitcoin-server` shows them from Prometheus.

| Adapter | Delivery | Format | Port |
| ------- | -------- | ------ | ---- |
| [Prometheus](#21-prometheus) | Pulled from `/v1/metrics` | Prometheus text | `[admin]` binding (8080) |
| [StatsD](#22-statsd) | Sent to each `statsd.client` | StatsD lines over UDP | None |

## 1. Collection

The node collects metrics only with `metrics.enable`:

```ini
[metrics]
enable = true
```

| Setting | Default | Collection |
| ------- | ------- | ---------- |
| `enable` | `false` | Collect metrics |
| `diagnostics_seconds` | 60 | Seconds between collections of peer statistics |
| `totals_seconds` | 10 | Seconds between collections of network totals |
| `retention_seconds` | 600 | Seconds that collections are retained |

Event counts and timings accumulate from the node's start. Both adapters
deliver the same metrics, which the [metrics](admin#metrics) method of
the Admin Console lists by name, type and value.

## 2. Adapters

### 2.1 Prometheus

Prometheus scrapes the `[admin]` binding at `/v1/metrics`. Prometheus
reads the text format, requested by `format=text` or an
`Accept: text/plain` header, so the scrape job names the format:

```yaml
scrape_configs:
  - job_name: bs
    metrics_path: /v1/metrics
    params:
      format: [text]
    static_configs:
      - targets: ["localhost:8080"]
```

The metrics are those of the node's latest snapshot, taken every
`metrics.diagnostics_seconds`, with network totals every
`metrics.totals_seconds`, so a shorter scrape interval repeats values.

### 2.2 StatsD

The StatsD interface sends to each `statsd.client` every
`statsd.interval_seconds` (default 60), at least
`metrics.diagnostics_seconds`:

```ini
[metrics]
enable = true

[statsd]
client = 127.0.0.1:8125
```

Each metric is sent as a line of its name and value: a gauge as its
value, a counter as its increase since the last send. Histogram buckets
are not sent, so quantiles of the timings are not available, only their
sums and counts. Names replace the first underscore with a dot and add
each label value as a segment, as in `bs.confirmed_height` and
`bs.channel_opened_total.inbound`. See [StatsD](statsd) for the line
format, names and sending.

## 3. Grafana dashboard

`libbitcoin-server` provides a Grafana dashboard of the Prometheus
metrics, in
[`diagnostics/grafana`](https://github.com/libbitcoin/libbitcoin-server/tree/master/diagnostics/grafana).

| File | Content |
| ---- | ------- |
| `bs.json` | Dashboard, for import into Grafana |
| `prometheus.yml` | Prometheus scrape configuration for `bs` |
| `check-metrics.py` | Checks that a node serves every metric the dashboard queries |
| `README.md` | Setup and check |

The dashboard queries Prometheus by metric name. It does not read the
StatsD names.

### 3.1 Setup

1. Enable metrics with `metrics.enable`.
2. Scrape the node's `[admin]` binding with Prometheus. `prometheus.yml`
   scrapes `localhost:8080`, the mainnet default.
3. Import `bs.json` in Grafana (Dashboards, New, Import) and select the
   Prometheus data source. For file provisioning, place `bs.json` in the
   directory of a dashboard provider; it then uses the default Prometheus
   data source.

The dashboard shows one node, without a selection of nodes, so the data
source scrapes only one.

### 3.2 Panels

| Row | Shows |
| --- | ----- |
| Chain | Confirmed and candidate heights, currency, peers, difficulty, uptime, block and header events, block, validation and signature timings |
| Tx pool | Pool rows and size, fee estimates, templates issued, transactions admitted, refused and dropped, pool operation timings, fee rates of archived transactions |
| Network | Peers, traffic, ping, client connections, channels opened and closed, address pool, transactions not served, messages, connection use, peer age |
| Mining | Hash rate, rigs, blocks found, shares accepted and rejected, rig and share events |
| Store and process | Disk free, store and archive sizes, space required, store fault and full, disk reads and writes, open files, processor, memory, query timings, snapshot, trim, reload and rig compaction durations, version |

Values are shown in units: hash rates from H/s to EH/s, fees in sat/vB,
sizes in bytes, durations from microseconds to hours.

![Grafana dashboard of a mainnet node](figures/grafana-dashboard.png)

### 3.3 Metric names

A renamed metric shows in the dashboard as "No data", without an error.
`check-metrics.py` lists each metric that the dashboard queries and a
node does not serve, and exits nonzero if there is any:

```
$ python3 check-metrics.py http://localhost:8080
97 of 97 metrics served.
```

It also reads a saved copy of `/v1/metrics` in place of the URL.
