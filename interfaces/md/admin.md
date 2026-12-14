# Admin Console

The admin interface streams the node's log and events, and the rigs of
the mining pool, over websocket, and serves the node's
statistics as Prometheus metrics, on the `[admin]` binding. It also serves the full
[native interface](native), so the console needs only this one address.
The embedded console is a page of this interface, and can be replaced
with a custom site (see [Configuration
§5.5](../configuration/setups#5-admin-site)).

The admin service is enabled by default, on the local machine only
(`127.0.0.1`, clear port), with `connections = 100`. Its protocols share one port, and their secure
forms share another:

| Port | Default | Protocols |
| ---- | ------- | --------- |
| Clear (`bind`) | 8080 | HTTP, WS |
| Secure (`safe`) | 8043 | HTTPS, WSS |

## 1. Paths

| Path | Method |
| ---- | ------ |
| `/v1/log/subscribe?filter={levels}` | [`log_subscribe`](#log_subscribe) |
| `/v1/event/subscribe?filter={events}` | [`event_subscribe`](#event_subscribe) |
| [`/v1/mining`](https://carmine.libbitcoin.net:8043/v1/mining?format=json) | [`mining`](#mining) |
| `/v1/mining/subscribe` | [`mining_subscribe`](#mining_subscribe) |
| `/v1/metrics` | [`metrics`](#metrics) |

Every path of the [native interface](native#1-paths) is also served,
with the same responses and websocket subscriptions. Any other path is a
page of the console, such as `/`.

Native requests made here are governed by the `[admin]` settings
(addresses, hosts, origins, TLS and credentials), not by `[native]`, and
are served whether or not `[native]` is enabled. The native
[`configuration`](native#configuration) served here also gives the
`admin` object: the `wallet.account` descriptors and the host's cores,
memory and store volume capacity.

## 2. Calling pattern

### 2.1 Enabling

The service is enabled by default, on `127.0.0.1` with `connections = 100`.
Setting `bind` replaces the default address. To also listen on the IPv6
loopback:

```ini
[admin]
bind = 127.0.0.1
bind = [::1]
```

`connections = 0` disables it.

Unlike the other services, it starts before the node is current.

### 2.2 Subscribing

A subscription is made over a websocket, which connects on the same port.

- Each text frame is one request path, such as
  `/v1/log/subscribe?filter=127`.
- Each log or event request is answered by one frame,
  `{"previous": N}`, the filter it replaced.
- Matching log messages and events then follow, one per frame, each
  enveloped by its type: `{"notify":"log","data":{…}}` or
  `{"notify":"event","data":{…}}`.
- A filter of 0, or no filter, ends the subscription.
- The log and event subscriptions of a connection are independent.

```python
import asyncio, websockets

async def main():
    async with websockets.connect("ws://localhost:8080/") as ws:
        await ws.send("/v1/event/subscribe?filter=128")
        while True:
            print(await ws.recv())

asyncio.run(main())
```

```
{"previous":0}
{"notify":"event","data":{"event":7,"value":920001,"time":1792987200123}}
{"notify":"event","data":{"event":7,"value":920002,"time":1792987201456}}
```

The same request over HTTP/S returns the `previous` object, and the
subscription is dormant until the connection is upgraded to WS/S.

### 2.3 Filters

A filter is a decimal bit mask, where bit n selects log level n or event
n (§3). To select levels 0 to 6, add their masks:

| Bit | Level | Mask |
| --- | ----- | ---- |
| 0 | application | 1 |
| 1 | news | 2 |
| 2 | session | 4 |
| 3 | protocol | 8 |
| 4 | proxy | 16 |
| 5 | remote | 32 |
| 6 | fault | 64 |
| | Filter | `127` |

### 2.4 Formats

The admin methods respond in JSON, and [`metrics`](#metrics) also in
text. A request must ask for its format, with `format=json` or an
`Accept: application/json` header (`format=text` or `Accept: text/plain`
for metrics in text), or it returns 406. A websocket request
is JSON by default.

```
$ curl "http://localhost:8080/v1/log/subscribe?filter=0&format=json"
{"previous":0}
```

A browser request (`text/html`) for any path returns the console.

### 2.5 HTTP status codes

Each response carries one of these statuses
([RFC 9110 §15](https://www.rfc-editor.org/rfc/rfc9110.txt)).

| Status | Meaning |
| ------ | ------- |
| 200 | Success |
| 400 | Invalid filter or format |
| 401 | Credentials are configured and none were given |
| 403 | The credential does not permit the method, or the origin is not allowed |
| 404 | A console file was not found, or `metrics` without `metrics.enable` or before its first collection |
| 405 | A method other than `GET`, except the `POST` of [native](native) transactions |
| 406 | The method's format was not requested, or `mining_subscribe` was not over a websocket |

Over a websocket, an invalid path is answered with 400 and the connection
is kept. An invalid filter or format, or a method the credential does not
permit, is answered with an error and closes the connection.

### 2.6 Credentials

A credential's method list names `log_subscribe`, `event_subscribe`,
`mining`, `mining_subscribe`, `metrics` and the native method names (see
[Service Settings §3](../configuration/services#3-authentication)). A
credential with no method list permits every method. One with a list
permits only those named, so for the console it names `log_subscribe`,
`event_subscribe`, `mining_subscribe`, `configuration`, `top`,
`top_subscribe`, `block_header` and `fees`.

## 3. Methods

### log_subscribe

Streams the node's log messages, of the levels selected by the filter.

```
/v1/log/subscribe?filter={levels}
```

| Bit | Level | Mask |
| --- | ----- | ---- |
| 0 | application | 1 |
| 1 | news | 2 |
| 2 | session | 4 |
| 3 | protocol | 8 |
| 4 | proxy | 16 |
| 5 | remote | 32 |
| 6 | fault | 64 |
| 7 | quitting | 128 |
| 8 | objects | 256 |
| 9 | verbose | 512 |

```json
{"notify": "log", "data": {"level": 1, "time": 1792987200000, "message": "Node is current.\n"}}
```

`time` is in milliseconds since the epoch, to the second. A level produces
messages only if it was built in. The `[log]` settings do not apply here.

### event_subscribe

Streams the node's events, of the types selected by the filter.

```
/v1/event/subscribe?filter={events}
```

| Bit | Event | Value |
| --- | ----- | ----- |
| 0 | `header_archived` | Height |
| 1 | `header_organized` | Height |
| 2 | `header_reorganized` | Height |
| 3 | `block_archived` | Height |
| 4 | `block_validated` | Height |
| 5 | `block_confirmed` | Height |
| 6 | `block_unconfirmable` | Height |
| 7 | `block_organized` | Height |
| 8 | `block_reorganized` | Height |
| 9 | `tx_archived` | Fee rate, satoshis per virtual kilobyte |
| 10 | `tx_refused` | Transaction count |
| 11 | `tx_unserved` | Transaction count |
| 12 | `tx_dropped` | Transaction count |
| 13 | `channel_opened` | Peer direction |
| 14 | `channel_closed` | Closure reason |
| 15 | `template_issued` | Transaction count |
| 16 | `rig_registered` | 0 (rig) |
| 17 | `rig_deregistered` | 0 (rig) |
| 18 | `share_accepted` | 0 (share) |
| 19 | `share_rejected` | 0 (rig) |
| 20 | `block_found` | 0 (share) |
| 21 | `pool_rows` | Row count |
| 22 | `snapshot_secs` | Seconds |
| 23 | `trim_msecs` | Milliseconds |
| 24 | `reload_msecs` | Milliseconds |
| 25 | `block_usecs` | Microseconds |
| 26 | `ancestry_msecs` | Milliseconds |
| 27 | `filter_msecs` | Milliseconds |
| 28 | `filterhashes_msecs` | Milliseconds |
| 29 | `filterchecks_msecs` | Milliseconds |
| 30 | `ecdsa_secs` | Seconds |
| 31 | `schnorr_secs` | Seconds |
| 32 | `silent_secs` | Seconds |
| 33 | `validate_usecs` | Microseconds |
| 34 | `top_usecs` | Microseconds |
| 35 | `pool_submit_usecs` | Microseconds |
| 36 | `pool_coverage_usecs` | Microseconds |
| 37 | `pool_connect_usecs` | Microseconds |
| 38 | `pool_admit_usecs` | Microseconds |
| 39 | `pool_compact_usecs` | Microseconds |
| 40 | `pool_block_in_usecs` | Microseconds |
| 41 | `pool_block_out_usecs` | Microseconds |
| 42 | `pool_context_usecs` | Microseconds |
| 43 | `pool_template_usecs` | Microseconds |
| 44 | `pool_project_usecs` | Microseconds |
| 45 | `pool_confirmable_usecs` | Microseconds |
| 46 | `pool_compaction_usecs` | Microseconds |
| 47 | `pool_arrivals_usecs` | Microseconds |
| 48 | `rig_compaction_usecs` | Microseconds |

`validate_usecs` is fired only for a block validated alone, and
`top_usecs`, from a candidate header to its block organized as the
confirmed top, only for a single block above a current top. `pool_rows`,
`pool_block_in_usecs` and `pool_block_out_usecs` are fired at each
organized or reorganized block only while the pool is indexing (relay
enabled). `pool_rows` counts every row of the pool table, including
transactions that cannot confirm, so it exceeds the `size` of
[`getmempoolinfo`](bitcoind-rpc#getmempoolinfo). `tx_dropped` is the size
of a transaction set for which a peer was dropped, `tx_refused` the size of
a set not admitted in full for which the peer was kept, and `tx_unserved`
the count of requested transactions that a peer did not send.

```json
{"notify": "event", "data": {"event": 3, "value": 920001, "time": 1792987200123}}
```

A rig or share event carries the value 0. Its rig or share is reported
by [`mining_subscribe`](#mining_subscribe) and the
[Accounting](accounting) interface.

`time` is in milliseconds since the epoch.

### mining

The active rigs of the mining pool, and the blocks they found.

```
/v1/mining
```

```json
{
    "rigs": [
        {
            "id": "17",
            "service": "stratum_v1",
            "transport": "tcp",
            "address": "192.168.1.20:51234",
            "client": "cgminer/4.11.1",
            "workers": ["bc1q....bitaxe"],
            "connected": 1792987200000,
            "rejected": 3,
            "difficulty": 4096,
            "hashrate": 1210000000000,
            "accepted": 1712,
            "blocks": 0,
            "last_share": 1792990801000,
            "shares": [
                {"time": 1792990801000, "height": 920001, "difficulty": 4096, "result": "accepted"}
            ],
            "history": [[1792990740000, 1190000000000], [1792990800000, 1230000000000]]
        }
    ],
    "blocks": [
        {"hash": "00000000000000000001...", "height": 919990, "time": 1792987900000, "rig": "17"}
    ]
}
```

A rig is a Stratum v1 connection, a Stratum v2 channel, a Stratum Local
connection, or a Bitcoind RPC connection once it submits a block. The
pool records each rig, its workers and their shares in the store, and
`rigs` has those registered since the node started, until they close.
`blocks` has the last 10 blocks found since the node started, newest
first, each with the `id` of its rig. Counts are of the shares the store
retains: every `mine.compactor_blocks` organized blocks, the shares of
closed rigs are dropped and the rest capped at `mine.maximum_shares`
([Accounting](accounting)).

| Field | Meaning |
| ----- | ------- |
| `id` | The rig, a decimal string issued by the pool ([Accounting §2.4](accounting#24-identifiers)) |
| `service` | `stratum_v1`, `stratum_v2`, `stratum_sl` or `bitcoind` (also for BTCD `submitblock`) |
| `transport` | `tcp`, `tls`, `ws`, `wss`, `noise`, `http` or `https` |
| `address` | The miner's address and port |
| `client` | The user agent of `mining.subscribe` (v1), the vendor and firmware of `SetupConnection` (v2), the user agent of `RegisterRequest` (local), or the HTTP user agent (bitcoind) |
| `workers` | The names of its workers: the authorized worker names (v1), the user identity of the channel (v2) or registration (local), or the credential username (bitcoind) |
| `connected` | When the rig registered |
| `rejected` | Shares rejected |
| `difficulty` | The difficulty of its newest accepted share |
| `hashrate` | Hashes per second, the mean of `history` |
| `accepted` | Shares accepted since the node started, including blocks found |
| `blocks` | Blocks found since the node started |
| `last_share` | When its last accepted share was received, or `null` |
| `shares` | Its last 20 shares, newest first |
| `history` | The rate of each completed minute since it registered, to 30, as `[minute, hashes per second]` |

A share's `result` is `accepted`, or `submitted` if it is a block found.
Rejected shares are counted, not listed. A share's `height` is that of
the block its job builds, and a block's is its own. A minute's rate is
the work of its accepted shares, difficulty times 2<sup>32</sup> hashes,
over 60 seconds, so a rig shows 0 for its first minute.

Times are in milliseconds since the epoch, to the second.

### mining_subscribe

Responds with [`mining`](#mining), then pushes each change to the pool
as it is recorded.

```
/v1/mining/subscribe?stop={bool}
```

`stop=true` ends the feed, with an empty response. It is served over a
websocket only. Over HTTP/S it returns 406. Each
change is enveloped as `{"notify":"mining","data":{…}}`, where `data` has
one member:

| Member | When |
| ------ | ---- |
| `registered` | A rig registers |
| `deregistered` | A rig closes |
| `accepted` | A share is accepted |
| `rejected` | A share is rejected |
| `found` | A share is a block, which is submitted |

Each is the notification of the same name of the [Accounting](accounting#3-notification-reference)
interface, which serves this feed on its own port, without the snapshot.

```
{"notify":"mining","data":{"accepted":{"share":48211,"rig":"17","worker":"bc1q....bitaxe","payout":"9623df75239b5daa7f5f03042d325b51498c4bb7059c7748b17049bf96f73888","time":1792990802000,"height":920001,"target":454033392,"difficulty":4096.0,"miner_built":false,"pool_paid":false,"result":"accepted","hash":"00000000000003b6..."}}}
```

The snapshot and the feed are not read at one moment, so a share
accepted while the snapshot is read can be both in it and in the feed,
or in neither.

### metrics

The node's statistics, in the Prometheus text format or as JSON.

```
/v1/metrics
```

Metrics are collected only with `metrics.enable`, otherwise the method
returns 404, as it does until the first collection. Text is requested with
`format=text` or an `Accept: text/plain` header. JSON, the default over a
websocket, is an array of metric families, each
`{"name", "type", "samples"}`, and each sample `{"name", "labels", "value"}`.

```ini
[metrics]
enable = true
```

```
$ curl "http://localhost:8080/v1/metrics?format=text"
# TYPE bs_block_validated_total counter
bs_block_validated_total 1024
...
# TYPE bs_confirmed_height gauge
bs_confirmed_height 925000
```

A Prometheus scrape job names the format:

```yaml
scrape_configs:
  - job_name: bs
    metrics_path: /v1/metrics
    params:
      format: [text]
    static_configs:
      - targets: ["localhost:8080"]
```

Event counts and timings accumulate from the node's start. The metrics
are those of the latest snapshot, taken every
`metrics.diagnostics_seconds` (default 60), with network totals every
`metrics.totals_seconds` (default 10). Only `process_start_time_seconds`,
`bs_build_info` and the age of peers are read at each request.

The server repository has a Grafana dashboard of these metrics, with a
Prometheus scrape configuration and a script that checks a node serves
every metric it queries
([diagnostics/grafana](https://github.com/libbitcoin/libbitcoin-server/tree/master/diagnostics/grafana)).

[Monitoring](monitoring) covers the setup of Prometheus and StatsD, and
the Grafana dashboard of these metrics.

The console shows these metrics on its Metrics page (`/v1/metrics` in
the browser), opened from the Lifecycle heights heading of the overview.
It polls every 5 seconds, with each value's change since the last poll,
and can be searched by name or help text, and paused.

| Metric | Type | Value |
| ------ | ---- | ----- |
| `bs_{event}_total` | counter | Events of each chain event, such as `header_archived`, `block_validated`, `block_confirmed` and `block_organized` |
| `bs_{event}_sum`, `bs_{event}_count` | summary | The count and summed value of `template_issued`, `tx_dropped`, `tx_refused` and `tx_unserved` |
| `bs_{timing}_seconds` | histogram | Durations of each timed event, such as `block`, `validate`, `ecdsa`, `schnorr`, `snapshot` and the `pool_*` operations, in buckets from 10 µs to 100 s |
| `bs_tx_archived_fee_rate` | histogram | Fee rates of archived transactions, in satoshis per virtual kilobyte, in buckets from 100 to 1,000,000 |
| `bs_pool_rows` | gauge | Rows of the transaction pool |
| `bs_channel_opened_total` | counter | Peer channels opened, by `direction` (`inbound`, `outbound`, `manual`) |
| `bs_channel_closed_total` | counter | Peer channels closed, by `reason` |
| `bs_peers` | gauge | Peer channels, by `direction` |
| `bs_peers_encrypted` | gauge | Peer channels that are encrypted |
| `bs_peers_inbound_limit` | gauge | `inbound.connections` |
| `bs_peer_age_seconds` | gauge | Age of the peer channels, by `stat` (`oldest`, `newest`), absent without peers |
| `bs_peer_ping_seconds` | gauge | Peer ping time, by `stat` (`minimum`, `average`, `maximum`) |
| `bs_bytes_sent_total`, `bs_bytes_received_total` | counter | Peer network bytes |
| `bs_messages_total`, `bs_message_bytes_total` | counter | Peer messages and their bytes, by `direction` and `message` |
| `bs_addresses` | gauge | Pooled peer addresses, by `network` (`ipv4`, `ipv6`, `onion`, `i2p`, `cjdns`) |
| `bs_candidate_height`, `bs_confirmed_height` | gauge | Tops of the candidate and confirmed chains |
| `bs_current` | gauge | 1 while the chain is current, otherwise 0 |
| `bs_difficulty` | gauge | Difficulty of the confirmed top |
| `bs_fee_estimate` | gauge | The basic fee estimate for a confirmation `target` of 2, 6, 12 and 144 blocks, in satoshis per virtual kilobyte, absent where none is estimable |
| `bs_store_bytes`, `bs_archive_bytes` | gauge | Sizes of the store and of its archive, by `part` (`head`, `body`) |
| `bs_pool_bytes` | gauge | Size of the transaction pool and its indexes |
| `bs_store_disk_free_bytes` | gauge | Free space of the store's volume, absent if unknown |
| `bs_store_disk_read_bytes_total`, `bs_store_disk_written_bytes_total` | counter | Bytes read from and written to the store's volume since system start, by all processes, absent if unknown |
| `bs_store_fault`, `bs_store_full` | gauge | 1 while the store is faulted or full, otherwise 0 |
| `bs_store_space_required_bytes` | gauge | Space the store needs to resume while full |
| `bs_connections` | gauge | Connected channels of each client `service`: `admin`, `native`, `bitcoind`, `btcd`, `electrum`, `sparrow`, `esplora`, `stratum_v1`, `stratum_v2`, `stratum_sl`, `zmq` and `accounting` |
| `bs_connections_limit` | gauge | The `connections` setting of each `service` |
| `bs_mining_rigs` | gauge | Registered rigs of the mining pool |
| `bs_mining_shares_total` | counter | Shares, by `result` (`accepted`, `rejected`) |
| `bs_mining_work_total` | counter | Work of the accepted shares, in expected hashes |
| `bs_mining_blocks_total` | counter | Blocks found |
| `bs_build_info` | gauge | 1, with the server `version` |
| `process_start_time_seconds` | gauge | When the node started, in seconds since the epoch |
| `process_cpu_seconds_total` | counter | Processor time of the process |
| `process_resident_memory_bytes`, `process_virtual_memory_bytes` | gauge | Memory of the process |
| `process_open_fds`, `process_max_fds` | gauge | Open handles of the process and their limit |
| `bs_system_memory_bytes` | gauge | Host memory, by `state` (`physical`, `available`, `free`) |
| `bs_system_memory_pressure` | gauge | Host memory pressure, where the platform reports it |
| `bs_system_compressed_bytes` | gauge | Host compressed memory, where the platform reports it |
| `bs_system_cores` | gauge | Host processor cores |

Peer byte and message counts include those of closed channels. The
mining counters accumulate from the node's start. The process metrics are
absent where the platform does not report them.
