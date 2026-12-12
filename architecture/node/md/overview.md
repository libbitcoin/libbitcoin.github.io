# 00 — Architectural Overview

> **Purpose.** This document is the top-down map of the node and the entry
> point for the deeper subsystem docs. It also serves a formal-verification
> effort, which needs explicit state machines, invariants, and concurrency
> boundaries.
>
> All non-trivial claims are anchored with `path/to/file.ext:line` citations
> into the C++ so they can be re-derived if the source drifts. Citations are
> against libbitcoin-node master at `79eeac6a`.

---

## 1. Layer stack

libbitcoin is a stack of cooperating libraries. The node sits at the top and
composes the lower layers; it adds no new I/O primitives — only the chain
state machine, the transaction pool, and the orchestration of validation
across many threads.

```mermaid
flowchart BT
    sys["libbitcoin-system\n(consensus primitives, hashing, script, chain types)"]
    db["libbitcoin-database\n(memory-mapped store, query API, batch tables)"]
    net["libbitcoin-network\n(P2P channels, sessions, strands)"]
    node["libbitcoin-node\n(chasers + node-level protocols)"]
    server["libbitcoin-server\n(executable; not in this repo)"]

    sys --> db
    sys --> net
    db --> node
    net --> node
    node --> server
```

The node owns no executable. Embedders construct one `full_node`
(`include/bitcoin/node/full_node.hpp:31`) against an externally-owned
`query&` (the database handle) and a `configuration&`, then call
`start() → run() → close()`.

---

## 2. Top-level object graph

```mermaid
classDiagram
    class full_node {
        +start(handler)
        +run(handler)
        +close()
        +organize(header, h) / organize(header, milestone, h)
        +organize_compact(header, h)
        +prioritize(hash, h)
        +get_minimum_work(h)
        +submit(txs, test, h) / submit_compact(txs, links, link, h)
        +build_template(h) / get_template(h)
        +get_hashes / put_hashes
        +notify(ec, value) / notify_one(key, ec, value)
        +subscribe_chase / unsubscribe_chase
        +suspend / resume / fault
        +prune / snapshot / reload
        +estimate(target, mode, h)
        +performance(key, speed, h)
        -query_ query&
        -chaser_header_, chaser_download_, chaser_validate_,
         chaser_confirm_, chaser_transaction_, chaser_template_,
         chaser_snapshot_, chaser_storage_
        -event_subscriber_ event_subscriber
    }
    class network_net["network::net (base)"]
    class chaser
    class session
    class protocol
    full_node --|> network_net : extends
    full_node *-- chaser : owns 8 instances
    full_node *-- "1" event_subscriber : owns
    network_net <.. session : attaches (manual/inbound/outbound)
    session <.. protocol : creates per-channel
    chaser ..> event_subscriber : pub/sub
    protocol ..> event_subscriber : sub
```

Key facts:

- `full_node` is a `network::net` subclass
  (`include/bitcoin/node/full_node.hpp:31-32`). Networking (peer discovery,
  channels, message framing) is inherited unchanged from
  libbitcoin-network. The node only *adds* chasers and *overrides* session
  attachment to use node-specific sessions.
- `full_node` owns the **eight chasers as direct members**
  (`include/bitcoin/node/full_node.hpp:215-222`). They are constructed in
  order at `full_node` construction (`src/full_node.cpp:43-50`) and live
  exactly as long as the node.
- All chasers share a single `event_subscriber_`
  (`include/bitcoin/node/full_node.hpp:223`) — this is the central event bus.
- The store is **not owned** by `full_node`; only a reference to a `query` is
  held (`src/full_node.cpp:42`). Lifetime is the embedder's responsibility.
- `full_node` is a pure forwarder for the chaser entry points: organize
  variants and `prioritize`/`get_minimum_work` go to `chaser_header_`
  (`src/full_node.cpp:156-183`), `submit`/`submit_compact`,
  `build_template` and `estimate` to `chaser_transaction_` (`:185-201`,
  `:485-489`), `get_template` to `chaser_template_` (`:203-206`), and
  `get_hashes`/`put_hashes` and `performance` to `chaser_download_`
  (`:208-217`, `:491-495`).

