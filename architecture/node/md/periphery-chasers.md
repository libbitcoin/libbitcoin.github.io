# 12 — Periphery Chasers

> Companion to the core-pipeline chaser docs
> [`02`](header-chaser)–[`05`](confirmation-chaser) and
> [`11`](transaction-chaser).
>
> The three chasers covered here are operationally peripheral to consensus.
>
> | Chaser              | Role                                        | Current state                     | Bus events                                                |
> | ------------------- | ------------------------------------------- | --------------------------------- | --------------------------------------------------------- |
> | `chaser_snapshot`   | One-shot trim on first settled block, explicit snapshot | Live (snapshot trigger dormant) | Consumes `block_settled`, `snap`; emits none |
> | `chaser_storage`    | Disk-space recovery + reload after full      | Fully live                         | Consumes `space`; emits `unfull`                           |
> | `chaser_template`   | Holds the next block's template, built on demand; hosts the mining pool | Fully live (templates while the pool is open) | Consumes `organized`, `reorganized`, `block_settled`; emits `template_` |
>
> Fee estimation is a `chaser_transaction` function over the pool
> projection, not a chaser of its own (§4).

| File                                          | Lines |
| --------------------------------------------- | ----- |
| `src/chasers/chaser_snapshot.cpp`             | 289   |
| `src/chasers/chaser_storage.cpp`              | 189   |
| `src/chasers/chaser_template.cpp`             | 908   |
| `include/bitcoin/node/chasers/chaser_template.hpp` | 186   |

All three inherit from the base `chaser`, run on their own strand on the
network pool, and subscribe to the bus in `start()`.

---

## 1. `chaser_snapshot`

### 1.1 Role

Two triggers:

- **One-shot trim on settle**: when the pool first settles a current
  block (`chase::block_settled`), trim the store's cache tables (the
  prevout cache) once if the store is coalesced; latched by `trimmed_`
  (`chaser_snapshot.cpp:115-121`, `:140-179`).
- **Explicit snapshot**: on `chase::snap(height)`, take a full store
  snapshot. *No issuer of `chase::snap` exists in this repo* — dormant
  (doc 01 §2.1).

`start()` only subscribes to the bus (`:53-70`); it performs no store
operation. The chaser emits no bus events.

### 1.2 State

```cpp
// chaser_snapshot.hpp:70
std::atomic_bool trimmed_{};   // one-shot latch for trim
```

The periodic-snapshot thresholds (`snapshot_bytes/valid/confirm`) remain
commented out in source and settings.

> **Invariant (Snapshot-State-1).** `trimmed_` is set at most once per
> process lifetime, by the first successful settle-time trim. After it
> is set, `chase::block_settled` events are dropped at the handler
> (`:117-118`).

### 1.3 Live event handlers

```cpp
// :75-135 handle_chase (ignored while suspended, :82-83)
case chase::block_settled: if (!trimmed_) POST(do_trim);
case chase::snap:          POST(do_snap, height);
```

#### `do_trim()` — `:140-179`

Returns silently if already trimmed, closed, or not coalesced. Calls the
base `chaser::trim` (a wrapper around `full_node::trim`,
`src/full_node.cpp:520-538`), which suspends the network with
`error::store_trim`, runs `query.trim`, fires `trim_msecs`, and leaves
the network suspended. On success: latch `trimmed_`, and `resume()` if
the chaser was running before and the store is not full. On a
`not_coalesced` failure (following a suspend) it resumes if it was
running, and the trim is retried on the next settled block; any other
failure is logged and leaves the network suspended.

> **Invariant (Snapshot-Trim-1).** `trimmed_` is latched *before*
> `resume()`, because the resumption is observable.

> **Invariant (Snapshot-Trim-2).** Trim is gated on
> `archive().is_coalesced()`. If the store isn't ready, the handler
> returns silently; the next `chase::block_settled` re-triggers it.

#### `do_snap(height)` — `:181-189`

Calls `take_snapshot(height)` (`:225-265`), which calls the base
`chaser::snapshot(handler)`: same suspend/resume dance as trim.
Currently unreachable — no `chase::snap` issuer in source.

### 1.4 Coupling

```mermaid
flowchart LR
    TX[chaser_transaction] -- "chase::block_settled (link)\nonly when current" --> SNP[chaser_snapshot]
    DEAD[(no issuer)] -. "chase::snap (height)" .-> SNP
    SNP -- "calls archive().trim,\narchive().snapshot,\nresume()" --> NODE[full_node]
```

