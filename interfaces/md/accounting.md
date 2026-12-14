# Accounting

The accounting interface streams the events of the mining pool over
websocket, on the `[accounting]` binding, for share accounting outside
the node. It is the mining feed of the [Admin Console](admin), served on
its own port, with its own certificates, and with no snapshot and no
requests. The [accounting backend](#4-accounting-backend) of
`libbitcoin-server` writes the feed to a database and shows it in
Grafana.

Its protocols share one port, and their secure forms share another:

| Port | Default | Protocols |
| ---- | ------- | --------- |
| Clear (`bind`) | 9180 | WS |
| Secure (`safe`) | 9143 | WSS |

## 1. Notifications

| Notification | Sent when |
| ------------ | --------- |
| [`registered`](#registered) | A rig registers |
| [`deregistered`](#deregistered) | A rig closes |
| [`accepted`](#accepted) | A share is accepted |
| [`rejected`](#rejected) | A share is rejected |
| [`found`](#found) | A share is a block, which is submitted |

## 2. Calling pattern

### 2.1 Enabling

The service starts only with both an address and a connection limit:

```ini
[accounting]
bind = 127.0.0.1
connections = 10
```

Like the admin service, it starts before the node is current, since the
mining pool runs from the node's start.

### 2.2 Securing

The service has no credential. A client is authenticated by its TLS
certificate: with `cert_auth` set to a directory of trusted client
certificates (`*.PEM`), only a client presenting one of them connects on
the secure binding.

```ini
[accounting]
safe = 0.0.0.0
connections = 10
cert_path = server.pem
key_path = server.key
cert_auth = clients
```

`host` and `origin` verify the HTTP request that opens the websocket, as
for the other services ([Service Settings](../configuration/services)).

### 2.3 Connecting

The service is served over a websocket only. A request that does not
upgrade to a websocket is answered `426 Upgrade Required` and the
connection is closed.

Notifications begin when the websocket opens, with no subscription. The
service takes no request. Each notification is one text frame,
enveloped as `{"notify":"mining","data":{…}}`, where `data` has one
member, named for the notification:

```
{"notify":"mining","data":{"accepted":{"share":48211,"rig":"17","worker":"bitaxe","payout":"9623df75239b5daa7f5f03042d325b51498c4bb7059c7748b17049bf96f73888","time":1792990802000,"height":920001,"target":454033392,"difficulty":4096.0,"miner_built":false,"pool_paid":false,"result":"accepted","hash":"00000000000003b6..."}}}
```

The feed carries every event from the moment the websocket opens, and no
event before it. Since it has no snapshot, no event is both in a snapshot
and in the feed, so a client that records the feed counts each share
once. Events that occur while no client is connected are not sent again.

### 2.4 Identifiers

A rig is identified by `id` in `registered` and by `rig` in the other
notifications, a decimal string issued by the pool. Rig ids are issued
from `0` each time the node starts, and are not reused while it runs.

A share is identified by `share`, its row in the pool. The pool
compacts its rows every `mine.compactor_blocks` organized blocks, which
renumbers them, so a share row is a label for the notification, not a
lasting identity.

Times are in milliseconds since the epoch, to the second.

## 3. Notification reference

### registered

A rig registers.

| Member | Value |
| ------ | ----- |
| `id` | The rig |
| `service` | `stratum_v1`, `stratum_v2`, `stratum_sl`, `bitcoind` or `btcd` |
| `transport` | `tcp`, `tls`, `ws`, `wss`, `noise`, `http` or `https` |
| `address` | The rig's address and port |
| `client` | The user agent or firmware that the rig gave |
| `extranonce` | The extranonce assigned to the rig, in hex |
| `workers` | An array of the label of the worker that registered, empty if it gave none |
| `connected` | When the rig connected |
| `rejected` | The rig's count of rejected shares |

### deregistered

A rig closes.

| Member | Value |
| ------ | ----- |
| `rig` | The rig |
| `reason` | The message of the code that stopped the rig's connection |

### accepted

A share is accepted.

| Member | Value |
| ------ | ----- |
| `share` | The share's row in the pool |
| `rig` | The rig |
| `worker` | The worker's label: where the account, the text of its name before the first dot, is an address, the text after that dot, empty if none; otherwise the whole name |
| `payout` | The script hash of the address that the worker's account is, in hex, zero where its account is a name |
| `time` | When the share was accepted |
| `height` | The height of the block that the share's job builds |
| `target` | The share's target, in compact form |
| `difficulty` | The share's difficulty |
| `miner_built` | `true` if the miner built the coinbase of the job, `false` if the pool built it |
| `pool_paid` | `true` if the coinbase of the job paid the pool, `false` if it paid the miner |
| `result` | `accepted` |
| `hash` | The hash of the share's header |

### rejected

A share is rejected.

| Member | Value |
| ------ | ----- |
| `rig` | The rig |
| `count` | The rig's count of rejected shares |
| `worker` | The worker's name, empty if unknown |
| `payout` | The script hash of the address that the worker's account is, in hex, zero where its account is a name |
| `reason` | `stale`, `time`, `difficulty`, `duplicate` or `invalid` |

### found

A share is a block, which the pool submits. The members are those of
[`accepted`](#accepted), with `result` of `submitted`, and `hash` the
hash of the block.

## 4. Accounting backend

`libbitcoin-server` provides a backend for the feed, in
[`diagnostics/accounting`](https://github.com/libbitcoin/libbitcoin-server/tree/master/diagnostics/accounting):
a proxy that writes each notification to a database, the table
definitions for PostgreSQL, and a Grafana dashboard of the result.

```
bs [accounting] ── ws/wss ──> proxy ── ODBC ──> database ──> Grafana
```

| File | Content |
| ---- | ------- |
| `bs_accounting/` | The proxy (`bs-accounting-proxy`) |
| `proxy.example.toml` | Proxy configuration: feed, node label, ODBC connection |
| `schema/postgresql.sql` | Tables |
| `schema/postgresql-views.sql` | Views: feed gaps, work per worker and hour, rig totals |
| `grafana/datasource.yml` | Grafana provisioning of the database, read only |
| `grafana/accounting.json` | Dashboard, for import into Grafana |
| `README.md` | Setup, tables and limits |

### 4.1 Proxy

One proxy reads one feed and writes each notification as a row, in
batches. It uses only `INSERT` and `UPDATE` with parameters through
ODBC, so any database with an ODBC driver can take the rows. The table
definitions are per database.

- It reconnects to the feed and to the database on its own. While the
  database is unreachable it retains notifications in memory and writes
  them when it is back.
- A row that is already there is skipped, so a batch is safe to write
  twice.
- A `wss` feed is TLS 1.3, verified against the configured certificate
  authority.

### 4.2 Tables

| Table | Key | Content |
| ----- | --- | ------- |
| `rig` | `node, session, rig_id` | A rig: service, transport, address, client, times |
| `share` | `node, session, share_id` | An accepted share: worker, payout, time, height, target, difficulty, hash, whether a block |
| `rejection` | `node, session, rig_id, rejected_count` | A rejected share: worker, payout, reason |
| `feed_session` | `node, opened_at` | A connection of the proxy to the feed |

`node` is the label configured in the proxy, so several nodes share one
database, one proxy each. `session` is the time the proxy's connection
to the feed opened: the node issues [identifiers](#24-identifiers) from
zero again when it starts, which ends the session, so they are unique
within one.

The work of a share is its `difficulty`: one share of difficulty 1 is
2^32 hashes on average. A worker is told from another by `payout` and
`worker` together.

The feed has no replay, so notifications between the end of one session
and the start of the next were not read. The view `feed_gap` lists
these times. `rejected` and `deregistered` carry no time, so their rows
have the time the proxy read them.

### 4.3 Setup

1. Enable the [feed](#21-enabling).
2. Install the proxy, which needs the unixODBC library and the ODBC
   driver of the database.
3. Create the tables and views from `schema`.
4. Copy `proxy.example.toml`, set the feed, the node label and the ODBC
   connection string, and run `bs-accounting-proxy` with it.
5. Place `grafana/datasource.yml` in the `datasources` directory of
   Grafana's provisioning, with the password of a database role that may
   only read, and import `grafana/accounting.json`.

`README.md` has the commands.

### 4.4 Dashboard

The dashboard shows the node selected by its label, over the time range
of Grafana.

| Panel | Shows |
| ----- | ----- |
| Totals | Accepted shares, accepted work, hash rate, rejected shares, blocks found, time of feed gaps |
| Hash rate by worker | Accepted work per interval, as hashes per second |
| Rejected shares by reason | Rejections per interval |
| Workers | Shares, work, part of the work, blocks, shares of jobs the pool paid and the miner built, last share |
| Rigs | Service, transport, address, client, connected, shares, work, rejections, last share, deregistered and reason |
| Blocks found | Time, height, hash, worker and rig |
| Feed sessions | Opened, alive and closed times, reason and notifications read |

The part of work is what a proportional payout credits a worker. A rig
that registered before the proxy connected has shares but no row in
Rigs. Feed gaps are marked on the charts and lower the hash rate, which
is the accepted work over the whole time range.

![Grafana dashboard of the accounting backend](figures/grafana-accounting.png)

### 4.5 Limits

The rows are what the feed carries. Paying miners from them needs more:

- **The address of a payout.** The feed identifies an address account by
  its script hash only, from which the address cannot be derived.
- **The value and fate of a block.** `found` has the hash and height of
  the block, not its reward, and not whether it stayed confirmed. Both
  are queried from the node by the hash.
- **Every share.** A share accepted while the proxy is not on the feed
  is not credited. The gap is recorded, the shares are not.
- **Payments.** What was paid to whom is not part of the backend.