---

## 3. Concurrency model

### 3.1 Execution contexts

| Context                     | Scope                                          | Where defined                                              |
| --------------------------- | ---------------------------------------------- | ---------------------------------------------------------- |
| `full_node` strand          | Event-bus mutation; chaser start               | inherited from `network::net`                              |
| Per-chaser strand           | One strand per chaser, on the network pool     | `src/chasers/chaser.cpp:36` (`strand_(node.service()...)`) |
| Validation threadpool       | `chaser_validate` only: own pool + own strand  | `src/chasers/chaser_validate.cpp:39-41`, `:393-401`        |
| Scan threadpool             | `chaser_transaction` only: one thread          | `src/chasers/chaser_transaction.cpp:39`                    |
| Per-channel strand          | One strand per peer channel/protocol           | inherited from `network::channel`                          |

> **Invariant (Concurrency-1).** Every chaser method that mutates chaser state
> must be on that chaser's own strand. The base provides `strand()`,
> `stranded()`, and the `BIND`/`POST` templates to enforce this
> (`include/bitcoin/node/chasers/chaser.hpp:58-70`, `:129-136`).

> **Invariant (Concurrency-2).** All `event_subscriber_` mutation (subscribe,
> notify, notify_one, stop) happens on the `full_node` strand
> (`src/full_node.cpp:222-275`). Calls from chasers/protocols are posted into
> that strand by `full_node::notify` / `notify_one` (`:222-227`, `:236-242`).

### 3.2 Notification flow

```mermaid
sequenceDiagram
    autonumber
    participant ChaserA as Chaser A (its own strand)
    participant Node as full_node (its strand)
    participant Bus as event_subscriber_
    participant ChaserB as Chaser B (its own strand)

    ChaserA->>Node: notify(ec, chases::X{...})
    Note right of Node: posted to full_node strand
    Node->>Bus: do_notify(ec, value)
    Bus-->>ChaserB: handle_chase invoked, POSTs to Chaser B strand
    Bus-->>ChaserA: handle_chase invoked, POSTs to Chaser A strand
```

Implementation: `full_node::notify` posts to `strand()`, then
`do_notify` calls `event_subscriber_.notify(...)`
(`src/full_node.cpp:222-234`). Each subscriber's `handle_chase` runs on
the node strand and immediately `POST`s the real work to its own strand,
so chaser state is only touched stranded.

> **Invariant (Concurrency-3).** A chaser subscription is created via
> `subscribe_chase` from the chaser's `start()`
> (`include/bitcoin/node/chasers/chaser.hpp:106-107`), which runs on the node
> strand (`src/full_node.cpp:73-92`). Protocols subscribe via the async
> variant (`include/bitcoin/node/full_node.hpp:116-118`) which posts to the
> strand and uses a completer.

### 3.3 Why per-chaser strands

Chasers do consensus-critical, often expensive work (script execution,
database writes, snapshotting). Each strand allows the chaser to serialize
its *own* mutations while still running in parallel with the other chasers
(`include/bitcoin/node/chasers/chaser.hpp:30-35`).

This is one of the two main axes of parallelism in the node. The chasers
form a pipeline; each stage runs on its own strand and they communicate
by publishing events. The other axis, equally important, is **per-channel
strands**: every peer connection also runs on its own strand. Peers and
chasers therefore execute concurrently with each other, bounded only by
the shared threadpool size. `chaser_validate` additionally fans block
validation out over its own pool ([doc 04](validation-chaser)).

### 3.4 Lock-free

The node, with the network and system layers beneath it and the server
above it, is lock-free: at every point some thread completes its step,
whatever the scheduling of the others, because no thread ever waits on
another.

- **Strands order work, they do not block threads.** Posting to a busy
  strand queues the handler and returns. The posting thread continues with
  other work; a strand serializes handlers, not threads.
- **Cross-thread state is atomic.** State shared outside a strand is
  `std::atomic`: latches and counters such as `chaser_validate`'s
  `validate_backlog_` and bank flags ([doc 04](validation-chaser)), `chaser_snapshot::trimmed_`
  ([doc 12](periphery-chasers)), `protocol_block_out_70012::superseded_` ([doc 08](block-out-protocols)), and the
  network's suspend flags and channel counts (`network/net.hpp:381-388`).