`chase::block_settled` follows `chase::block`, which `chaser_confirm`
issues only when the confirmed chain is current
(`chaser_transaction.cpp:152-155`, `:213-220`).

---

## 2. `chaser_storage`

### 2.1 Role

When the node faults with a **full disk** (`chase::space`), monitor free
space on the store volume and **reload + resume** once space becomes
available. It owns a one-second `network::deadline` on its own strand
(`chaser_storage.cpp:51`).

### 2.2 Lifecycle and events

```cpp
// :48-55 start: create timer; subscribe
// :57-71 stopping: stop and reset the timer on the strand
// :76-99 handle_chase: chase::space → POST(do_space); stop → false
```

### 2.3 The polling loop

```mermaid
stateDiagram-v2
    [*] --> IDLE: start()
    IDLE --> POLLING: chase∷space → do_space → handle_timer(success)
    POLLING --> IDLE: store faulted or space condition clear → cancel
    POLLING --> POLLING: timer fires, !have_capacity → restart timer
    POLLING --> RELOAD: timer fires, have_capacity()
    RELOAD --> POLLING: reload_locked (accessors in flight) → restart timer
    RELOAD --> IDLE: reload ok → notify unfull, resume()
    RELOAD --> IDLE: other reload error → log, stop monitoring
    POLLING --> [*]: stop
    IDLE --> [*]: stop
```

```cpp
// :116-141 handle_timer
if (archive().is_fault() || !to_bool(archive().get_space())) return;   // monitor the space condition, not suspension
if (!have_capacity()) { disk_timer_->start(...); return; }
do_reload();

// :143-174 do_reload
ec = reload(...);
if (ec == database::error::reload_locked) { disk_timer_->start(...); return; }   // in-flight accessors: wait
if (ec) { LOGF(...); return; }
notify(error::success, chases::unfull{});   // before resume, so validate latches recovery
resume();
```

> **Invariant (Storage-Loop-1).** The polling loop exits exactly when:
> the store is faulted, the space condition has cleared (`get_space()`
> is zero), or a reload succeeded. Suspension state is not consulted,
> because other suspensions start and stop independently.

> **Invariant (Storage-Reload-1).** `archive().reload(handler)` is
> called only after `file::space` reports at least `get_space()` bytes
> free. A locked reload (accessors still holding the map) is a wait, not
> a failure; any other reload error ends monitoring.

> **Invariant (Storage-Unfull-1).** `chase::unfull` precedes
> `chase::resume` (emitted inside `resume()`), so `chaser_validate` can
> latch recovery before the suspension gate lifts and reset its position
> once its backlog clears (doc 04 §6.2).

### 2.4 Coupling

```mermaid
flowchart LR
    FN["full_node::fault<br/>(when query.is_full)"] -- "chase::space" --> STG[chaser_storage]
    STG -- "chase::unfull" --> VAL[chaser_validate]
    STG -- "archive().reload\nresume()" --> NODE[full_node]
    STG -- "file::space(store_)" --> FS[(filesystem)]
```

---

## 3. `chaser_template`

### 3.1 Role

Two roles on one strand (`chaser_template.hpp:33-38`):

- **Template**: holds the **block template** of the next block
  (`block_template`, `types/block_template.hpp:29-61`): the previous
  block's hash and link, the context, a sequence, the fees, the tx links
  less the coinbase (parents first), the coinbase's witness commitment
  and merkle branch, and, when detailed, the ids, totals and parent
  positions of the txs. Templates are built on demand on the
  `chaser_transaction` strand (`build_template`, doc 11 §6.1), because
  the pool context and the projection are owned there; this chaser
  sequences the builds, decides replacement and holds the result.
- **Mining pool**: implements `mining_pool`
  (`types/mining_pool.hpp:32`), writing the rigs, workers and shares of
  connected miners to the store's rig tables, organizing the blocks they
  find, and compacting the rig tables.

`start()` (`:48-58`) creates the interval timer and clears the rig,
worker and share tables (`archive().rig.clear()`); a failed clear fails
start with `database::error::integrity`. `stopping` (`:60-76`) stops the
timer and answers waiting template requests with `service_stopped`.

### 3.2 State

