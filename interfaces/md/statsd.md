# StatsD

The StatsD interface sends the node's metrics to StatsD servers over UDP,
from the `[statsd]` settings. The metrics are those that the [Admin
Console](admin#metrics) serves to Prometheus, sent in the StatsD line
format to each configured client. It sends rather than listens, so it
has no port of its own. [Monitoring](monitoring) compares it with
Prometheus.

| Setting | Default | Protocol |
| ------- | ------- | -------- |
| `client` | None | UDP |

## 1. Lines

Each metric is sent as one line, of its name and value. Histogram buckets
are not sent.

### gauge

```
{name}:{value}|g
```

The value of the gauge.

### counter

```
{name}:{increment}|c
```

The increase of the counter since the last send. The `_sum` and `_count`
of a summary or histogram are sent as counters.

## 2. Calling pattern

### 2.1 Enabling

The service sends only with metrics collected and at least one client:

```ini
[metrics]
enable = true

[statsd]
client = 127.0.0.1:8125
```

Each `client` is sent the same lines, from an address of `bind` (any
address by default).

### 2.2 Sending

Every `statsd.interval_seconds` (default 60), the service sends the
latest metrics that the node has collected, if they are newer than those
last sent. The interval is at least `metrics.diagnostics_seconds`
(default 60), the time between collections, so a shorter interval sends
no more often.

The lines of a send are joined by newlines into datagrams of at most
1432 bytes, the payload of an Ethernet frame. A longer line is sent
alone. A lost datagram is not reported or sent again.

`statsd.maximum_backlog` (default 1048576) limits the bytes queued for
sending to each client.

### 2.3 Names

A line's name is the Prometheus name of the metric, with its first
underscore replaced by a dot, and each label value appended as a further
segment:

| Metric | Line |
| ------ | ---- |
| `bs_confirmed_height` | `bs.confirmed_height:925000` as a gauge |
| `bs_channel_opened_total{direction="inbound"}` | `bs.channel_opened_total.inbound:3` as a counter |

In a label value, each of `:`, `|`, `@`, `#`, `,`, space, carriage return
and newline is replaced by `_`, and an empty value is sent as `_`.

`statsd.prefix` adds a segment before each name:

```ini
[statsd]
client = 127.0.0.1:8125
prefix = node1
```

```
node1.bs.confirmed_height:925000|g
```

### 2.4 Counters

A counter is sent as its increase since the last send, and only when it
has increased. Since the first send has no earlier one, it carries only
gauges. A counter is also not sent when the collection of the last send
is no longer retained, which is when `metrics.retention_seconds`
(default 600) is shorter than the interval.

A negative gauge is sent as two lines, the first setting it to `0`,
since a signed gauge value in StatsD is a change rather than a value.
