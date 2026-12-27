# Native REST

The native interface is libbitcoin's own REST API, served over HTTP and
websocket. It navigates blocks, headers, transactions, inputs, outputs,
spenders and addresses, and serves each object as JSON, as raw bytes, or
as hex text.
It also serves the embedded block explorer (see
[Configuration](../configuration/setups#6-block-explorer)). The
[admin service](admin) serves it as well, on the admin port. By default
(`node.delay_inbound`) the native port refuses connections until the chain
is current, while the admin port serves it from the start.

The native service is enabled by default, on the local machine only
(`127.0.0.1`, clear port) with `connections = 100`. Setting `bind`
replaces the default address, and `connections = 0` disables it. By
default it is advertised as `localhost` on both its clear and secure
ports (`native.advertise`), the URLs at which the server and its sites
reach it ([configuration](#configuration)).

Its protocols share one port, and their secure forms share another:

| Port | Default | Protocols |
| ---- | ------- | --------- |
| Clear (`bind`) | 8180 | HTTP, WS |
| Secure (`safe`) | 8143 | HTTPS, WSS |

[REST](https://en.wikipedia.org/wiki/REST) (representational state
transfer) is the architectural style of the web, defined by Roy
Fielding in 2000. Its central principle is that a URL identifies a resource, so the
same request URL returns the same object. That is what makes responses
cacheable, by the client or by any proxy between it and the server. It
also requires that requests be stateless, each carrying everything needed
to answer it. And the interface is navigable: from a starting point, every
resource can be reached by following the resources related to it.

In the native interface, a path by hash names an object that never
changes, such as `/v1/block/hash/{block hash}` or `/v1/tx/{tx hash}`, so its
response never changes. A path by height, `top`, or address names the
current state of a chain that grows, so its response can change.

Starting from `top`, every object can be reached, each result carrying the
hashes and indexes that form the next request's URL:

- A height gives a block.
- A block gives its header, whose previous hash gives the block before
  it, back to genesis.
- A block gives its transactions.
- A transaction gives its inputs and outputs.
- An input gives the output it spends.
- An output gives the inputs that spend it.

## 1. Paths

Every path, and the method it calls. `{chain}` is `confirmed` or
`candidate`, and `{block}` is `hash/{block hash}` or `{chain}/{height}`.

| Path | Method |
| ---- | ------ |
| [`/v1/configuration`](https://carmine.libbitcoin.net:8143/v1/configuration?format=json) | [`configuration`](#configuration) |
| [`/v1/top`](https://carmine.libbitcoin.net:8143/v1/top?format=json) | [`top`](#top) |
| `/v1/top/subscribe` | [`top_subscribe`](#top_subscribe) |
| [`/v1/top/{chain}`](https://carmine.libbitcoin.net:8143/v1/top/confirmed?format=json) | [`top_chain`](#top_chain) |
| [`/v1/top/{chain}/height`](https://carmine.libbitcoin.net:8143/v1/top/confirmed/height?format=json) | [`top_height`](#top_height) |
| [`/v1/headers/top`](https://carmine.libbitcoin.net:8143/v1/headers/top?format=json) | [`headers_top`](#headers_top) |
| [`/v1/headers/{chain}/top`](https://carmine.libbitcoin.net:8143/v1/headers/confirmed/top?format=json) | [`top_chain`](#top_chain) |
| [`/v1/block/{block}`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170?format=json) | [`block`](#block) |
| [`/v1/block/{block}/header`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/header?format=json) | [`block_header`](#block_header) |
| [`/v1/block/{block}/header/context`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/header/context?format=json) | [`block_header_context`](#block_header_context) |
| [`/v1/block/{block}/details`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/details?format=json) | [`block_details`](#block_details) |
| [`/v1/block/{block}/txs`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/txs?format=json) | [`block_txs`](#block_txs) |
| [`/v1/block/{block}/txs/details`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/txs/details?format=json) | [`block_txs_details`](#block_txs_details) |
| [`/v1/block/{block}/tx/{position}`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/tx/1?format=json) | [`block_tx`](#block_tx) |
| [`/v1/block/{block}/tx/{position}/input/{index}/script`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/tx/1/input/0/script?format=json) | [`block_tx_input_script`](#block_tx_input_script) |
| [`/v1/block/{block}/tx/{position}/output/{index}/script`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/tx/1/output/0/script?format=json) | [`block_tx_output_script`](#block_tx_output_script) |
| [`/v1/block/{block}/filter/{type}`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/filter/0?format=json) | [`block_filter`](#block_filter) |
| [`/v1/block/{block}/filter/{type}/hash`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/filter/0/hash?format=json) | [`block_filter_hash`](#block_filter_hash) |
| [`/v1/block/{block}/filter/{type}/header`](https://carmine.libbitcoin.net:8143/v1/block/confirmed/170/filter/0/header?format=json) | [`block_filter_header`](#block_filter_header) |
| `/v1/block/subscribe` | [`block_subscribe`](#block_subscribe) |
| [`/v1/tx/{tx hash}`](https://carmine.libbitcoin.net:8143/v1/tx/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16?format=json) | [`tx`](#tx) |
| [`/v1/tx/{tx hash}/header`](https://carmine.libbitcoin.net:8143/v1/tx/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/header?format=json) | [`tx_header`](#tx_header) |
| [`/v1/tx/{tx hash}/details`](https://carmine.libbitcoin.net:8143/v1/tx/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/details?format=json) | [`tx_details`](#tx_details) |
| `/v1/tx/subscribe` | [`tx_subscribe`](#tx_subscribe) |
| `/v1/tx` (`POST`) | [`tx_broadcast`](#tx_broadcast) |
| `/v1/tx/test` (`POST`) | [`tx_test`](#tx_test) |
| [`/v1/input/{tx hash}`](https://carmine.libbitcoin.net:8143/v1/input/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16?format=json) | [`inputs`](#inputs) |
| [`/v1/input/{tx hash}/{index}`](https://carmine.libbitcoin.net:8143/v1/input/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/0?format=json) | [`input`](#input) |
| [`/v1/input/{tx hash}/{index}/script`](https://carmine.libbitcoin.net:8143/v1/input/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/0/script?format=json) | [`input_script`](#input_script) |
| [`/v1/input/{tx hash}/{index}/witness`](https://carmine.libbitcoin.net:8143/v1/input/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/0/witness?format=json) | [`input_witness`](#input_witness) |
| [`/v1/output/{tx hash}`](https://carmine.libbitcoin.net:8143/v1/output/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16?format=json) | [`outputs`](#outputs) |
| [`/v1/output/{tx hash}/{index}`](https://carmine.libbitcoin.net:8143/v1/output/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/0?format=json) | [`output`](#output) |
| [`/v1/output/{tx hash}/{index}/script`](https://carmine.libbitcoin.net:8143/v1/output/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/0/script?format=json) | [`output_script`](#output_script) |
| [`/v1/output/{tx hash}/{index}/spender`](https://carmine.libbitcoin.net:8143/v1/output/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/0/spender?format=json) | [`output_spender`](#output_spender) |
| [`/v1/output/{tx hash}/{index}/spenders`](https://carmine.libbitcoin.net:8143/v1/output/f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16/0/spenders?format=json) | [`output_spenders`](#output_spenders) |
| `/v1/output/{tx hash}/{index}/subscribe` | [`output_subscribe`](#output_subscribe) |
| [`/v1/address/{script hash}`](https://carmine.libbitcoin.net:8143/v1/address/cc0d7111befe9f24f1824c797e837c5cff2f8773901ccb9aca0372a2a6c48d34?format=json) | [`address`](#address) |
| [`/v1/address/{script hash}/confirmed`](https://carmine.libbitcoin.net:8143/v1/address/cc0d7111befe9f24f1824c797e837c5cff2f8773901ccb9aca0372a2a6c48d34/confirmed?format=json) | [`address_confirmed`](#address_confirmed) |
| `/v1/address/{script hash}/unconfirmed` | [`address_unconfirmed`](#address_unconfirmed) |
| [`/v1/address/{script hash}/balance`](https://carmine.libbitcoin.net:8143/v1/address/cc0d7111befe9f24f1824c797e837c5cff2f8773901ccb9aca0372a2a6c48d34/balance?format=json) | [`address_balance`](#address_balance) |
| `/v1/address/{script hash}/subscribe` | [`address_subscribe`](#address_subscribe) |
| `/v1/account/{descriptor}` | [`account`](#account) |
| `/v1/account/{descriptor}/confirmed` | [`account_confirmed`](#account_confirmed) |
| `/v1/account/{descriptor}/unconfirmed` | [`account_unconfirmed`](#account_unconfirmed) |
| `/v1/account/{descriptor}/balance` | [`account_balance`](#account_balance) |
| `/v1/account/{descriptor}/subscribe` | [`account_subscribe`](#account_subscribe) |
| [`/v1/fees`](https://carmine.libbitcoin.net:8143/v1/fees?format=json) | [`fees`](#fees) |
| `/v1/template/{height}` | [`template`](#template) |
| `/v1/template/{height}/txs` | [`template_txs`](#template_txs) |
| `/v1/template/{height}/txs/details` | [`template_txs_details`](#template_txs_details) |
| `/v1/template/subscribe` | [`template_subscribe`](#template_subscribe) |
| [`/v1/txs/unconfirmed`](https://carmine.libbitcoin.net:8143/v1/txs/unconfirmed?format=json) | [`txs_unconfirmed`](#txs_unconfirmed) |
| [`/v1/txs/unconfirmed/details`](https://carmine.libbitcoin.net:8143/v1/txs/unconfirmed/details?format=json) | [`txs_unconfirmed_details`](#txs_unconfirmed_details) |
| `/v1/faucet` | [`faucet`](#faucet) |
| `/v1/faucet` (`POST`) | [`faucet_claim`](#faucet_claim) |

`/v1/headers`, `/v1/headers/{chain}`, `/v1/txs`, `/v1/txs/details`,
`/v1/txs/confirmed` and `/v1/txs/confirmed/details` are reserved and
return 501.

## 2. Calling pattern

Every request is a `GET` of a path under `/v1`, other than the `POST` of
[`tx_broadcast`](#tx_broadcast), [`tx_test`](#tx_test) and
[`faucet_claim`](#faucet_claim), on the `[native]` binding (default port
8180):

```
http://localhost:8180/v1/{object}/{identifier}/{component}?format={format}
```

```
$ curl "http://localhost:8180/v1/top?format=json"
[{"hash":"000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f","height":0,"header":{"hash":"000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f","version":1,"previous":"0000000000000000000000000000000000000000000000000000000000000000","merkle_root":"4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b","timestamp":1231006505,"bits":486604799,"nonce":2083236893},"chain":"confirmed"}]
```

### 2.1 Identifiers

| Identifier | Form |
| ---------- | ---- |
| Block, transaction hash | 64 hex characters, in the usual reversed (display) order |
| Height, position, index | Decimal, no leading zeros |
| Script hash | SHA-256 of an output script, reversed (display) hex, as in Electrum. An address method also takes an address (base58 or bech32/bech32m, of the `[prefix]` settings), and an undecodable one is refused with 400 |
| Descriptor | A [BIP380](https://github.com/bitcoin/bips/blob/master/bip-0380.mediawiki) output script descriptor with public keys only, percent-encoded, with or without its checksum. `addr()` also takes a 64 hex character script hash, and `sp()` a silent payment address, which requires the silent payment index (501 without it) |
| Filter type | `0` (BIP158 basic filter) |

### 2.2 Formats

| `format` | Media type | Response |
| -------- | ---------- | -------- |
| `json` | `application/json` | The object as JSON |
| `data` | `application/octet-stream` | The object's raw bytes, usually its wire serialization |
| `text` | `text/plain` | The `data` bytes as hex |
| `html` | `text/html` | The block explorer's page for the path |

`format` takes precedence over the `Accept` header. Without `format`, the
`Accept` header must name one of these media types exactly. Since `*/*`
(curl's default) names none of them, a request with neither is refused
with 406, so give `format` in requests from scripts and tools.

Hashes inside JSON are in display order, and hashes inside `data` and
`text` are in internal (wire) order. A number (such as a height or
balance) is returned as `data` in its minimal little-endian bytes, and as
`text` in their hex. Zero is the single byte `0x00`, so `00` in text,
and `0` in JSON. An empty set or empty data (such as an empty script) is
an empty `data` or `text` body.

Not every method supports every format. Each method below lists its
formats, and an unsupported one is refused with 406.

### 2.3 Options

| Option | Default | Applies to | Purpose |
| ------ | ------- | ---------- | ------- |
| `witness` | `true` | block, transaction and input methods | `false` omits witness data |
| `turbo` | `true` | address and account methods | `false` runs the query on one thread, as when `database.turbo` is off |
| `stop` | `false` | subscribe methods | `true` ends the subscription |
| `gap` | `20` | account methods | Consecutive unused addresses that end the scan of a ranged descriptor |

Each option but `gap` takes only `true` or `false`, and `gap` a decimal
number. Any other value is refused with 400, and an unknown option is
ignored. Methods that read the pool give every confirmable transaction,
with every conflicting one included
([Service Settings §6](../configuration/services#6-unconfirmed-conflicts)),
except [`fees`](#fees), which follows the template's choice among
conflicting transactions.

### 2.4 HTTP status codes

Over HTTP, each response carries one of these statuses
([RFC 9110 §15](https://www.rfc-editor.org/rfc/rfc9110.txt)). Over a websocket
there is no status (§2.6).

| Status | Meaning |
| ------ | ------- |
| 200 | Success |
| 400 | Invalid option, option value, target or body, or a rejected transaction |
| 401 | Credentials are configured and none were given |
| 403 | The credential does not permit the method, or the origin is not allowed |
| 404 | The object was not found |
| 405 | A `GET` of a `POST` method, or a `POST` of a `GET` method |
| 406 | The format is not supported by the method |
| 500 | Store integrity fault |
| 429 | A faucet claim within its cooldown or beyond its daily limit |
| 501 | A required index or feature is disabled (address index, client filters, transaction relay, faucet), or the path is reserved |
| 503 | The transaction pool is not yet open, or the faucet has no spendable funds |

### 2.5 Pruned blocks

Under pruning (`node.limited_blocks`), a block under the milestone is
stored without the input scripts and witnesses of its transactions, other
than the coinbase ([Querying pruned blocks](../configuration/setups#querying-pruned-blocks)).
Its header, transaction hashes, outputs, spends and details remain. A
method that would return a whole pruned block or transaction, or a
pruned input's script or witness, returns 404: `block`, `block_tx`,
`block_tx_input_script`, `tx`, `input_script` and `input_witness`.
`inputs` and `input` return the `point` and `sequence` of each pruned
input, as JSON only. `configuration` gives the pruned height as
`store.pruned`.

### 2.6 Websocket

Upgrade any request on the native port to a websocket.

- Each frame sent is one request path and query. A `POST` method's frame
  is its path and query, a newline, then its body as text.
- Each reply frame carries only the response body.
- JSON is the default format.
- `data` replies are binary frames.
- A request that finds nothing returns an empty frame.
- An invalid request is answered with its HTTP status. An invalid path
  or format leaves the websocket open. An invalid option, or a method the
  credential does not permit, closes it.
- Subscriptions are per connection.
- HTTP subscriptions are dormant until a websocket upgrade.
- A JSON notification is enveloped by its type,
  `{"notify":"<type>","data":<notification>}`, where the type is `top`,
  `block`, `tx`, `template`, `output`, `address` or `account`. The first reply to a
  subscription is not enveloped. `data` and `text` notifications are not
  enveloped.
- Address and account subscriptions on one connection are limited to
  `native.maximum_subscriptions` addresses, and output subscriptions
  separately to as many outputs, beyond which the subscription is refused
  with 400.

To subscribe with the `websockets` package (`pip install websockets`):

```python
import asyncio
import websockets

async def main():
    async with websockets.connect("ws://localhost:8180/") as socket:
        await socket.send("/v1/top/subscribe")
        while True:
            print(await socket.recv())

asyncio.run(main())
```

The first reply is the current tops, followed by the tops again each
time either chain changes ([top_subscribe](#top_subscribe)).

## 3. Server

### configuration

The store's contents, the node's and network's peer settings, the wallet
prefixes and the consensus rules. The node and network settings are also
discoverable by interrogating the node over P2P.

```
/v1/configuration
```

Formats: `json`.

```
$ curl "http://localhost:8180/v1/configuration?format=json"
```

```json
{
    "store": {
        "address": true,
        "filter": true,
        "silent": null,
        "turbo": true,
        "pruned": 0
    },
    "node": {
        "network": "mainnet",
        "limited": false,
        "blocks": true,
        "witness": true,
        "filters": false,
        "privacy": true
    },
    "prefix": {
        "p2kh": 0,
        "p2sh": 5,
        "wif": 128,
        "witness": "bc",
        "silent": "sp",
        "silent_scan": "spscan",
        "silent_spend": "spspend",
        "hd_private": 76066276,
        "hd_public": 76067358
    },
    "wallet": {
        "donate_address": null,
        "donate_name": null,
        "donate_message": null,
        "faucet_address": null,
        "faucet_amount": 100000,
        "faucet_fee_rate": 1.0,
        "faucet_cooldown_minutes": 10,
        "faucet_daily_limit": 10000000
    },
    "network": {
        "relay": true,
        "alert": false,
        "reject": false,
        "compact": true,
        "address": true,
        "witness_tx": true,
        "memory_pool": true,
        "not_found": true,
        "protocol_maximum": 70016,
        "protocol_minimum": 31800
    },
    "forks": {
        "bip16": true,
        "bip90": false,
        "bip30": true,
        "bip42": true,
        "bip34": true,
        "bip65": true,
        "bip66": true,
        "bip68": true,
        "bip112": true,
        "bip113": true,
        "bip141": true,
        "bip143": true,
        "bip147": true,
        "bip341": true,
        "bip342": true,
        "bip54_timewarp": true,
        "bip54_timespan": true,
        "bip54_sigops": true,
        "bip54_txsize": true,
        "bip54_coinbase": true,
        "retarget": true,
        "difficult": true,
        "time_warp_patch": false,
        "block_storm_patch": false,
        "signet": false,
        "ltc_time_warp_patch": false,
        "ltc_retarget_overflow_patch": false,
        "ltc_scrypt_proof_of_work": false
    },
    "server": {
        "native": {
            "advertise": ["http://localhost:8180", "https://localhost:8143"]
        },
        "stratum_v1": {
            "advertise": ["ws://pool.example.com:8880"],
            "payout_address": "bc1q...",
            "coinbase_tag": null
        }
    }
}
```

| Field | Meaning |
| ----- | ------- |
| `store.address` | The address index is enabled |
| `store.filter` | Client filters are enabled |
| `store.silent` | The height from which the silent payment index starts, or `null` if it is disabled |
| `store.turbo` | `database.turbo` |
| `store.pruned` | The height above which blocks are not pruned, or `0` |
| `node.network` | The network whose genesis block is configured (`mainnet`, `testnet3`, `testnet4`, `testnet5`, `regtest` or `signet`), or empty if none |
| `node.limited` | `node.limited_blocks` |
| `node.blocks` | `node.provide_blocks` |
| `node.witness` | `node.provide_witness` |
| `node.filters` | `node.provide_filters` |
| `node.privacy` | `node.provide_privacy` |
| `prefix.*` | Each `[prefix]` setting of the same name |
| `wallet.donate_address` | `wallet.donate_address`, as an address, or `null` |
| `wallet.donate_name` | `wallet.donate_name`, or `null` |
| `wallet.donate_message` | `wallet.donate_message`, or `null` |
| `wallet.faucet_address` | The address of `wallet.faucet_private_key`, or `null` if none |
| `wallet.faucet_*` | Each other `wallet.faucet_*` setting of the same name |
| `network.relay` | `peer.enable_relay` |
| `network.alert` | `peer.enable_alert` |
| `network.reject` | `peer.enable_reject` |
| `network.compact` | `peer.enable_compact` |
| `network.address` | `peer.enable_address` |
| `network.witness_tx` | `peer.enable_witness_tx` |
| `network.memory_pool` | `peer.enable_memory_pool` |
| `network.not_found` | `peer.enable_not_found` |
| `network.protocol_maximum` | `peer.protocol_maximum` |
| `network.protocol_minimum` | `peer.protocol_minimum` |
| `forks.*` | Each `[forks]` setting of the same name |
| `server.*` | Each enabled service with `advertise` set, by section name |
| `server.*.advertise` | Its `advertise` URLs |
| `server.stratum_v1.payout_address`, `server.stratum_v2.payout_address` | `payout_address`, or `null` if empty |
| `server.stratum_v1.coinbase_tag`, `server.stratum_v2.coinbase_tag` | `coinbase_tag`, or `null` if empty |
| `server.stratum_sl.payout_address`, `server.stratum_sl.coinbase_tag` | As for `stratum_v1` |
| `server.stratum_sl.graffiti_budget` | `stratum_sl.graffiti_budget` |
| `server.stratum_sl.miner_outputs` | `stratum_sl.miner_outputs` |

Served on the admin port ([Admin](admin)), the response also has an `admin` object:

| Field | Meaning |
| ----- | ------- |
| `admin.accounts` | Descriptors by name: `donate` (`wallet.donate_account`), `faucet` (the faucet address), `stratum_v1`, `stratum_v2` and `stratum_sl` (each enabled service's `payout_address`), and `account1`, `account2` and so on (each `wallet.account`), each present only if configured |
| `admin.cores` | The number of CPU cores |
| `admin.memory` | The bytes of physical memory |
| `admin.disk` | The bytes of capacity of the store's volume, or `null` if unknown |

### top

The strong tops: the top block of the confirmed chain, and of the
candidate chain where it differs.

```
/v1/top
```

Formats: `json`, `data`, `text`.

```json
[
    {
        "hash": "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f",
        "height": 0,
        "header": {
            "hash": "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f",
            "version": 1,
            "previous": "0000000000000000000000000000000000000000000000000000000000000000",
            "merkle_root": "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b",
            "timestamp": 1231006505,
            "bits": 486604799,
            "nonce": 2083236893
        },
        "chain": "confirmed"
    }
]
```

The array is the confirmed top, then the candidate top. When both are
the same block it is one element, labeled `confirmed`. A caller that
wants only the confirmed top reads the first. Each top is its block
hash, its height, its header and its `chain`. `data` is each top in the
same order, its block hash (32 bytes), its height (4 bytes,
little-endian) and its header (80 bytes), 116 bytes each. For this top,
`text` is:

```
6fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000000000000100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c
```

The candidate chain is the chain of headers the node is working toward,
and it runs ahead of the confirmed chain during sync. The two tops can be
at the same height with different hashes, on competing branches. A
candidate top below the confirmed top is a pending reorganization.

### top_subscribe

The confirmed and candidate tops, followed by a notification each time
either chain changes.

```
/v1/top/subscribe
```

Formats: `json`, `data`, `text`. Options: `stop`.

The reply is the current tops, as for `top`. Over a websocket, the tops
are sent again each time a block is confirmed, the confirmed chain is
reorganized, headers are added to the candidate chain, or the candidate
chain is regressed or disorganized:

```
→ /v1/top/subscribe
← [{"hash":"…","height":9,"header":{…},"chain":"confirmed"},{"hash":"…","height":12,"header":{…},"chain":"candidate"}]
← {"notify":"top","data":[{"hash":"…","height":10,"header":{…},"chain":"confirmed"},{"hash":"…","height":12,"header":{…},"chain":"candidate"}]}
→ /v1/top/subscribe?stop=true
←
```

### top_chain

The top block of one chain.

```
/v1/top/{chain}
/v1/headers/{chain}/top
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/top/confirmed?format=json"
```

```json
{
    "hash": "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f",
    "height": 0,
    "header": {
        "hash": "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f",
        "version": 1,
        "previous": "0000000000000000000000000000000000000000000000000000000000000000",
        "merkle_root": "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b",
        "timestamp": 1231006505,
        "bits": 486604799,
        "nonce": 2083236893
    },
    "chain": "confirmed"
}
```

The top is as for `top`, so `data` is 116 bytes.

### top_height

The height of the top block of one chain.

```
/v1/top/{chain}/height
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/top/candidate/height?format=json"
0
```

`data` is the height in 4 bytes, little-endian.

### headers_top

The top of every branch of the header tree.

```
/v1/headers/top
```

Formats: `json`, `data`, `text`.

The strong tops, as for `top`, followed by the top of each weak branch,
a stored branch that is on neither chain. A weak branch top has no
`chain` field. `data` and `text` are each top in the same order, 116
bytes each.

## 4. Blocks

In the block paths below, `{block}` is `hash/{block hash}`,
`confirmed/{height}` or `candidate/{height}`. A hash finds any stored
block, and a height finds the block at that height on the named chain.
Near the candidate top, a block's transactions may not be downloaded or
its filter computed yet, and those are not found.

### block

A block.

```
/v1/block/{block}
```

Formats: `json`, `data`, `text`. Options: `witness`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0?format=json"
```

```json
{
    "header": {
        "hash": "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f",
        "version": 1,
        "previous": "0000000000000000000000000000000000000000000000000000000000000000",
        "merkle_root": "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b",
        "timestamp": 1231006505,
        "bits": 486604799,
        "nonce": 2083236893,
        "height": 0
    },
    "transactions": [
        {
            "hash": "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b",
            "version": 1,
            "inputs": [
                {
                    "point": {
                        "hash": "0000000000000000000000000000000000000000000000000000000000000000",
                        "index": 4294967295
                    },
                    "script": "[ffff001d] [04] [5468652054696d65732030332f4a616e2f32303039204368616e63656c6c6f72206f6e206272696e6b206f66207365636f6e64206261696c6f757420666f722062616e6b73]",
                    "witness": "",
                    "sequence": 4294967295
                }
            ],
            "outputs": [
                {
                    "value": 5000000000,
                    "script": "[04678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61deb649f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5f] checksig"
                }
            ],
            "locktime": 0
        }
    ]
}
```

Scripts are written as tokens: pushes as `[hex]` and opcodes by name.
`data` is the block in wire format, with witness data (BIP144) unless
`witness=false`, which also omits `witness` from the JSON.

### block_header

A block header.

```
/v1/block/{block}/header
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0/header?format=json"
```

```json
{
    "hash": "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f",
    "version": 1,
    "previous": "0000000000000000000000000000000000000000000000000000000000000000",
    "merkle_root": "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b",
    "timestamp": 1231006505,
    "bits": 486604799,
    "nonce": 2083236893,
    "height": 0
}
```

`text` is the 80 byte header in hex:

```
0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c
```

### block_header_context

The validation context of a block: its median time past, its state and
the soft forks active at its height.

```
/v1/block/{block}/header/context
```

Formats: `json`.

```
$ curl "http://localhost:8180/v1/block/confirmed/1/header/context?format=json"
```

```json
{
    "hash": "00000000839a8e6886ab5951d76f411475428afc90947ee320161bbf18eb6048",
    "height": 1,
    "mtp": 1231006505,
    "state": {
        "size": 215,
        "weight": 860,
        "count": 1,
        "validated": true,
        "confirmed": true,
        "candidate": false,
        "confirmable": true,
        "unconfirmable": false
    },
    "forks": {
        "bip30": true,
        "bip34": false,
        "bip66": false,
        "bip65": false,
        "bip68": false,
        "bip112": false,
        "bip113": false,
        "bip141": false,
        "bip143": false,
        "bip147": false,
        "bip42": true,
        "bip341": false,
        "bip342": false,
        "bip54_timewarp": false,
        "bip54_timespan": false,
        "bip54_sigops": false,
        "bip54_txsize": false,
        "bip54_coinbase": false
    }
}
```

`state` is present once the block's transactions are stored. `confirmed`
is true for a block of the confirmed chain, and `candidate` for a block
of the candidate chain that is not confirmed; a block with neither is on
no chain. `confirmable` is true once the block has passed confirmation,
and `unconfirmable` once it has failed; a block with neither has not yet
been confirmed or rejected. A block below a checkpoint or milestone is
validated and confirmable without being checked. `forks` shows
each soft fork as active or not at the block's height. BIP30, BIP42 and BIP90
are configured forks, active at every height when configured
([Activation](../architecture/system/chain#43-activation)). The mainnet
defaults configure BIP30 and BIP42, not BIP90. BIP54 has no mainnet
activation, and the other forks activate later in the chain.

### block_details

Sizes, value and reward of a block.

```
/v1/block/{block}/details
```

Formats: `json`.

```
$ curl "http://localhost:8180/v1/block/confirmed/1/details?format=json"
```

```json
{
    "hash": "00000000839a8e6886ab5951d76f411475428afc90947ee320161bbf18eb6048",
    "height": 1,
    "count": 1,
    "segregated": false,
    "nominal": 215,
    "maximal": 215,
    "weight": 860,
    "virtual": 215,
    "value": 0,
    "fees": 0,
    "subsidy": 5000000000,
    "reward": 5000000000,
    "claim": 5000000000
}
```

| Field | Meaning |
| ----- | ------- |
| `count` | Transactions in the block |
| `segregated` | The block has witness data |
| `nominal`, `maximal` | Size without and with witness data |
| `weight`, `virtual` | Weight and virtual size |
| `value` | Total value of the block's inputs |
| `fees` | Total fees |
| `subsidy` | Block subsidy |
| `reward` | Fees plus subsidy |
| `claim` | Total value of the coinbase outputs |

### block_txs

The transaction hashes of a block, in order.

```
/v1/block/{block}/txs
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0/txs?format=json"
```

```json
[
    "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b"
]
```

`data` is the 32 byte hashes concatenated, in internal order.

### block_txs_details

The sizes, value, fee and cluster of each transaction of a block, in
order, the coinbase first.

```
/v1/block/{block}/txs/details
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/block/confirmed/1/txs/details?format=json"
```

```json
[
    {
        "segregated": false,
        "nominal": 134,
        "maximal": 134,
        "weight": 536,
        "virtual": 134,
        "value": 5000000000,
        "spend": 5000000000,
        "fee": 0,
        "cluster": 0
    }
]
```

| Field | Meaning |
| ----- | ------- |
| `segregated` | The transaction has witness data |
| `nominal`, `maximal` | Size without and with witness data |
| `weight`, `virtual` | Weight and virtual size |
| `value` | Total value of the inputs; for the coinbase, the block reward (subsidy and fees) |
| `spend` | Total value of the outputs; for the coinbase, the reward claimed |
| `fee` | `value` less `spend`; 0 for the coinbase |
| `cluster` | Label of the transaction's cluster, numbered in order of first appearance |

A cluster is a set of the block's transactions joined by spends among
them: a transaction that spends an output of another in the block is in
its cluster.

`data` is a 36 byte record for each transaction, in the same order, its
fields little-endian:

| Bytes | Field |
| ----- | ----- |
| 4 | `nominal` |
| 4 | `maximal` |
| 8 | `value` |
| 8 | `spend` |
| 8 | `fee` |
| 4 | `cluster` |

`text` is the same bytes in hex. The other `json` fields follow from the
sizes: `segregated` is `maximal` other than `nominal`, and `weight` and
`virtual` are computed from both.

### block_tx

The transaction at a position in a block.

```
/v1/block/{block}/tx/{position}
```

Formats: `json`, `data`, `text`. Options: `witness`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0/tx/0?format=json"
```

The response is the transaction, as for [`tx`](#tx).

### block_tx_input_script

The script of an input of the transaction at a position in a block.

```
/v1/block/{block}/tx/{position}/input/{index}/script
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0/tx/0/input/0/script?format=json"
```

```json
"[ffff001d] [04] [5468652054696d65732030332f4a616e2f32303039204368616e63656c6c6f72206f6e206272696e6b206f66207365636f6e64206261696c6f757420666f722062616e6b73]"
```

The response is the script, as for [`input_script`](#input_script).

### block_tx_output_script

The script of an output of the transaction at a position in a block.

```
/v1/block/{block}/tx/{position}/output/{index}/script
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0/tx/0/output/0/script?format=json"
```

```json
"[04678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61deb649f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5f] checksig"
```

The response is the script, as for [`output_script`](#output_script).

### block_filter

The BIP158 client filter of a block. Requires client filters
(`node.provide_filters`).

```
/v1/block/{block}/filter/{type}
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0/filter/0?format=json"
```

```json
"019dfca8"
```

### block_filter_hash

The hash of a block's client filter.

```
/v1/block/{block}/filter/{type}/hash
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0/filter/0/hash?format=json"
```

```json
"c03705b2d6fb76a59664f1d63fe8fdbb2dc076d18175fdc51d11c43afaf78a4c"
```

### block_filter_header

The client filter header of a block, which commits to its filter and
all those before it.

```
/v1/block/{block}/filter/{type}/header
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/block/confirmed/0/filter/0/header?format=json"
```

```json
"21584579b7eb08997773e5aeff3a7f932700042d0ed2a6129012b7d7ae81b750"
```

### block_subscribe

The top block hash, followed by a notification for each newly confirmed
block.

```
/v1/block/subscribe
```

Formats: `json`, `data`, `text`. Options: `stop`.

```
→ /v1/block/subscribe
← "000000008d9dc510f23c2657fc4f67bea30078cc05a90eb89e84cc475c080805"
← {"notify":"block","data":"<hash of the next confirmed block>"}
```

## 5. Transactions

### tx

A transaction, confirmed or unconfirmed.

```
/v1/tx/{tx hash}
```

Formats: `json`, `data`, `text`. Options: `witness`.

```
$ curl "http://localhost:8180/v1/tx/4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b?format=json"
```

```json
{
    "hash": "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b",
    "version": 1,
    "inputs": [
        {
            "point": {
                "hash": "0000000000000000000000000000000000000000000000000000000000000000",
                "index": 4294967295
            },
            "script": "[ffff001d] [04] [5468652054696d65732030332f4a616e2f32303039204368616e63656c6c6f72206f6e206272696e6b206f66207365636f6e64206261696c6f757420666f722062616e6b73]",
            "witness": "",
            "sequence": 4294967295
        }
    ],
    "outputs": [
        {
            "value": 5000000000,
            "script": "[04678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61deb649f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5f] checksig"
        }
    ],
    "locktime": 0
}
```

`data` is the transaction in wire format, with witness data (BIP144)
unless `witness=false`.

### tx_header

The header of the block that confirms a transaction.

```
/v1/tx/{tx hash}/header
```

Formats: `json`, `data`, `text`.

The response is the header, as for [`block_header`](#block_header). An
unconfirmed transaction returns 404.

### tx_details

Sizes, value and fee of a transaction, and where it is confirmed.

```
/v1/tx/{tx hash}/details
```

Formats: `json`.

```
$ curl "http://localhost:8180/v1/tx/0e3e2357e806b6cdb1f70b54c3a3a17b6714ee1f0e68bebb44a74b1efd512098/details?format=json"
```

```json
{
    "segregated": false,
    "coinbase": true,
    "nominal": 134,
    "maximal": 134,
    "weight": 536,
    "virtual": 134,
    "value": 0,
    "spend": 5000000000,
    "fee": 0,
    "confirmed": {
        "height": 1,
        "position": 0
    }
}
```

`value` is the total of the inputs, `spend` the total of the outputs, and
`fee` their difference. `confirmed` is present only for a transaction
in a block of the confirmed chain. Any other transaction has `time`,
when it was pooled, in Unix seconds, if it is in the pool, and
`confirmable: true` if it can confirm; a coinbase is never confirmable.
Without either `confirmed` or `confirmable`, a transaction cannot
confirm, or for a coinbase is not confirmed. The time of a confirmed
transaction is that of its block ([`tx_header`](#tx_header)).

### tx_subscribe

A notification for each new transaction. Websocket only.

```
/v1/tx/subscribe
```

Formats: `json`, `data`, `text`. Options: `stop`.

```
→ /v1/tx/subscribe
←
← {"notify":"tx","data":"0e3e2357e806b6cdb1f70b54c3a3a17b6714ee1f0e68bebb44a74b1efd512098"}
```

The reply is empty, and each new transaction then sends its hash.

### tx_broadcast

Validates a transaction, admits it to the pool and relays it to peers,
returning its hash.

```
POST /v1/tx
```

Formats: `json`, `data`, `text`.

The body is the transaction's wire serialization, as raw bytes
(`application/octet-stream`) or as hex text (any other content type, and
over a websocket). An undecodable body is refused with 400.

```
$ curl -H "Content-Type: text/plain" --data "0200000001..." "http://localhost:8180/v1/tx?format=json"
"0e3e2357e806b6cdb1f70b54c3a3a17b6714ee1f0e68bebb44a74b1efd512098"
```

The response is as for a transaction hash: `data` is its 32 bytes in
internal order, and `text` their hex. A transaction already stored
returns its hash. A rejected transaction is answered with 400 and its
reason as `text/plain`, such as `pooling disabled` while transaction
relay (`peer.enable_relay`) is disabled or the chain is not current.

### tx_test

Validates a transaction against the pool as [`tx_broadcast`](#tx_broadcast)
does, but neither admits nor relays it.

```
POST /v1/tx/test
```

Formats: `json`, `data`, `text`.

The body and response are as for [`tx_broadcast`](#tx_broadcast).

## 6. Inputs

### inputs

All inputs of a transaction.

```
/v1/input/{tx hash}
```

Formats: `json`, `data`, `text`. Options: `witness`.

```
$ curl "http://localhost:8180/v1/input/4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b?format=json"
```

```json
[
    {
        "point": {
            "hash": "0000000000000000000000000000000000000000000000000000000000000000",
            "index": 4294967295
        },
        "script": "[ffff001d] [04] [5468652054696d65732030332f4a616e2f32303039204368616e63656c6c6f72206f6e206272696e6b206f66207365636f6e64206261696c6f757420666f722062616e6b73]",
        "witness": "",
        "sequence": 4294967295
    }
]
```

`data` is the inputs in wire format, concatenated without a count, and
without witness data.

An input of a pruned transaction ([Pruned blocks](#25-pruned-blocks)) has
only its `point` and `sequence`, as JSON only:

```json
{
    "point": {
        "hash": "...",
        "index": 0
    },
    "sequence": 4294967295
}
```

### input

One input of a transaction.

```
/v1/input/{tx hash}/{index}
```

Formats: `json`, `data`, `text`. Options: `witness`.

The response is the input, as one element of [`inputs`](#inputs).

### input_script

The script of an input.

```
/v1/input/{tx hash}/{index}/script
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/input/4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b/0/script?format=json"
```

```json
"[ffff001d] [04] [5468652054696d65732030332f4a616e2f32303039204368616e63656c6c6f72206f6e206272696e6b206f66207365636f6e64206261696c6f757420666f722062616e6b73]"
```

`data` is the script bytes, without a length prefix.

### input_witness

The witness of an input.

```
/v1/input/{tx hash}/{index}/witness
```

Formats: `json`, `data`, `text`.

JSON is the witness elements as tokens, for example `"[313131]"`. `data`
is the elements concatenated, each with its length prefix.

## 7. Outputs

### outputs

All outputs of a transaction.

```
/v1/output/{tx hash}
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/output/4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b?format=json"
```

```json
[
    {
        "value": 5000000000,
        "script": "[04678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61deb649f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5f] checksig"
    }
]
```

`data` is the outputs in wire format, concatenated without a count.

### output

One output of a transaction.

```
/v1/output/{tx hash}/{index}
```

Formats: `json`, `data`, `text`.

The response is the output, as one element of [`outputs`](#outputs).

### output_script

The script of an output.

```
/v1/output/{tx hash}/{index}/script
```

Formats: `json`, `data`, `text`.

```
$ curl "http://localhost:8180/v1/output/4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b/0/script?format=json"
```

```json
"[04678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61deb649f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5f] checksig"
```

### output_spender

The confirmed input that spends an output.

```
/v1/output/{tx hash}/{index}/spender
```

Formats: `json`, `data`, `text`.

```json
{
    "hash": "<spending transaction hash>",
    "index": 0
}
```

The response is the spending input's point: its transaction hash and
input index. An unspent output, or one spent only by an unconfirmed
transaction, returns 404.

### output_spenders

Every input that spends an output, confirmed or unconfirmed.

```
/v1/output/{tx hash}/{index}/spenders
```

Formats: `json`, `data`, `text`.

The response is an array of points, as for
[`output_spender`](#output_spender). An output with no spender returns
404.

### output_subscribe

The output's height and its spenders, followed by a notification each
time either changes.

```
/v1/output/{tx hash}/{index}/subscribe
```

Formats: `json`. Options: `stop`.

The reply and each notification (type `output`) are
`{"hash", "index", "height", "spenders"}`, where `height` is `null` while
unconfirmed, and each spender is `{"hash", "index", "height"}`. An output
whose transaction is removed is sent as `{"hash", "index", "removed"}`,
with the state that removed it, and the subscription ends. An unknown
output returns 404, and each subscription counts against
`native.maximum_subscriptions`, with 400 beyond it.

## 8. Addresses

Address methods identify an address by its script hash (§2.1). They
require the address index, which is enabled unless disabled
([Configuration §5.13](../configuration/setups#13-disable-the-address-index)),
and return 501 without it.

### address

Every output ever paid to the address, spent or unspent, confirmed or
unconfirmed.

```
/v1/address/{script hash}
```

Formats: `json`, `data`, `text`. Options: `turbo`.

```
$ curl "http://localhost:8180/v1/address/cc0d7111befe9f24f1824c797e837c5cff2f8773901ccb9aca0372a2a6c48d34?format=json"
```

```json
[
    {
        "point": {
            "hash": "0e3e2357e806b6cdb1f70b54c3a3a17b6714ee1f0e68bebb44a74b1efd512098",
            "index": 0
        },
        "value": 5000000000
    }
]
```

`data` is each output's point (36 bytes) and value (8 bytes),
concatenated. An address with no outputs returns 404.

### address_confirmed

The address's confirmed unspent outputs.

```
/v1/address/{script hash}/confirmed
```

Formats: `json`, `data`, `text`. Options: `turbo`.

The response has the same form as [`address`](#address).

### address_unconfirmed

The address's unconfirmed unspent outputs.

```
/v1/address/{script hash}/unconfirmed
```

Formats: `json`, `data`, `text`. Options: `turbo`.

The response has the same form as [`address`](#address).

### address_balance

The total value of the address's confirmed unspent outputs.

```
/v1/address/{script hash}/balance
```

Formats: `json`, `data`, `text`. Options: `turbo`.

| Request | Response |
| ------- | -------- |
| `?format=json` | `5000000000` |
| `?format=text` | `00f2052a01` |

An address with no funds returns `0`.

### address_subscribe

The address's outputs, as for [`address`](#address).

```
/v1/address/{script hash}/subscribe
```

Formats: `json`, `data`, `text`. Options: `turbo`, `stop`.

The reply is the address's outputs, as for [`address`](#address). Its
notifications depend on the format of the subscription:

- `json`: the change to the outputs, sent when a block or a pool
  transaction touches the address, or a pooled transaction of its
  outputs changes state. `outpoints` are the outputs added, and
  `removed` those dropped, each with the state of its transaction
  (`confirmed`, `confirmable`, `unconfirmable` or `unknown`), and each
  removal its `reason`.
- `data`, `text`: the hash of each transaction that touches the address.

```
→ /v1/address/cc0d7111befe9f24f1824c797e837c5cff2f8773901ccb9aca0372a2a6c48d34/subscribe?format=json
← [{"point":{"hash":"0e3e…2098","index":0},"value":5000000000}]
← {"notify":"address","data":{"address":"cc0d…8d34","outpoints":[{"point":{"hash":"…","index":1},"value":100000}],"removed":[]}}
```

A subscription is refused with 400 beyond `native.maximum_subscriptions`
(§2.6).

## 9. Accounts

Account methods identify an account by its output script descriptor
(§2.1), such as `wpkh([d34db33f/84h/0h/0h]xpub…/0/*)`, percent-encoded in
the path. A descriptor with a private key is refused with 400. They
require the address index, as do address methods (§8), and return 501
without it.

A ranged descriptor (one ending in `*`) is scanned from index 0 until
`gap` consecutive addresses are unused past the last used one. Other
descriptors have one address. An account's transactions are each
confirmed or unconfirmed transaction that pays or spends one of its
addresses. Unconfirmed transactions are those that can confirm, with
every conflicting one included, and the sets of conflicting ones are
given as `conflicts`. A scan that exceeds `native.maximum_history` is
refused with 400.

### account

The account's addresses, transactions and pool conflicts.

```
/v1/account/{descriptor}
```

Formats: `json`, `data`, `text`. Options: `gap`, `turbo`.

```json
{
    "descriptor": "wpkh([d34db33f/84h/0h/0h]xpub…/0/*)",
    "height": 950000,
    "branches": [
        {
            "descriptor": "wpkh([d34db33f/84h/0h/0h]xpub…/0/*)#8fhd9pwu",
            "next_index": 2,
            "next_address": "bc1q…",
            "used": 2
        }
    ],
    "txs": [
        {
            "hash": "…",
            "height": 949990,
            "position": 1130,
            "time": 1765152321,
            "coinbase": false,
            "outputs": [
                { "index": 0, "value": 250000, "address": "<script hash>" }
            ],
            "inputs": []
        },
        {
            "hash": "…",
            "height": null,
            "position": 0,
            "time": 1765158840,
            "coinbase": false,
            "outputs": [],
            "inputs": [
                { "hash": "…", "index": 0, "value": 250000, "address": "<script hash>" }
            ]
        }
    ],
    "conflicts": [
        {
            "complete": true,
            "exact": true,
            "pessimistic": ["…"],
            "optimistic": ["…"],
            "expected": ["…"],
            "txs": [
                { "hash": "…", "inputs": [ { "hash": "…", "index": 0, "value": 250000 } ] }
            ]
        }
    ]
}
```

| Field | Meaning |
| ----- | ------- |
| `descriptor` | The descriptor as requested |
| `height` | The confirmed top |
| `branches.descriptor` | The descriptor, normalized with its checksum |
| `branches.next_index` | The index following the last used address |
| `branches.next_address` | The address at `next_index`, or `null` if its script has no address form |
| `branches.used` | The number of used addresses |
| `txs.hash` | The transaction hash |
| `txs.height` | Its confirmed height, or `null` if unconfirmed |
| `txs.position` | Its position in its block, or `0` if unconfirmed |
| `txs.time` | Its block's timestamp if confirmed, otherwise the time the pool received it |
| `txs.coinbase` | It is a coinbase |
| `txs.outputs` | Its outputs that pay the account: index, value and script hash |
| `txs.inputs` | Its inputs that spend from the account: the point spent, its value and script hash |
| `conflicts` | Each set of conflicting pool transactions that pay or spend from the account |
| `conflicts.complete` | Every transaction of the set is given |
| `conflicts.exact` | Every outcome of the set was weighed |
| `conflicts.pessimistic`, `conflicts.optimistic` | The transactions of the outcome of least and of greatest value to the account |
| `conflicts.expected` | The transactions of the outcome that the template chooses |
| `conflicts.txs` | Each transaction of the set, with the outputs it spends |

The outcomes select as the `balance` setting does
([Service Settings §6](../configuration/services#6-unconfirmed-conflicts)).

### account_confirmed

The account, with only its confirmed transactions.

```
/v1/account/{descriptor}/confirmed
```

Formats: `json`, `data`, `text`. Options: `gap`, `turbo`.

The response has the same form as [`account`](#account).

### account_unconfirmed

The account, with only its unconfirmed transactions.

```
/v1/account/{descriptor}/unconfirmed
```

Formats: `json`, `data`, `text`. Options: `gap`, `turbo`.

The response has the same form as [`account`](#account).

### account_balance

The total value of the account's confirmed unspent outputs.

```
/v1/account/{descriptor}/balance
```

Formats: `json`, `data`, `text`. Options: `gap`, `turbo`.

The response has the same form as [`address_balance`](#address_balance).

### account_subscribe

The account, as for [`account`](#account), followed by a notification
each time it changes.

```
/v1/account/{descriptor}/subscribe
```

Formats: `json`, `data`, `text`. Options: `gap`, `turbo`, `stop`. The
reply is in the format requested, and notifications are JSON.

A notification is the account with only the transactions that changed:
those newly paying or spending it, those confirmed, and those that
returned to the pool. Transactions that dropped from it are listed in
`removed`, each with the state that dropped it (`unconfirmable` or
`unknown`), as `{"hash", "reason"}`. One is also sent when its conflicts change. When an address
at or past `next_index` is used, the scan extends to `gap` addresses past
it.

```
→ /v1/account/wpkh(…)/subscribe
← {"descriptor":"wpkh(…)","height":950000,"branches":[…],"txs":[…],"conflicts":[]}
← {"notify":"account","data":{"descriptor":"wpkh(…)","height":950001,"branches":[…],"txs":[{"hash":"…","height":950001,…}],"conflicts":[],"removed":[]}}
→ /v1/account/wpkh(…)/subscribe?stop=true
←
```

The addresses of a subscribed account count toward
`native.maximum_subscriptions` (§2.6).

## 10. Pool

These answer from the transaction pool, so they require transaction
relay (`peer.enable_relay`): without it they return 501, and until the
pool opens, 503.

### fees

The fee rates of the confirmable transactions of the pool.

```
/v1/fees
```

Formats: `json`.

```json
{
    "count": 17054,
    "virtual": 9734212,
    "fee": 41208733,
    "histogram": [[12.5, 50211], [4.1, 50004], [1.0, 23119]],
    "estimates": {
        "economical": {"1": 12.5, "3": 8.2, "6": 5.0, "12": 3.1, "144": 1.0},
        "conservative": {"1": 14.0, "3": 9.6, "6": 6.3, "12": 4.0, "144": 1.2},
        "geometric": {"1": 12.9, "3": 8.5, "6": 5.2, "12": 3.3, "144": 1.0},
        "basic": {"1": 12.0, "3": 8.0, "6": 4.8, "12": 3.0, "144": 1.0}
    },
    "projection": [[[25.0, 20113], [12.5, 20480], [9.8, 20007]], [[8.1, 20096]]]
}
```

| Field | Meaning |
| ----- | ------- |
| `count` | Confirmable transactions |
| `virtual` | Their total virtual size |
| `fee` | Their total fee, in satoshis |
| `histogram` | `[rate, virtual]` bins in descending fee rate (satoshis per virtual byte), each closed once it exceeds 50,000 virtual bytes |
| `estimates` | The fee estimate of each mode (`economical`, `conservative`, `geometric`, `basic`) for targets of 1, 3, 6, 12 and 144 blocks, in satoshis per virtual byte, each `null` where none is made; `null` while estimates are disabled or premature ([Fee Estimation](../architecture/node/fees/index)) |
| `projection` | The pool projected into the blocks of the next 144, each as a histogram of the transactions it takes, in bins closed once they exceed 20,000 virtual bytes; `null` while estimates are disabled or premature |

### template

A summary of the template of the next block.

```
/v1/template/{height}
```

Formats: `json`.

```json
{
    "height": 950001,
    "count": 3412,
    "virtual": 997921,
    "weight": 3991684,
    "fees": 2310441,
    "clusters": 2987
}
```

| Field | Meaning |
| ----- | ------- |
| `height` | Height of the block |
| `count` | Transactions, without the coinbase |
| `virtual`, `weight` | Virtual size and weight of those transactions |
| `fees` | Their total fee |
| `clusters` | Their clusters ([`block_txs_details`](#block_txs_details)) |

Only the template of the next block, the confirmed top plus one, is
held. Any other height returns 404.

### template_txs

The transaction hashes of the template, in block order.

```
/v1/template/{height}/txs
```

Formats: `json`, `data`, `text`.

Position 0 is the coinbase, which the template does not contain, given
as the null hash (64 zeros), so that each position is that of the mined
block. `data` is the 32 byte hashes concatenated, in internal order.

### template_txs_details

The details of each transaction of the template, in block order, as for
[`block_txs_details`](#block_txs_details).

```
/v1/template/{height}/txs/details
```

Formats: `json`, `data`, `text`.

Position 0 models the coinbase from the space reserved for it
(`mine.coinbase_weight`): `maximal` is the size the reservation allows
with witness, and `nominal` that less the witness and its commitment
output (527 and 444 at the default 2000, so `weight` 1859 and `virtual`
465). `value` and `spend` are the block reward, the subsidy and the
template's fees. Its `cluster` is 0, and the clusters of the
transactions follow from 1.

### template_subscribe

A notification for each new template. Websocket only.

```
/v1/template/subscribe
```

Formats: `json`, `data`, `text`. Options: `stop`.

```
→ /v1/template/subscribe
←
← {"notify":"template","data":950001}
```

The reply is empty, and each new template then sends its height: a JSON
number (enveloped, §2.6), or four bytes little-endian as `data`, or their hex as `text`.
While subscribed, the node keeps building templates, replacing them on
each new block and as the pool changes (`mine.template_interval_seconds`).

### txs_unconfirmed

The transaction hashes of the confirmable transactions of the pool, in
pool order.

```
/v1/txs/unconfirmed
```

Formats: `json`, `data`, `text`.

`data` is the 32 byte hashes concatenated, in internal order.

### txs_unconfirmed_details

The details of each confirmable transaction of the pool, in the order of
[`txs_unconfirmed`](#txs_unconfirmed), as for
[`block_txs_details`](#block_txs_details), with the time each was pooled.

```
/v1/txs/unconfirmed/details
```

Formats: `json`, `data`, `text`.

There is no coinbase entry. Each object adds `time`, when the
transaction was pooled, in Unix seconds. Its `data` record adds `time`
as 4 more bytes, little-endian, 40 bytes in all.

## 11. Faucet

These answer only if a faucet is configured (`wallet.faucet_private_key`)
and the address index is enabled, and return 501 otherwise. They require
the transaction pool (`peer.enable_relay`), and return 503 until it opens
([Faucet](../configuration/setups#20-faucet)).

### faucet

The faucet's spendable funds and the limits of the requesting client.

```
/v1/faucet
```

Formats: `json`.

```json
{
    "spendable": 48500000,
    "next_claim_seconds": 412,
    "daily_remaining": 9700000,
    "daily_reset_seconds": 79310
}
```

| Field | Meaning |
| ----- | ------- |
| `spendable` | Satoshis of the faucet address's mature unspent outputs |
| `next_claim_seconds` | Seconds until the client may claim, or `0` |
| `daily_remaining` | Satoshis the faucet may yet pay in the day, or `null` if `faucet_daily_limit` is `0` |
| `daily_reset_seconds` | Seconds until the day ends, `0` if none has started, or `null` if `faucet_daily_limit` is `0` |

The client is the requesting host. A day starts with its first claim and
lasts 24 hours.

### faucet_claim

Pays `faucet_amount` to an address, returning the hash of the
transaction, which is submitted to the pool.

```
POST /v1/faucet
```

Formats: `json`, `data`, `text`.

The body is the payee address as text (base58 or bech32/bech32m, of the
`[prefix]` settings), not `application/octet-stream`. Over a websocket
the frame is the path and query, a newline, then the address.

```
$ curl -H "Content-Type: text/plain" --data "tb1q..." "http://localhost:8180/v1/faucet?format=text"
```

The response is as for a transaction hash: `data` is its 32 bytes in
internal order, and `text` their hex. An empty, undecodable or other
network's address, a silent payment address, or the faucet's own
address is refused with 400. A refused claim is answered with its reason
as `text/plain`:

| Status | Body | Reason |
| ------ | ---- | ------ |
| 429 | `faucet_cooldown` | The client or payee claimed within `faucet_cooldown_minutes` |
| 429 | `faucet_exhausted` | The claim would exceed `faucet_daily_limit` |
| 503 | `faucet_unfunded` | Too few mature funds to pay the claim and its fee |
| 503 | `pooling disabled` | The transaction pool is not yet open |