```cpp
// chaser_template.hpp:162-180
std::atomic<uint64_t> generation_{};       // sequence of the template held (thread safe)

// strand-protected
block_template::cptr held_{};              // template held
std::vector<block_template_handler> waiting_{};   // requests awaiting a build
network::deadline::ptr timer_{};           // interval timer
uint64_t built_{};                         // pool generation of the held build
size_t moves_{};                           // chain moves seen
size_t moved_{};                           // moves_ as of the held build
size_t demand_{};                          // interval demands counted
bool building_{};                          // a build is in flight on the transaction strand
bool detailed_{};                          // detail requested
std::chrono::steady_clock::time_point requested_{};   // time of the last detailed request
std::set<database::rig_id> active_{};      // registered rigs
database::rig_id rigs_{};                  // next rig id
database::worker_id workers_{};            // next worker id
size_t organized_{};                       // organized blocks, paces compaction
tally tally_{};                            // pool totals
```

Rig and worker ids count from zero at each start, as the tables are
cleared at start.

### 3.3 Events

```cpp
// :81-115 handle_chase
case chase::organized:     POST(do_moved, false); POST(do_compact);
case chase::reorganized:   POST(do_moved, false);
case chase::block_settled: POST(do_moved, true);
case chase::stop:          return false;

// :119-128 do_moved
++moves_;
if (settled && is_nonzero(demand_)) build();
```

`organized` and `reorganized` advance `moves_`, so the held template is
no longer of the top. `block_settled` is issued by `chaser_transaction`
on `chase::block`, after the organized block has been applied to the
pool (`chaser_transaction.cpp:213-220`); it builds the template of the
new top if any interval demand is counted, and otherwise the next
request builds it. `organized` also paces rig compaction (§3.5).

### 3.4 Requests, builds and replacement

`get_template(detailed, handler)` (`:167-174`,
`full_node::get_template`) posts `do_get_template` (`:177-203`). A
detailed request sets `detailed_` and stamps `requested_`. The held
template answers the request when it is of the current chain position
(`moved_ == moves_`) and pool (`built_ == pool_generation()`), and is
detailed if detail is requested; a detailed template serves either kind.
Otherwise the handler joins `waiting_` and `build()` is called.

```cpp
// :753-765 build
if (building_) return;
detailed_ = detailed_ && (now - requested_ < template_detail_seconds);   // 120 s, types/constants.hpp:44
building_ = true;
request_template(detailed_, BIND(handle_build, ..., pool_generation(), moves_, detailed_));   // chaser::request_template → full_node::build_template → chaser_transaction
```

`handle_build` (`:768-775`) posts the result to this strand; `do_build`
(`:779-817`) clears `building_`, then:

- answers waiting requests with `service_stopped` when closed;
- drops `held_` and answers with the code when it is `service_stopped`
  or `pooling_disabled` (the pool is closed because relay is disabled or
  the confirmed chain is not current);
- faults on any other code (a store read failure);
- builds again, leaving the requests waiting, when the chain moved during
  the build or detail is requested of a build without it;
- otherwise records `built_`, calls `replace`, records `moved_`, and
  answers every waiting request with `held_` (`complete`, `:858-864`).

```cpp
// :821-855 replace
current = held_ && (moved_ == moves_) && (held_->previous == previous) && (held_->detailed || !detailed);
if (current && floored_subtract(built.fees, held_->fees) <= mine.template_fee_increase) return;
held_ = { previous, to_header(previous), context, sequence = generation_ + 1, built.fees, built.links,
          double_hash(witness root, null_hash), merkle_branch(zero, leaves), detailed, txs };
generation_ = sequence;
fire(events::template_issued, built.links.size());
notify(error::success, chases::template_{ context.height });
```

A held template of the current chain position is kept unless the build
adds detail or its fees exceed the held fees by more than
`mine.template_fee_increase` (default 0, `settings.cpp:63`). A rebuild
over a changed pool may therefore answer its requests with the
unchanged held template. `template_generation()` (`:162-165`) reads the
held sequence off the strand; zero means no template yet.

`demand_template(bool)` (`:205-226`, `full_node::demand_template`)
counts demands for interval replacement; the first starts the timer and
the last stops it. The timer (`:870-903`) fires every
`mine.template_interval_seconds` (default 30, `settings.cpp:62`; zero
disables it) and, while demand is counted, builds if the chain or the
pool has moved since the held build. libbitcoin-server counts demand for
each stratum v1, v2 and sl channel with jobs started
(`channel_mining::start_jobs`), each `getblocktemplate` long poll, and
each native template subscription.

> **Invariant (Template-Coalesce-1).** At most one build is in flight
> (`building_`). Requests that arrive during a build wait on it and are
> answered together on its completion, unless the chain moved during the
> build or it lacks requested detail, in which case exactly one more
> build starts and they wait on that.