- **Results cross strands by posting.** A broadcast that gathers a result
  from many channels (diagnostics) has each channel post its row to the
  collector's strand, and the collector reads them after the round
  completes (network `broadcast/diagnostics.hpp`, server
  `protocol_bitcoind::to_collector`, branch `lockfree`).
- **System code waits on no other thread.** A parallel algorithm
  (`std::for_each` under `execution::par`) fans a loop out over the pool
  and joins it, which is the caller's own work. Batch signature capture
  registers each thread's rows once, on first use, as a static initializer
  does (`chain/signatures.cpp`). GPU verification queues
  callers for the device (`crypto/secp256k1/cuda/turns.hpp`), which is
  arbitration of hardware, not of shared state.

> **Invariant (Concurrency-4).** No node, network, server or system code
> waits on another thread for shared state. State is owned by one strand,
> handed between strands by `post`, or held in an atomic.

Store locking ([database 04 §8](../database/storage.html#8-locking)) is internal to
the database and hidden from the network stack.

---

## 4. The event bus

The bus carries a `code` (error) and an `event_value`, which is a
`std::variant` of one payload struct per `chase` enumerator
(`include/bitcoin/node/chase.hpp`). The variant alternative index *is* the
`chase` value (`static_assert(is_chase_ordered(...))`), so an event carries
its own type: `to_chase(value)` recovers the enumerator and
`to_payload<chase::X>(value)` the typed payload. Payload fields are
`height`, `branch_point`, `link` (`header_t` or `transaction_t`),
`channel` (`object_t`), `count` or `sequence` (`count_t`), or nothing.

The enum **is the specification** of inter-chaser coupling. The summary
below is the *source-verified* mapping (issuer/handler columns reflect
actual `notify(... chases::X{...})` and `case chase::X:` sites). For every
site citation and the discrepancy list against the inline `chase.hpp`
comments, see [`01-event-bus`](event-bus).

⚠ marks a divergence from the chase.hpp comment; *dormant* means the
handler exists in source but has no live issuer.

| Event             | Payload           | Issuer(s)                                        | Handler(s)                                                       |
| ----------------- | ----------------- | ------------------------------------------------ | ---------------------------------------------------------------- |
| **Work shuffling**                                                                                                                                           |
| `start`           | —                 | `full_node` (`do_run`)                           | `download`, `validate`, `confirm`                                   |
| `space`           | —                 | `full_node::fault` when `is_full`                | `storage`                                                        |
| `snap`            | `height`          | *dormant — no live issuer* ⚠                     | `snapshot`                                                       |
| `bump`            | `height`          | `header`, `validate` (silent drain) ⚠            | `download`, `validate`, `confirm`                                   |
| `suspend`         | —                 | `full_node::suspend` **+** `header` (disorganize) ⚠ | `observer`                                                    |
| `resume`          | —                 | `full_node::resume`                              | `download`, `validate`, `confirm`                                   |
| `unfull`          | —                 | `storage` (reload from disk full)                | `validate`                                                       |
| `starved`         | `channel`         | `protocol_block_in_31800`                        | `download`                                                          |
| `split`           | `channel`         | `download` (`notify_one`)                           | `protocol_block_in_31800`                                        |
| `stall`           | `channel`         | `download`                                          | `protocol_block_in_31800`                                        |
| `purge`           | `branch_point`    | `download`                                          | `protocol_block_in_31800`                                        |
| `report`          | `sequence`        | *external* (server executor)                     | `protocol_block_in_31800`                                        |
| **Candidate chain**                                                                                                                                          |
| `headers`         | `branch_point`    | `header`                                         | `download`                                                          |
| `download`        | `count`           | `download`                                          | `protocol_block_in_31800`                                        |
| `regressed`       | `branch_point`    | `header`                                         | `download`, `validate`, `confirm`                                   |
| `disorganized`    | `branch_point`    | `header`                                         | `download`, `validate`, `confirm`                                   |
| **Check / Identify**                                                                                                                                         |
| `checked`         | `height`          | `protocol_block_in_31800`, `transaction` (compact fill) | `download`, `validate`                                       |
| `unchecked`       | `link`            | `protocol_block_in_31800`, `transaction`         | `header`                                                         |
| `windowed`        | `height`          | `download`                                          | `validate`                                                       |
| **Accept / Connect**                                                                                                                                         |
| `valid`           | `height`          | `validate`                                       | `download`, `confirm`                                               |
| `unvalid`         | `link`            | `validate`                                       | `header`                                                         |
| **Confirm (block)**                                                                                                                                          |
| `confirmable`     | `link`            | `confirm`                                        | *none*                                                           |
| `unconfirmable`   | `link`            | `confirm`                                        | `header`                                                         |
| **Confirm (chain)**                                                                                                                                          |
| `block`           | `link`            | `confirm` (when confirmed chain current)         | `transaction`, `session_outbound`, `protocol_block_out_106`, `protocol_header_out_70012`, `protocol_transaction_out_70013` ⚠ |
| `block_settled`   | `link`            | `transaction` (after `block` is applied to the pool) | `snapshot`, `template` ⚠                                     |
| `stale`           | —                 | `confirm` (stale timer)                          | `session_outbound`, `protocol_transaction_out_70013` ⚠           |
| `organized`       | `link`            | `confirm`                                        | `transaction`, `template` ⚠                                      |
| `reorganized`     | `link`            | `confirm`                                        | `transaction`, `template` ⚠                                      |
| **Mining**                                                                                                                                                   |
| `transaction`     | `link`            | `transaction`                                    | (libbitcoin-server clients, external)                            |
| `relay`           | `link`, `slots`   | `transaction` (tx newly clearing a slot's relay rate) | `protocol_transaction_out_106`                              |
| `template_`       | `height`          | `template` (each template replacement)           | (libbitcoin-server mining and native protocols, external)        |
| **Stop**                                                                                                                                                     |
| `stop`            | —                 | `full_node` (`do_close`, `unsubscribe_chase`)    | all (chasers + subscribing protocols)                            |

> **Note for the spec.** Treat this table as the **interface boundary**
> between chasers. A formal model can represent each chaser as a process
> with a single inbox typed `(code, event_value)`; the C++ implementation
> just happens to use strands (`network::io::strand`).

There is also a parallel, lower-volume `events` enum
(`include/bitcoin/node/events.hpp:28-71`) — these are *reporting* events
(metrics: archived/validated/confirmed/organized counts, batch and filter
timespans), surfaced via `reporter::fire` and `network::net::span<...>`.
They are **not** part of the inter-chaser protocol; they exist only for
telemetry and should not be modelled in the spec.

---

## 5. Chaser pipeline (logical view)

The eight chasers form a directed pipeline. The diagram below is a
*conceptual* sketch; the **authoritative, source-verified** issuer/handler
graph is in [`01-event-bus §3`](event-bus#3-verified-issuer--handler-diagram).

```mermaid
flowchart LR
    subgraph Ingress["Ingress (peer messages)"]
        H_in["protocol_header_in_*"]
        B_in["protocol_block_in_31800"]
        T_in["protocol_transaction_in_*"]
    end

    subgraph Pipeline["Block pipeline"]
        H[chaser_header]
        Chk[chaser_download]
        Val[chaser_validate]
        Cnf[chaser_confirm]
    end

    subgraph Pool["Transaction pool"]
        Tx[chaser_transaction]
        Tpl[chaser_template]
    end

    subgraph Store["Store maintenance"]
        Snp[chaser_snapshot]
        Stg[chaser_storage]
    end

    H_in -- "organize" --> H
    H -- "headers, bump, regressed, disorganized" --> Chk
    Chk -- "download" --> B_in
    B_in -- "checked / unchecked" --> Chk
    Chk -- "windowed" --> Val
    B_in -- "checked" --> Val
    Val -- "valid / unvalid" --> Cnf
    Cnf -- "unconfirmable" --> H
    Cnf -- "block, organized / reorganized" --> Tx
    Cnf -- "organized / reorganized" --> Tpl
    T_in -- "submit" --> Tx
    H_in -- "submit_compact" --> Tx
    Tx -- "checked / unchecked (compact fill)" --> Chk
    Tx -- "block_settled" --> Tpl
    Tpl -- "build_template" --> Tx
    Tx -- "block_settled" --> Snp
    Stg -- "unfull" --> Val
```

Synchronization is **headers-first only**. Headers are synced by the
header protocols, which validate and prove each peer's branch before
archiving it ([doc 07](header-protocols)); the header chaser organizes proven headers into
the candidate chain ([doc 02](header-chaser)); `chaser_download` partitions unassociated
candidates into download windows ([doc 03](download-chaser)); blocks are identified and
archived by `protocol_block_in_31800` ([doc 06](sessions-and-protocols)) or filled from the pool by
compact blocks (docs [07](header-protocols), [11](transaction-chaser)); `chaser_validate` validates ([doc 04](validation-chaser)) and
`chaser_confirm` confirms ([doc 05](confirmation-chaser)). The blocks-first mode and its
`chaser_block` organizer were removed in September 2026.

---

## 6. Lifecycle

### 6.1 Construction → start → run → close

```mermaid
sequenceDiagram
    autonumber
    actor Embedder
    participant FN as full_node
    participant Net as network::net (base)
    participant CH as 8 chasers
    participant Bus as event_subscriber_

    Embedder->>FN: full_node(query, config, log)
    FN->>CH: construct in order (header, download, validate, confirm,\ntransaction, template, snapshot, storage)
    Embedder->>FN: start(handler)
    FN->>Net: net::start (posts to strand)
    Net->>FN: do_start [stranded]
    FN->>CH: chaser_X.start() in the same order
    Note over FN,CH: any chaser->start() failure aborts startup
    FN->>Net: net::do_start (seed + manual peer service)
    Net-->>Embedder: handler(success)
    Embedder->>FN: run(handler)
    FN->>FN: do_notify(chases::start)
    FN->>Net: net::do_run (inbound + outbound services)
    Net-->>Embedder: handler(success)
    Note over FN: node is live
    Embedder->>FN: close()
    FN->>Net: net::close → do_close
    FN->>CH: stopping(service_stopped) (non-blocking)
    FN->>Bus: stop(service_stopped, chases::stop)
    FN->>CH: stop()  (blocking, joins threadpools)
```

Citations:
`src/full_node.cpp:61-71` (`start`),
`src/full_node.cpp:73-92` (`do_start`),
`src/full_node.cpp:94-116` (`run` / `do_run`),
`src/full_node.cpp:118-151` (`close` / `do_close`).

> **Invariant (Lifecycle-1).** The store must be initialised before `start`:
> `full_node::start` short-circuits with `error::store_uninitialized` if
> `query_.is_initialized()` is false (`src/full_node.cpp:63-67`).

> **Invariant (Lifecycle-2).** `do_close` initiates non-blocking
> `stopping(...)` on every chaser first, then `event_subscriber_.stop(...)`,
> then `net::do_close`; `close()` then blocks on per-chaser `stop()`, which
> joins the validation and scan threadpools. Order matters: chasers must
> observe stop before the bus is torn down (`src/full_node.cpp:118-151`).

### 6.2 Suspend / resume / fault

`suspend(ec)` calls `net::suspend` and emits `chases::suspend` with
`error::suspended_channel` (`src/full_node.cpp:306-311`). `resume()`
**refuses** when the store is full or faulted, otherwise calls
`net::resume` and then emits `chases::resume` (`:285-303`).

`fault(ec)` is the unified "something terminal happened" entry; it
dispatches by store state — `is_full` → `chases::space`; `is_fault` → log
the unrecoverable store fault; otherwise log a resumable node fault — and
always calls `suspend(ec)` (`:313-335`).

`prune` / `snapshot` / `reload` (`:338-402`) share a pattern: suspend the
network, run the store operation, leave the network suspended (caller
resumes on success). Each emits a metrics event (`events::prune_msecs`,
`events::snapshot_secs`, `events::reload_msecs`). `reload` returns
immediately when the store is not full (`:382-383`).

> **Invariant (Store-1).** During a store maintenance operation, all peer
> connections are suspended; the caller is responsible for `resume()` after
> success. A `wait_lock` event during the op causes a *renewed* `suspend`
> (`src/full_node.cpp:348-349`, `:369-370`, `:394-395`) — racy connections
> that missed the first suspend are caught here.

### 6.3 Currency

Four predicates on `full_node` gate most behaviour (`src/full_node.cpp:437-475`):

| Predicate                    | Meaning                                                                                  |
| ---------------------------- | ---------------------------------------------------------------------------------------- |
| `is_current_time(ts)`        | `ts` is within `node.currency_window_minutes` of now; a zero window is always current   |
| `is_current_chain(confirmed)`| the candidate (`false`) or confirmed (`true`) top timestamp is current                   |
| `is_current_header(link)`    | the header's stored timestamp is current                                                 |
| `is_recent()`                | confirmed top reached `node.maximum_height`, *or* the confirmed chain is current         |

"Recent" is weaker than "current": a node deliberately limited to a fixed
height can activate inbound service and block serving at that ceiling.

---

## 7. Network layer at a glance

`full_node` overrides three session-attachment hooks
(`src/full_node.cpp:500-513`):

- `attach_manual_session` → `node::session_manual`
- `attach_inbound_session` → `node::session_inbound`
- `attach_outbound_session` → `node::session_outbound`

Each `node::session_*` adds a `node::session` mixin
(`include/bitcoin/node/sessions/session.hpp`) which forwards to
`full_node` (organize, submit, get/put_hashes, notify, subscribe,
estimate, performance). The mixin's job is to give every protocol
instance on every channel a reference to the node's event bus and
organizers. `session_outbound` additionally subscribes to the bus to
reduce outbound connections while recent ([doc 06 §1.4](sessions-and-protocols#14-outbound-connection-reduction)).

Protocols are versioned by Bitcoin P2P protocol number:

| Family    | Versions                               | Direction |
| --------- | -------------------------------------- | --------- |
| header    | 31800, 70012 (BIP130), 70014 (BIP152)  | in        |
| header    | 31800, 70012, 70014                    | out       |
| block     | 31800                                  | in        |
| block     | 106, 70001 (BIP37 `not_found`), 70012, 70014 | out |
| tx        | 106, 70001, 70013 (BIP133), 70016 (BIP339) | in    |
| tx        | 106, 60002 (BIP35), 70001, 70013, 70016 | out      |
| filter    | 70015 (BIP157/158)                     | out       |
| meta      | observer, peer, performer              | —         |

Each protocol class lives in `include/bitcoin/node/protocols/` and is
implemented in `src/protocols/`. `protocol_block_in_31800` is the central
performance-sensitive class — it's the only protocol referenced from many
`chase` event handlers (download, starved, split, stall, purge, report,
checked, unchecked). See [`06` §5](sessions-and-protocols#5-protocol_block_in_31800--the-block-download-protocol).

---

## 8. Memory model

`block_arena` / `block_memory` (`include/bitcoin/node/block_arena.hpp`,
`block_memory.hpp`, `src/block_arena.cpp`) implement an arena allocator
for block-shaped objects. In the current source the arena is **not wired
into channel construction**: `session_peer::create_channel` passes no
memory controller (`include/bitcoin/node/impl/sessions/session_peer.ipp:42-52`)
and `full_node` holds no `block_memory` member. Blocks received by
`protocol_block_in_31800` are `chain::view::block` instances over the wire
buffer, identified and written to the store without materializing the
full block object (`src/protocols/protocol_block_in_31800.cpp:263-365`).

> **Implementation note.** A formal model can abstract block contents as
> immutable values; the allocator is below the spec layer.

---

## 9. Failure model

Errors flow as `std::error_code` values. The node-specific category is
defined in `include/bitcoin/node/error.hpp`. Categories:

- **store**: `store_uninitialized`, `store_reload`, `store_trim`, `store_snapshot`
- **network**: `slow_channel`, `stalled_channel`, `exhausted_channel`,
  `sacrificed_channel`, `suspended_channel`, `suspended_service`
- **blockchain**: `orphan_block`, `orphan_header`, `duplicate_block`,
  `duplicate_header`, `unexpected_header`
- **transaction pool**: `pooling_disabled`, `insufficient_fee`,
  `empty_package`, `duplicate_transaction`
- **fee estimation**: `estimate_disabled`, `estimate_premature`, `estimate_false`
  (returned by `chaser_transaction::estimate`, [doc 11 §6.2](transaction-chaser#62-fee-estimation))
- **faults (terminal)**: `protocol1-2`, `header1`, `organize1-17`,
  `validate1-12`, `confirm1-12`, `transaction1-11`, `batch1-8`
- **configuration**: `silent_unwitnessed`, `silent_pruned`, `filter_pruned`,
  `filter_unindexed`, `excessive_cutoff`, `signet_unwitnessed`
  (returned by `configuration::initialize`, `src/configuration.cpp:38-69`)

> **Note for the spec.** The numbered codes are *terminal* error markers
> (`error.hpp` — *"faults (terminal, code error and store corruption
> assumed)"*). Each represents an internal invariant violation. Each
> numbered code corresponds to a specific site in the relevant chaser;
> the per-chaser docs map every one.

---

## 10. Settings

The `[node]` settings (`include/bitcoin/node/settings.hpp:60-83`) that
the architecture docs refer to:

| Setting                    | Used by                                                            |
| -------------------------- | ------------------------------------------------------------------ |
| `threads`, `thread_priority` | validation threadpool ([04](validation-chaser)), scan threadpool priority ([11](transaction-chaser))        |
| `delay_inbound`            | inbound gate and `blocks_out` ([06](sessions-and-protocols))                                 |
| `provide_blocks` / `require_blocks` | `node_network` service bit; attach tree ([06](sessions-and-protocols))              |
| `provide_witness` / `require_witness` | witness service bits; block/tx serving and requests ([06](sessions-and-protocols), [08](block-out-protocols), [10](transaction-protocols)) |
| `provide_filters`          | `node_client_filters`; attaches filter serving ([09](filter-out-protocol))                |
| `provide_privacy`          | `node_encrypted_transport` service bit; BIP324 on peer sockets ([06](sessions-and-protocols)) |
| `limited_blocks`           | pruned node: bypassed blocks stored without input scripts ([06](sessions-and-protocols), [08](block-out-protocols)) |
| `use_gpu`, `cpu_batch_verify`, `cpu_batch_silent`, `batch_verify`, `batch_silent` | batching ([04](validation-chaser)) |
| `allowed_deviation`        | slow-peer detection ([03](download-chaser))                                           |
| `current_connections`      | outbound reduction when recent ([06](sessions-and-protocols))                                |
| `maximum_height`           | stop height for check and validate ([03](download-chaser), [04](validation-chaser)); `is_recent`           |
| `maximum_concurrency`      | download window and validation backlog ([03](download-chaser), [04](validation-chaser))                    |
| `silent_start_height`      | silent payment indexing start ([04](validation-chaser), [11](transaction-chaser))                             |
| `sample_period_seconds`    | performance timer ([06](sessions-and-protocols))                                             |
| `compact_timeout_seconds`, `compact_missing_percent` | compact block fill ([03](download-chaser), [07](header-protocols))              |
| `currency_window_minutes`  | all currency predicates (§6.3); header tree window ([02](header-chaser)); stale timer ([05](confirmation-chaser)) |

The `[pool]` settings are split between the node and the store. The member
`pool` of the node settings (`settings::transaction_pool`) holds those of
`chaser_transaction` ([11](transaction-chaser)), and the database settings
hold those of the pool queries:

| Setting                    | Default    | Used by                                                            |
| -------------------------- | ---------- | ------------------------------------------------------------------ |
| `minimum_fee_rate`         | 0.000001   | BTC per virtual kilobyte, ceilinged to satoshis (`minimum_fee_rate_()`): package rate and coverage at admission ([11 §3](transaction-chaser)); fee filter sent to peers while current ([10](transaction-protocols)); floor of every fee estimate ([11 §6.2](transaction-chaser#62-fee-estimation)) |
| `estimate_cache_seconds`   | 7          | time that fee estimates share one projection of the pool |
| `estimate_room`            | 1000       | virtual bytes of block room below a fee estimate's rate |
| `thread_priority`          | true       | high processing priority of the pool thread |
| `cutoff_rate` (database)   | 0          | fee rate charged for block space in choosing among conflicting txs; may not exceed `minimum_fee_rate` (`excessive_cutoff`) |
| `maximum_outcomes` (database) | 1024    | most outcomes evaluated for one conflict component, in coverage, templates and projections; a larger component is `pool_limit` at admission |
| `bytes_per_sigop` (database) | 20       | virtual bytes charged per signature operation: a tx's chargeable size is the greater of its virtual size and its sigops times this |
| `compactor_ratio` (database) | 10       | percentage of pool rows a compaction would drop that triggers it |

The `[mine]` settings are the member `mining` of the node settings
(`settings::mining`), except `maximum_chunk_depth`, a database setting:

| Setting                    | Default    | Used by                                                            |
| -------------------------- | ---------- | ------------------------------------------------------------------ |
| `coinbase_weight`          | 2000       | weight reserved for the coinbase in the block budget of templates, projections and coverage (`block_limit()`) |
| `coinbase_sigops`          | 400        | signature operations reserved for the coinbase in the same budget |
| `maximum_chunk_depth`      | 25         | most levels of untaken ancestors a chunk may include when txs are taken into a template or projected block |
| `template_interval_seconds` | 30        | time between template replacements (`chaser_template`) |
| `template_fee_increase`    | 0          | satoshis of fees a replacement template must exceed |
| `maximum_shares`           | 1000000    | shares retained by rig compaction |
| `compactor_blocks`         | 128        | organized blocks between rig compactions |

---

## 11. Subsystem documents

- [01 — Event bus](event-bus): every `chase` event with its verified issuer and handler sites.
- [02 — Header chaser](header-chaser): header organization, tree pruning and disorganization.
- [03 — Download chaser](download-chaser): block download orchestration and the download window.
- [04 — Validation chaser](validation-chaser): consensus validation and batched verification.
- [05 — Confirmation chaser](confirmation-chaser): order-based consensus checks and the confirmed chain.
- [06 — Sessions and protocols](sessions-and-protocols): sessions, the protocol attach tree and `protocol_block_in_31800`.
- [07 — Header protocols](header-protocols): header sync and compact blocks.
- [08 — Block out protocols](block-out-protocols): serving blocks to peers.
- [09 — Filter out protocol](filter-out-protocol): BIP157/158 client filters.
- [10 — Transaction protocols](transaction-protocols): transaction relay in and out.
- [11 — Transaction chaser](transaction-chaser): the transaction pool, compact block fill, templates and fee estimation.
- [12 — Periphery chasers](periphery-chasers): snapshot, storage and template.

---

## Appendix A — Glossary

- **Chaser**: a long-running strand-confined state machine that owns one
  responsibility in the blockchain pipeline (header organization,
  validation, the transaction pool, etc.).
- **Organize**: the act of attaching a header to the candidate chain.
- **Candidate chain**: the chain of headers the node *prefers* but
  has not yet fully confirmed.
- **Confirmed chain**: the chain of blocks that have passed all consensus
  checks and been committed.
- **Proven header**: a header whose branch the header protocol has
  validated end to end to a checkpoint or to a current top at minimum
  work; organized without re-validation.
- **Milestone / checkpoint**: configured `(hash, height)` pairs. A
  checkpoint fixes the chain; a milestone only permits validation bypass
  of blocks at or under it when it is on the candidate branch.
- **Bypass**: a block under the top checkpoint or the active milestone;
  identified and archived but not script-validated.
- **Strand**: a `network::io::strand`, which serializes execution of posted
  callbacks; the node uses one per chaser and one per channel.
- **Event bus**: `event_subscriber_` on `full_node`; carries typed
  `chases::*` payloads between chasers and protocols.
- **Window**: the download window of `chaser_download` (`maximum_concurrency`
  blocks above the position); `chase::windowed` marks its completion.
- **Bank**: one of two store-side batch tables (signatures, silent
  payments); commits fill one bank while the other drains.