> **Invariant (Template-Replace-1).** `chase::template_` is notified and
> `template_issued` fired exactly once per replacement, with a sequence
> one above the last. A build that does not replace the held template
> emits nothing.

### 3.5 Mining pool

`full_node` forwards the `mining_pool` interface to this chaser
(`src/full_node.cpp:290-331`). Each call posts to the strand; a call
with a handler is answered `service_stopped` when closed.

| Method            | Lines       | Effect                                                                                       |
| ----------------- | ----------- | -------------------------------------------------------------------------------------------- |
| `register_rig`    | `:268-361`  | writes the rig, its first worker and the share together (`rig.set_rig`); `oversubscribed` when rig ids are exhausted; fires `rig_registered` |
| `register_worker` | `:363-423`  | writes the worker and the share together (`rig.set_worker`)                                  |
| `credit_share`    | `:425-526`  | writes the share to its worker (`rig.set_share`); the handler overload reports the submission |
| `reject_share`    | `:528-558`  | counts a rejection against the rig (`rig.set_rejected`); fires `share_rejected`              |
| `deregister_rigs` | `:560-591`  | marks each rig inactive (`rig.set_inactive`); fires `rig_deregistered` per rig               |
| `get_tally`       | `:593-618`  | returns the pool totals with the count of active rigs                                        |

Every written share passes `set_accepted` (`:713-747`), which adds to
the tally (shares accepted, the work of the share's target, blocks
found) and fires `block_found` for a share of a found block, otherwise
`share_accepted`; event payloads are read only when subscribed. A share
row (`to_row`, `:245-266`) references the found block's header,
otherwise the header its job builds on, with outcome bits for a block, a
miner-built coinbase and a pool-paid coinbase. A failed store write
faults with `database::error::integrity`.

#### Found blocks

A share carrying a solution is submitted before it is written (`submit`,
`:650-666`), as one of two kinds:

- **Pool-built** (the solution carries no block): the block is the held
  template under the miner's header and coinbase (`to_block`,
  `:622-646`), its txs read from the store. It is organized via
  `organize_submitted` as a milestone (`full_node::organize_submitted` →
  `chaser_header::organize_submitted`, `chaser_header.cpp:125-134`): valid
  by construction. Its header is archived with the `milestoned` state
  (`archive_header` → libbitcoin-database `set_code`,
  `chain_writer.ipp:338-339`), a bypass state (`block_state.hpp:62`), so
  validation skips its consensus checks (`is_bypass`,
  `chaser_validate.cpp:242`; `validate_block` bypass branch,
  `chaser_validate_parallel.cpp:83-90`) and confirmation skips
  `confirm_block` (`chaser_confirm.cpp:278-286`). A missing tx, an invalid
  assembly, or an organize error other than `service_stopped` faults
  (`do_submit`, `:678-709`).
- **Miner-supplied** (libbitcoin-server `submitblock`,
  `protocol_bitcoind_mining::organize_block`): organized via
  `organize_submitted` as a non-milestone, so validated as any block. An
  organize error is returned to the caller and the share is not written.

An organized block's share references the archived header
(`to_header`). A header short of minimum work is not archived, so its
share is written as a share of its job, not a block.

#### Rig compaction

```cpp
// :130-157 do_compact (on each organized)
if (is_zero(compactor_blocks) || is_nonzero(++organized_ % compactor_blocks)) return;
if (archive().rig.compact(compacted, maximum_shares, handler)) fault(database::error::integrity);
if (compacted) fire(events::rig_compaction_usecs, span);
```

Every `mine.compactor_blocks` organized blocks (default 128,
`settings.cpp:65`; zero disables) the rig tables are compacted
(`store::compact_rigs`, libbitcoin-database `store_compact.ipp:401-466`):
rigs inactive or never connected are dropped with their workers and
shares, and shares of kept workers beyond the newest
`mine.maximum_shares` (default 1,000,000, `settings.cpp:64`) are dropped.
A compaction already in progress makes the call a no-op
(`rig_pool_writer.ipp:139-148`).

### 3.6 Coupling

```mermaid
flowchart LR
    CNF[chaser_confirm] -- "chase::organized / reorganized" --> TPL[chaser_template]
    TX[chaser_transaction] -- "chase::block_settled" --> TPL
    TPL -- "request_template → build_template<br/>(on the transaction strand)" --> TX
    TPL -- "organize_submitted<br/>(found blocks)" --> HDR[chaser_header]
    TPL -- "rig, worker, share writes;<br/>rig compaction" --> DB[(rig tables)]
    TPL -- "chase::template_ (height)" --> SRV["libbitcoin-server<br/>(mining, native)"]
    SRV -- "get_template, demand_template,<br/>mining_pool calls" --> TPL
```

---

## 4. Fee estimation

Fee estimation is not a chaser. `full_node::estimate(target, mode)`
(`src/full_node.cpp:485-489`) forwards to `chaser_transaction::estimate`,
which projects the pool into future blocks and returns the lowest fee
rate that confirms within the target block. It is described with the
pool in [doc 11 §6.2](transaction-chaser#62-fee-estimation).

---

## 5. Summary table of bus interactions for the periphery

| Chaser              | Subscribes to (live)                                           | Emits (live)         |
| ------------------- | -------------------------------------------------------------- | -------------------- |
| `chaser_snapshot`   | `chase::block_settled`, `chase::snap` (dormant)                 | *none*               |
| `chaser_storage`    | `chase::space`, `chase::stop`                                   | `chase::unfull`      |
| `chaser_template`   | `chase::organized`, `reorganized`, `block_settled`, `stop`      | `chase::template_`   |

> **Invariant (Periphery-Bus-1).** The periphery emits exactly two
> events: the store-maintenance signal `unfull` and the template signal
> `template_`. Its one path into chain order is
> `chaser_template`'s `organize_submitted` of a found block, which
> `chaser_header` organizes as any submitted block: a pool-built block as
> a milestone (bypassing validation), a miner-supplied block for
> validation (§3.5).

---

## 6. Spec view (combined)

```
chaser_snapshot : Process
  state: trimmed : Bool                     -- one-way latch
  inputs:  chase::block_settled(link) — fires do_trim unless trimmed
           chase::snap(height) — fires do_snap (dormant; no issuer)
  effects: archive.trim (network suspend → resume), archive.snapshot; emits none

chaser_storage : Process
  state: in {IDLE, POLLING}
  inputs:  chase::space — switch IDLE → POLLING
           timer tick — re-check capacity; if ok do_reload → IDLE
  effects: archive.reload (clears the full condition), emits unfull, resume()

chaser_template : Process
  state: held : Option Template, waiting : Seq Handler, moves, moved : ℕ,
         built : ℕ, demand : ℕ, building : Bool, detailed : Bool,
         active : Set RigId, tally : Tally
  inputs:  chase::organized, reorganized — moves += 1 (organized also paces rig compaction)
           chase::block_settled — moves += 1; build if demand > 0
           get_template(detailed) — held if current, else wait on a build
           demand_template(bool) — demand ± 1; timer builds while demand > 0
           build result (context, previous, template) from chaser_transaction
           mining_pool calls — rig, worker, share, rejection, deregistration
  effects: rig/worker/share table writes and compaction;
           organize_submitted(found block, milestone = pool-built);
           emits template_(height) per replacement
```

---

## 7. Notes for the formal model

- These three chasers contribute little to the global proof obligation
  set; the obligations that touch the pipeline are Storage-Unfull-1
  (ordering of `unfull` before `resume`) and `chaser_template`'s
  submission of found blocks to `chaser_header` (Periphery-Bus-1).
- `chaser_snapshot`'s `trimmed_` latch is a standard monotone Boolean;
  Snapshot-Trim-1 orders the latch before the resumption.
- `chaser_storage`'s polling loop is a classic "wait until precondition
  holds" pattern; formally a liveness property "if `chase::space` is
  emitted and disk eventually has capacity, the system eventually
  resumes".
- `chaser_template`'s held template is a cache of a function of the
  pool (`get_pool_template`), replaced under Template-Replace-1;
  Template-Coalesce-1 orders its builds. The template is the first block
  of the projection that fee estimation extends (doc 11 §6).

---

## Cross-references

- [`00-overview`](overview) §6.2 (the suspend/resume/fault
  cycle that `chaser_storage` and `chaser_snapshot` participate in)
- [`01-event-bus`](event-bus) §2 (rows for `block_settled`, `snap`,
  `space`, `unfull`, `template_`)
- [`04-chaser-validate`](validation-chaser) §6.2 (recovery from
  `unfull`)
- [`05-chaser-confirm`](confirmation-chaser) §7 (emits `chase::block`,
  which precedes `chase::block_settled`)
- [`11-chaser-transaction`](transaction-chaser) (emits
  `chase::block_settled`, builds templates and estimates fees)
- [`02-chaser-header`](header-chaser) (organizes submitted blocks)
