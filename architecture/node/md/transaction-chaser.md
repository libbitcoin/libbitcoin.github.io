# 11 — Transaction Chaser

> Companion to [`04-chaser-validate`](validation-chaser),
> [`05-chaser-confirm`](confirmation-chaser),
> [`07-header-protocols`](header-protocols) §4,
> [`10-tx-protocols`](transaction-protocols) and
> [`12-periphery-chasers`](periphery-chasers) §1, §3.
>
> `chaser_transaction` owns the **unconfirmed transaction pool**. The
> pool is an *index over archived transactions*: a submitted transaction
> is validated, archived in the store like any other tx, and pooled as a
> row of the store's pool table under the context it was validated in.
> There is no separate mempool data structure; "pooled" is a store
> property, and the pool contents outlive the process.
>
> The chaser:
>
> 1. validates and archives submitted sets — packages (`submit`) and
>    peer-announced batches (`submit_announced`) — admitting each prefix
>    whose conflict coverage clears, and relaying each admitted tx with
>    its unconfirmed ancestry to the peers whose fee rate it clears;
> 2. fills identified compact blocks from the pool (`submit_compact`),
>    validating and archiving the unpooled txs in block order,
>    associating the block, and emitting `chase::checked`; while the pool
>    is open it also archives downloaded blocks on its strand
>    (`archive_block`), so the two writers never overlap;
> 3. applies every organized and reorganized block to the store's pool
>    index, re-pools the txs of a reorganized block, sweeps the index by
>    the pool context, revalidates rows the context leaves insufficient,
>    and compacts the pool;
> 4. maintains the pool context, closes the pool when the chain is not
>    current, and maps **silent-payment scan starts** on a dedicated
>    single thread;
> 5. projects the pool into future blocks, answering block template
>    builds for `chaser_template` (`build_template`), fee estimates
>    (`estimate`) and projections (`get_projection`), and answers the
>    server's pool queries.

| File                                                     | Lines | Role                                                      |
| -------------------------------------------------------- | ----- | --------------------------------------------------------- |
| `include/bitcoin/node/chasers/chaser_transaction.hpp`    | 488   | Declaration                                               |
| `src/chasers/chaser_transaction.cpp`                     | 378   | Threads, events, block transitions, utilities             |
| `src/chasers/chaser_transaction_context.cpp`             | 498   | Pool context, sweep, revalidation, compaction, scan starts, re-pooling |
| `src/chasers/chaser_transaction_submit.cpp`              | 638   | Set submission, coverage, admission                       |
| `src/chasers/chaser_transaction_compact.cpp`             | 330   | Compact block fill, block archival                        |
| `src/chasers/chaser_transaction_query.cpp`               | 785   | Templates, estimates, projections, pool queries           |
| `src/chasers/chaser_transaction_relay.cpp`               | 296   | Relay slots, marks and sweeps                             |

---

## Design sections

Design documents for the transaction subsystems, each a section of its
own. All but fee estimation are stubs.

| Section                                       | Topic                                                         |
| --------------------------------------------- | ------------------------------------------------------------- |
| [Transaction pool](pool/index)                | Pool model, transaction states, conflicts and wallet queries  |
| [Transaction relay](relay/index)              | Announcing, requesting and serving pooled transactions        |
| [Fee estimation](fees/index)                  | Sources, modes, targets and the pool projection               |
| [Template generation](template/index)         | Projection, selection, updates and interfaces                 |

---

## 1. State

```cpp
// chaser_transaction.hpp:460-482
network::threadpool transaction_threadpool_;    // one thread, pool.thread_priority; owns the strand
network::threadpool validation_threadpool_;     // node.threads; set validation (PARALLEL)
network::io::strand transaction_strand_;        // the chaser strand (overrides the base strand)
network::threadpool scan_threadpool_;           // one thread, node.thread_priority; scan start maps
network::threadpool revalidation_threadpool_;   // one thread, node.thread_priority; revalidation
stopper stopping_{};                            // cancels a running scan map or revalidation
std::atomic_bool pooling_{};                    // pool open (relay enabled, chain current, context reusable)
std::atomic<size_t> writers_{};                 // blocks archiving off the strand
std::atomic<uint64_t> reserved_{};              // reserved relay slots (bit per slot)
std::atomic<uint64_t> generation_{};            // count of pool changes (pool_generation)

// strand-protected
pool_subscriber subscriber_{};                  // pool scan reports
context_state context_{};                       // pool context, its top and sweep state (below)
estimate_state estimate_{};                     // projection held across estimates, and the arrivals ring (§6.3)
relay_state relay_{};                           // relay slot rates, keys and per-row marks (§7)
submit_state submit_{};                         // txs under validation and sets waiting on them (§3.1)
bool scanning_{};                               // a scan-start map is running
```

```cpp
// chaser_transaction.hpp:418-428
struct context_state
{
    chain::context pool{};          // context of the next block (where a pooled tx would confirm)
    chain_state::cptr state{};      // chain state of the top, advanced block by block
    hash_digest previous{};         // hash of the top (template parent)
    header_link top{};              // block last applied to the index
    bool due{ true };               // a sweep is due
    bool revalidating{};            // a revalidation is running
    bool unvalidated{};             // rows were unvalidated since the last retry
    chain::context retried{};       // context of the last revalidation
};
```

> **Invariant (Pool-Context-1).** `context_.pool` is the chain context of
> the block *after* `context_.top`, the block last applied to the pool
> index (the confirmed top when none is), recomputed by every `do_bump`
> (`chain_state{ *state, settings }.context()`,
> `chaser_transaction_context.cpp:80-82`). Every admission, coverage,
> fee-rate decision, template and estimate is made against that context.

### 1.1 Configuration

| Setting                                                       | Owner                                      | Use                                              |
| ------------------------------------------------------------- | ------------------------------------------ | ------------------------------------------------ |
| `pool.minimum_fee_rate`                                       | node `settings::transaction_pool`          | coverage rate, estimate floor                    |
| `pool.estimate_cache_seconds`, `pool.estimate_room`           | node `settings::transaction_pool`          | projection cache (§6.3), `basic`/`geometric` room |
| `pool.thread_priority`                                        | node `settings::transaction_pool`          | priority of the chaser thread                    |
| `pool.cutoff_rate`, `pool.maximum_outcomes`, `pool.bytes_per_sigop`, `pool.compactor_ratio` | database settings | conflict resolution, chargeable weight, compaction |
| `mine.coinbase_weight`, `mine.coinbase_sigops`                | node `settings::mining`                    | `block_limit()` (§6)                             |
| `mine.maximum_chunk_depth`                                    | database settings                          | projection chunk depth (§6)                      |

---

## 2. Bus integration

Inputs (`chaser_transaction.cpp:140-173`):

| Event                | Reaction                                                                 |
| -------------------- | ------------------------------------------------------------------------ |
| `chase::organized`   | `do_organized(link)`: apply the block to the index, `do_bump`, add arrivals, post `do_compact` (§4.1) |
| `chase::block`       | `do_block(link)`: emit `chase::block_settled(link)`                      |
| `chase::reorganized` | `do_reorganized(link)`: unapply the block, `do_bump`, re-pool its txs (§4.1) |
| `chase::stop`        | unsubscribe                                                              |

`start()` subscribes and posts `do_start` (`chaser_transaction.cpp:57-62`,
§4.4).

Outputs:

| Event                  | Site                                                         | Trigger                                                       |
| ---------------------- | ------------------------------------------------------------ | ------------------------------------------------------------- |
| `chase::transaction`   | `chaser_transaction_submit.cpp:606`, `chaser_transaction_compact.cpp:237`, `:266`, `chaser_transaction_context.cpp:487` | a tx was admitted, filled or re-pooled |
| `chase::relay`         | `chaser_transaction_relay.cpp:273-277`                       | a pooled tx clears the rate of a word of relay slots (§7)     |
| `chase::checked`       | `chaser_transaction_compact.cpp:180`                         | a compact block was filled and associated                     |
| `chase::unchecked`     | `chaser_transaction_compact.cpp:292`                         | an identified compact block contained an invalid tx or size   |
| `chase::block_settled` | `chaser_transaction.cpp:219`                                 | the current block's transition is applied to the pool        |

Each tx that emits `chase::transaction` is also broadcast as a wire tx
when one is demanded (`broadcast`, `chaser_transaction.cpp:331-339`), and
increments `generation_`, which `chaser_template` reads
(`pool_generation`). Pool scans are reported to `subscribe_pool`
subscribers and fire their timing events (`report`,
`chaser_transaction.cpp:271-308`).

Reporting: `events::tx_archived` with the tx fee rate
(`chaser_transaction_submit.cpp:604`, `chaser_transaction_compact.cpp:264`),
`events::block_archived` (`chaser_transaction_compact.cpp:181`),
`events::block_unconfirmable` (`:293`), `events::pool_rows`
(`chaser_transaction.cpp:195`, `chaser_transaction_context.cpp:234`), and
the `pool_*_usecs` timespans: `pool_submit`, `pool_coverage`,
`pool_connect` (submission), `pool_admit` (row write), `pool_compact`
(compact fill),
`pool_block_in`, `pool_block_out`, `pool_context`, `pool_template`,
`pool_project`, `pool_confirmable`, `pool_compaction` and `pool_arrivals`
(`chaser_transaction_context.cpp:119`).

Calls in: `submit`, `submit_announced`, `submit_compact`,
`build_template`, `estimate`, `get_projection`, the pool queries and the
relay slot calls are posted to the chaser strand from `full_node`
(`src/full_node.cpp:228-272`, `:364-393`, `:696-780`); `archive_block`,
`reserve_relay` and `pool_generation` are thread safe.

### 2.1 The pool latch

```cpp
// chaser_transaction_context.cpp:43-150 do_bump
estimate_.estimating = false; pooling_ = false;
if (closed() || !is_current_chain(true)) { estimate_.seeded = false; return; }
if (network_settings().enable_relay) {
    context_.pool = next-block context of context_.top (or the confirmed top);
    context_.due |= flags changed, or height or median time past fell;
    sweep();                                      // §4.2
    if (reusable(context_.pool)) {                // bip113 active
        query.set_pooling();                      // permanent store property
        pooling_ = true;
        if (!estimate_.seeded && coalesced && top is confirmed top) seed arrivals;   // §6.3
        relay_.swept = {}; sweep owed relay slots;                                    // §7
    }
}
if (!pooling_) estimate_.seeded = false;
if (pooling_ changed) ++generation_;
map scan starts (§5)
```

> **Invariant (Pool-Open-1).** The pool accepts submissions and compact
> fills, builds templates, answers estimates, projections and
> confirmable queries only while relay is enabled, the confirmed chain
> is current and the pool context is reusable (`pooling_`; checked in
> `do_submit` and `do_validated` → `error::pooling_disabled`, in
> `do_submit_compact`, `do_build_template` and the confirmable queries →
> `pooling_disabled`, in `do_estimate` and `do_get_projection` →
> `error::estimate_premature`). The store latch `set_pooling` is
> one-way: txs archived while the pool was open outlive a later loss of
> currency.

---

## 3. Submission

### 3.1 Sets (`submit`, `submit_announced`)

`submit(txs, test)` posts a package; `submit_announced(txs, slot)` posts
a batch announced by the peer of a relay slot
(`chaser_transaction_submit.cpp:84-100`).

```mermaid
flowchart TD
    S[do_submit txs, test, announced, slot] --> C{closed?}
    C -- yes --> R0[handler service_stopped]
    C -- no --> P{pooling_?}
    P -- no --> R1[handler pooling_disabled]
    P -- yes --> E[enter: hold stored txs]
    E --> D{set includes or spends a tx under validation?}
    D -- yes --> W[wait in submit_.waiting]
    D -- no --> V[do_validate on validation threadpool: check, accept, connect under ctx]
    V --> VD{do_validated: ctx still sufficient?}
    VD -- no --> V
    VD -- yes --> L[for each unstored tx in order]
    L -- invalid or spends unheld --> A1{announced?}
    A1 -- no --> R2[complete ec, index]
    A1 -- yes --> PO[pass over] --> L
    L -- valid --> X[extend running set: candidate, coverage]
    X -- pool_limit, package --> R3[complete pool_limit, first]
    X -- pool_limit, announced --> PR[pass over, restore running set] --> L
    X -- not covered --> L
    X -- covered --> CL[clear: admit running set, relay]
    CL --> L
    L -- done --> R4[complete: first failure, else insufficient_fee if a set is running, else success]
```

Source: `do_submit` (`chaser_transaction_submit.cpp:110-131`), `enter`
(`:135-169`), `do_validate` (`:173-199`), `do_validated` (`:203-298`),
`complete` (`:302-321`).

- **Hold** (`hold`, `:350-372`): a tx is *stored* when it is not a
  coinbase and its stored instance (matched by witness, `to_stored`) is
  confirmed or confirmable. Stored txs are held by the set, and a stored
  pooled row is marked as held by the submitting slot.
- **Dependency** (`is_dependent`, `:325-346`): a set with an unstored tx,
  or a tx spending one, that another set is validating waits; every
  `complete` re-enters the waiting sets. Otherwise its unstored txs are
  reserved in `submit_.validating` and it is validated in parallel under
  a copy of the pool context.
- **Validation** (`check`, `:551-568`, then `accept` and `connect` per
  unstored tx): an empty set → `empty_package`; all stored →
  `duplicate_transaction`; for a package, `block::is_forward_reference`
  → `forward_reference` and `block::is_internal_double_spend` →
  `block_internal_double_spend`; `block::populate(txs, ctx)` fills
  intra-set prevouts. A set whose context no longer suffices for the pool
  context is validated again.
- **Running set**: each valid unstored tx whose parents are held — by the
  set or confirmed or confirmable (`spends_held`, `:375-392`), else
  `missing_previous_output` — extends the running set (`extend`,
  `:438-482`): `get_pool_candidate` adds it to the set's graph, a set
  over the weight or sigops of `block_limit()` is `pool_limit`, and
  `get_pool_coverage` decides whether it clears (§3.2).
- **Clear** (`clear`, `:511-544`): a covered running set is admitted tx
  by tx (`admit`), then relayed (§7). In a `test` set nothing is
  admitted and cleared candidates stay in the graph as given.
- **Announced** sets are batches, not packages: a tx that fails, or that
  takes the running set over a pool limit, is passed over (`pass_over`,
  `:412-423`; `restore`, `:486-507`) and the first failure is reported
  once the rest is processed.

Admission (`admit`, `:570-609`):

```
query.set_code(link, archived, tx)                 // store fault on failure
if !pooled: pool.set_pooled(repooled, link, tx, pool context, time, sigops, archived)
    fail → transaction2
    repooled spenders → due, unvalidated, sweep (§4.2)
if no pooled instance was found and silent enabled: set_silent → transaction6
fire tx_archived, ++generation_, notify chase∷transaction link, broadcast
```

Per-tx accept (`accept(tx, ctx)`, `:611-632`):

```
tx.check(); tx.check(ctx)                          // tx consensus
tx.check_guard(); tx.check_guard(ctx)              // presumed block rules (DoS guard), before any store read
archive().populate_with_metadata(tx, true, true)   // external prevouts from confirmed and pooled
tx.accept(ctx); tx.accept_guard(ctx); tx.confirm_guard(ctx)
double_spend → success                             // a conflict with a pooled tx is decided by coverage
```

followed by `tx.connect(ctx)` (`do_validate`, `:189-191`).

> **Invariant (Pool-Validate-1).** A pooled tx has passed tx consensus,
> the block-level rules it would be subject to in the next block (the
> guards), coverage, and script validation, all under a context
> sufficient for the pool context. The pooled block path of
> `chaser_validate` relies on this to skip per-tx validation
> (doc 04 §4.2).

> **Invariant (Pool-Package-1).** A package is admitted prefix by
> prefix: each running set is archived and pooled when its coverage
> clears, so a package that fails later leaves its cleared prefixes
> pooled. Archival is per tx in order, so a disk-full decline can leave
> a set partly archived, which a resubmit resolves (`:576-578`).

> **Invariant (Pool-Submit-1).** Validation runs off the strand, so the
> strand admits only sets whose validation context still suffices for
> the pool context, and no two sets under validation share or spend
> each other's unstored txs.

### 3.2 Coverage

A set may spend an output that a pooled tx already spends. Conflicting
txs coexist in the pool, and a block can confirm only one spender of
each output, so each set of txs linked by conflicts and by parent/child
edges is a **conflict component** whose confirmable subsets are its
*outcomes*. `get_pool_coverage(covered, graph, given,
pool.minimum_fee_rate, block_limit())` decides whether the running set
pays for its place in the pool (libbitcoin-database
`impl/query/tx_pool/tx_pool_coverage.ipp:199-292`, algorithm in
libbitcoin-system `pool/algorithm`):

- a set spending an output already spent by a confirmed tx is not
  covered, and neither is one with a pooled parent that is absent from
  the pool;
- for each component of a measured candidate, the component is collected
  and related within the member bound, its ancestry is held within the
  block limit when it has contests, and its outcomes are enumerated up
  to `pool.maximum_outcomes`; any bound exceeded is `pool_limit`;
- a component is covered when its best outcome fee pays for the
  chargeable weight of every member, conflicts included, at the rate;
- the rows reached from the candidates (parents, children and rivals),
  when their best outcome fits a block, are covered together (a pooled
  parent's surplus pays for its child); otherwise each component must
  be covered on its own.

A `pool_limit` is logged with the first component over a limit
(`describe_limit`, `chaser_transaction_submit.cpp:42-82`).

> **Invariant (Pool-Coverage-1).** A set enters the pool only if the
> best confirmable fee of the components it joins pays
> `pool.minimum_fee_rate` on their whole chargeable weight, conflicts
> included, so a peer cannot grow the pool with conflicts that pay
> nothing.

### 3.3 Compact blocks (`submit_compact`)

`do_submit_compact(txs, links, link)`
(`chaser_transaction_compact.cpp:77-183`) receives the unpooled txs of an
identified compact block and the full link vector with terminal entries
at their positions:

1. `duplicate_block` if the block is already associated (another channel
   filled it); `pooling_disabled` if the pool is closed or a block is
   archiving off the strand (`writers_`), on which the protocol requests
   the unfilled txs; `transaction3` fault if the context is missing;
   `transaction5` if the terminal count does not match the tx count
   (`:91-117`).
2. Each terminal position after the coinbase is filled in block order by
   `fill` (`:211-271`): a stored tx (matched by witness, `to_stored`) is
   reused and, if the store is pooling, the block context is reusable and
   the tx is neither pooled nor confirmed, validated under the block
   context and pooled when *guarded*; an unstored tx is validated under
   the block context, archived (`set_code`), pooled when guarded and the
   context is reusable, and silent indexed when at or above
   `silent_start_height` under taproot. Each newly archived or pooled
   non-coinbase tx emits `chase::transaction`. A tx pooled under the block context sets
   a sweep due when that context does not suffice for the pool context
   (`set_pooled`, `:274-282`).
3. The coinbase, when missing, is filled last (validation indexes only
   txs linked above it, `:153-154`); then the pool is swept
   (`transaction11`, `:156-160`).
4. `query.set_code(link, filled, strong)` associates the block with
   `strong = is_under_checkpoint(height)`; `txs_size` makes the block
   unconfirmable as `block_weight_limit`; then `chase::checked`
   (`:162-182`).

A tx that fails validation makes the identified block unconfirmable:
`unconfirmable` (`:285-295`) sets the block unconfirmable (`transaction4`
on failure), emits `chase::unchecked` and returns the consensus code to
the protocol, which drops the peer.

Block-context tx validation (`validate(guarded, tx, ctx)`, `:302-324`)
applies `check`, `check(ctx)`, `populate_with_metadata`, `accept(ctx)`,
`connect(ctx)` — no policy, because a block tx is under proof of work
and may conflict with unconfirmed txs. The tx is *guarded* when it also
passes the guards, its parents are held, and `confirm_guard` fails at
most on `double_spend`.

`archive_block` (`:52-74`) is the download path's block write: while the
pool is open it posts `do_archive_block` (`:186-207`) to the strand and
returns false; otherwise it archives on the calling thread, counted in
`writers_`, and returns true.

> **Invariant (Pool-Compact-1).** A compact-filled block is associated
> only after every one of its txs is archived and (for unpooled ones)
> validated under the block's own context, in block order. `chase::checked`
> then carries the same guarantee as the download path (doc 06 §5.6):
> the block is durably associated before the event.

> **Invariant (Pool-Compact-2).** Block checks are deferred: the txs
> given to `submit_compact` are an arbitrary subset of the block, so
> block-level rules run in `chaser_validate` (the pooled path when all
> txs are sufficiently pooled, else full validation).

> **Invariant (Pool-Compact-3).** A compact fill and a block archival
> never write concurrently: while pooling, blocks archive on the strand;
> otherwise the fill declines while any block is archiving.

---

## 4. Pool index

The store's pool table holds each pooled tx as a row with its
validation context, arrival time, totals and a cell of its state. The
chaser applies block transitions to it in confirmation order, on the
strand, whenever the store is pooling and relay is enabled
(`is_indexing`, `chaser_transaction_context.cpp:178-181`), whether or
not the pool is open.

A validation under a stored context *suffices* for a current context
when its flags include the current flags and `bip113`, and its height
and median time past are not above the current ones (`is_sufficient`).
A context is *reusable* when it suffices for itself (`bip113` active,
`reusable`, `:183-187`).

### 4.1 Organized and reorganized blocks

`do_organized(link)` (`chaser_transaction.cpp:177-210`): `set_pool_block(link,
true)` confirms the block's pooled txs and marks their conflicts
(`transaction10` on failure), fires `pool_rows`; sets `context_.top`,
runs `do_bump`, adds the arrivals of the closed interval (§6.3), and
posts `do_compact` (§4.3).

`do_reorganized(link)` (`:222-247`): `set_pool_block(link, false)`
unconfirms the block's txs and `unvalidate(link)` marks the pooled
spenders of its outputs unvalidated and sets the pool top to its parent
(`transaction10` on failure); `context_.top` becomes the parent; then
`do_bump`, and while pooling `repool(link)`
(`chaser_transaction_context.cpp:450-492`): when the block's context is
reusable, every non-coinbase tx of the block that is neither pooled nor
confirmed by another block is populated and pooled under the block's
context with the block's timestamp as arrival time, emitting
`chase::transaction`. Block txs are already silent indexed. A sweep
follows.

`do_block(link)` (`chaser_transaction.cpp:213-220`) follows the organized
transition of the current block and announces it with
`chase::block_settled`.

> **Invariant (Pool-Reorg-1).** No transaction of a reorganized block
> with a reusable context is lost: it is either confirmed elsewhere,
> already pooled, or re-pooled by this handler.

### 4.2 Sweep and revalidation

`sweep` (`chaser_transaction_context.cpp:259-277`) runs while
`context_.due`: `set_pool_context(count, pool context)` marks every row
whose context does not suffice for the pool context insufficient, and
leaves the sweep due while any row is. A sweep becomes due when the
context's flags change or its height or median time past falls, when
rows are unvalidated or re-pooled, when a row is pooled under a context
that does not suffice, and after compaction or revalidation.

A sweep that leaves rows insufficient starts a revalidation
(`start_revalidation`, `:282-317`), one at a time: rows left out by flags
once per change of flags (`get_pool_revalidation`), and unvalidated rows
once per change of pool context (`get_pool_unvalidated`).
`do_revalidate` (`:322-348`) runs `accept`, `spends_held` and `connect`
under the pool context in parallel on the revalidation thread;
`do_revalidated` (`:352-397`) restores the passing rows with their
sigops under that context (`set_pooled_contexts`, `transaction2` on
failure), unless the context no longer suffices or rows were
unvalidated meanwhile, in which case it retries under the next context.

> **Invariant (Pool-Suffice-1).** A row counts in the pool only while
> its validation context suffices for the pool context; a row that does
> not is restored only by revalidation under a context that does.

### 4.3 Compaction

`do_compact` (`:198-237`), posted after each organized block, runs when
the pool is open, the store is coalesced and `context_.top` is the
confirmed top. `pool.compact` drops the rows that have confirmed or can
no longer confirm, with their pooled descendants, once they reach
`pool.compactor_ratio` percent of the table
(libbitcoin-database `impl/store/store_compact.ipp:46-82`); on a
compaction the chaser fires `pool_compaction_usecs`, carries the relay
marks to the kept rows, ends the projection cache, sets a sweep due,
fires `pool_rows` and sweeps. `not_coalesced` is skipped; any other code
is faulted.

### 4.4 Start

`do_start` (`chaser_transaction.cpp:65-97`) runs `do_bump`, then, when
indexing, walks from the store's pool top down to the confirmed chain,
unvalidating (and, while pooling, re-pooling) each block popped since,
sets the pool top to the confirmed top (`transaction10` on failure) and
sweeps (`transaction11`).

---

## 5. Silent-payment scan starts

When the store's silent index is enabled, the chaser builds and
maintains the **scan start map** — the per-block entry points that the
server's silent-payment scans use — on the single-thread
`scan_threadpool_` (`start_scan`/`do_scan`/`do_scanned`,
`chaser_transaction_context.cpp:399-433`; the choice in `do_bump`,
`:136-149`):

- a full map (`remap = true`) when genesis has no scan start;
- an extension when the top has none and the pool is not yet latched;
- a remap when the top is unmapped and the top's coinbase precedes the
  pool latch tx (rows of a block archived before the latch may precede
  mapped starts).

The map is bounded by the scan frontier once pooling. Blocks organized
during a map are mapped by the `do_bump` that `do_scanned` re-runs.

> **Invariant (Pool-Scan-1).** Scan starts are mapped only after the
> pool latch, since pooled rows are unordered; at most one map runs at a
> time (`scanning_`), and a failed map is a `transaction8` fault.

---

## 6. Projection: templates and fee estimates

The pool is **projected** into successive blocks: pooled txs are taken
by chunk rate (a tx with its untaken ancestors, at their combined rate),
best first, into blocks of `block_limit()`, until the requested number
of blocks is filled or the pool is exhausted. Conflict components are
first resolved to their best outcome (`pool.maximum_outcomes`,
`pool.cutoff_rate`), and the txs outside it are excluded from the
projection. A chunk deeper than `mine.maximum_chunk_depth` levels of
untaken ancestors is not taken. Projection runs in the store
(`get_pool_template`, `get_pool_projection`, `get_pool_continuation`)
on the chaser strand.

`block_limit()` (`chaser_transaction.cpp:342-359`) is the budget of a
projected block: the maximum block weight less the header, the largest
possible tx count prefix and `mine.coinbase_weight`, and the sigop limit
(`max_fast_sigops` once bip141 is active in the pool context, else
`max_block_sigops`) less `mine.coinbase_sigops`.

### 6.1 Template build

`build_template(detailed, handler)` (`chaser_transaction_query.cpp:134-141`)
posts `do_build_template` (`:269-305`), which returns `service_stopped`
when closed and `pooling_disabled` while the pool is closed; otherwise
it calls `get_pool_template` with a local projection and returns the
**first projected block** — its tx links, witness leaves and fees, and
when `detailed` each tx's wtxid, fee, sigops and parents in the template
(`get_template_txs`) — with the pool context and the top's hash. The
template does not touch the estimate cache. The caller is
`chaser_template` (doc 12 §3), through `chaser::request_template` and
`full_node::build_template`.

### 6.2 Fee estimation

`estimate(target, mode, handler)` (`chaser_transaction_query.cpp:143-150`)
posts `do_estimate` (`:308-363`). The result is the lowest fee rate, in
satoshis per virtual kilobyte, at which a tx submitted now is projected
to confirm within the count of blocks `blocks_of(target, mode)`:
`target + 1`, and at least 2 for `economical` and `conservative`:

| Step | Rule | Result |
| ---- | ---- | ------ |
| 1 | closed | `service_stopped` |
| 2 | `network.enable_relay` false | `estimate_disabled` |
| 3 | pool closed (`!pooling_`) | `estimate_premature` |
| 4 | `mode` is `unknown`, or `target ≥ maximum_estimate_horizon` (1008) | `estimate_false` |
| 5 | project the pool to the count of blocks (`project`, §6.3) | `database::error::integrity` faulted |
| 6 | binary search for the lowest rate the count of blocks takes (`pool::algorithm::estimate`) | `estimate_false` if no rate is taken |
| 7 | otherwise | `success`, the rate raised to at least `pool.minimum_fee_rate` |

A rate is *taken* within the count of blocks when, block by block, the
weight pooled at or above it plus the weight carried from the blocks
before it, and the weight expected to arrive in each interval, leaves
the mode's room below the rate (`pool::algorithm::reaches`). The modes,
their arrivals, room and least targets are set out in
[Fee estimation](fees/index) §3 (`arriving`, `room_of`, `blocks_of`,
`:41-127`). The forwarding chain is `protocol::estimate` →
`session::estimate` → `full_node::estimate` → `chaser_transaction`.

`get_projection(count)` (`:397-432`) answers the chunks taken by each of
up to `maximum_estimate_horizon` projected blocks through the same
`project`, with the same `estimate_disabled` and `estimate_premature`
results.

### 6.3 Projection cache and arrivals

`estimate_` holds the projection and the arrivals ring across calls on
the strand (`project`, `chaser_transaction_query.cpp:435-461`). Calls
within `pool.estimate_cache_seconds` of the first share its projection
(`get_pool_continuation` extends it by the blocks a longer target
needs); otherwise the projection is read again (`get_pool_projection`).
`do_bump` and compaction end the sharing.

The ring holds the arrivals of up to 144 block intervals
(`conservative_estimate_window`), newest first. It is seeded from the
txs of the last 144 confirmed blocks (`get_block_arrivals`) once the pool
is open and the store is coalesced at the confirmed top, and each later
organized block adds the pool arrivals of the interval it closed
(`arrive`, `get_pool_arrivals`, `chaser_transaction_context.cpp:240-255`),
one interval per height. Closing the pool clears the seeding
([Fee estimation](fees/index) §2).

> **Invariant (Pool-Estimate-1).** An estimate is a pure function of
> the pool rows, the pool context, the arrivals ring, the target and the
> mode. The cache only shortens the computation.

### 6.4 Pool queries

The server's pool reads are posted to the strand and answered from the
store (`chaser_transaction_query.cpp:152-266`, `:366-779`):
`get_confirmable_txs`, `get_confirmable_fees`, `get_confirmable_entries`,
`get_confirmable_times`, `get_pool_entries`, and the confirmable
relatives (`get_confirmable_relatives`, `get_relative_entries`, of the
first confirmable tx of the links, else `not_found`) return
`pooling_disabled` while the pool is closed; `get_pool_states`,
`get_unconfirmed_states`, `get_unconfirmed_totals` and
`get_pool_components` answer whether or not it is open. A store read
failure is a `database::error::integrity` fault.

---

## 7. Relay

Each relaying peer holds one of `relay_slots` (64) slots, reserved
lock-free by tier (`reserve_relay`, `chaser_transaction_relay.cpp:41-62`):
a manual peer takes any free slot, an outbound peer any outside the
manual reserve, an inbound peer any outside the manual and outbound
reserves. `relay_.marks` holds a word per pool row, a bit per slot that
holds the tx.

| Call                   | Strand handler                                     | Effect                                                         |
| ---------------------- | -------------------------------------------------- | -------------------------------------------------------------- |
| `activate_relay(slot, key)` | `do_activate_relay` (`:106-114`)              | slot relays, its events keyed to its channel                   |
| `release_relay(slot)`  | `do_release_relay` (`:116-128`)                    | slot cleared from the marks, rate, key and sweep state; freed  |
| `set_relay_rate(slot, rate)` | `do_set_relay_rate` (`:131-138`)             | a fall owes the slot a sweep                                   |
| `relay_pool(slot)`     | `do_relay_pool` (`:140-144`)                       | owes the slot a sweep                                          |
| `set_relayed(slot, links)` | `do_set_relayed` (`:210-221`)                  | marks the pooled txs as held by the slot                       |

`relay(links, origin, slots, key)` (`:225-281`) reads the pooled
unconfirmed ancestry of the links (`get_pooled_ancestry`), marks it held
by the origin slot, and for each slot sums the fee and chargeable weight
of the rows it lacks; a slot *clears* when that weight is within the
block weight limit and the fee covers it at the slot's rate. Each row
then emits `chase::relay{ tx, word }` for the clearing slots that lack
it, to every channel, or with a key only to its own, and is marked.
Admission relays each cleared set to all relaying slots, with the
submitting slot as origin.

A sweep (`sweep_relay`, `:188-208`) relays the confirmable txs in pool
order, each with the ancestry the slot lacks. Sweeps are owed
(`owe_relay`, `:148-154`) and run one slot per strand turn
(`do_sweep_relay`, `:164-185`), at most once per slot between blocks:
`do_bump` clears the swept slots while the pool is open.

> **Invariant (Pool-Relay-1).** A pooled tx is relayed to a slot only
> with the unconfirmed ancestry that slot lacks, only when their sum
> clears the slot's rate within a block, and at most once while the
> slot holds its mark.

---

## 8. Error inventory

Sites are in `chaser_transaction.cpp` (*tx*), `chaser_transaction_context.cpp`
(*context*), `chaser_transaction_submit.cpp` (*submit*) and
`chaser_transaction_compact.cpp` (*compact*).

| Code            | Site                        | Cause                                                               |
| --------------- | --------------------------- | ------------------------------------------------------------------- |
| `transaction1`  | context `:72-77`            | chain state of the pool top not obtainable                          |
| `transaction2`  | context `:385-389`, `:480-484`; submit `:588-589`; compact `:229-230`, `:254-255` | `set_pooled` or `set_pooled_contexts` failed |
| `transaction3`  | compact `:104-109`          | `get_context` of the compact block's link failed                    |
| `transaction4`  | compact `:288-289`          | `set_block_unconfirmable` of an invalid compact block failed        |
| `transaction5`  | compact `:111-117`          | compact fill: terminal count ≠ tx count (protocol-side error, not a fault) |
| `transaction6`  | submit `:601-602`; compact `:232-234`, `:257-259` | `set_silent` failed                           |
| `transaction7`  | context `:456-460`, `:473-477` | reorganized block txs or context not readable                    |
| `transaction8`  | context `:426-430`          | scan start map failed                                               |
| `transaction9`  | context `:66-70`            | height of the pool top not obtainable                               |
| `transaction10` | tx `:76-80`, `:89-93`, `:189-193`, `:236-240` | pool block transition, unvalidation or pool top write failed |
| `transaction11` | tx `:95-96`, `:245-246`; context `:89-93`, `:235-236`, `:366-367`, `:395-396`; submit `:596-597`; compact `:156-160` | pool context sweep failed |
| `pooling_disabled`, `insufficient_fee`, `empty_package`, `duplicate_transaction`, `missing_previous_output`, `database::error::pool_limit`, consensus codes | submit `:110-298` | set rejections returned to the submitter |
| `duplicate_block`, `pooling_disabled`, consensus codes | compact `:77-183` | compact fill results returned to the protocol |
| `estimate_disabled`, `estimate_premature`, `estimate_false` | `chaser_transaction_query.cpp:319-360`, `:408-418` | estimate and projection results returned to the caller, not faults |

All `transactionN` except `transaction5` are faults. Store write codes
from `set_code` are faulted and returned (submit `:577-578`, compact
`:173-177`, `:248-249`), as are coverage codes other than `pool_limit`
(submit `:475-476`) and compaction codes other than `not_coalesced`
(context `:213-220`). Store read failures in candidates, relay, arrivals,
revalidation, templates, projections and queries are faulted as
`database::error::integrity`. A template fault is returned to
`chaser_template` (doc 12 §3.3).

---

## 9. Coupling diagram

```mermaid
flowchart LR
    TIN["protocol_transaction_in_106"] -- "submit_announced(txs, slot)" --> TX[chaser_transaction]
    SRV["server RPC"] -- "submit(txs, test), estimate, pool queries" --> TX
    HIN["protocol_header_in_70014"] -- "submit_compact(txs, links, link)" --> TX
    BIN["protocol_block_in_31800 / chaser_header"] -- "archive_block" --> TX
    PEER["protocol_peer"] -- "reserve/activate/release_relay,\nset_relay_rate, set_relayed" --> TX
    CNF[chaser_confirm] -- "chase::organized / reorganized / block" --> TX
    TPL[chaser_template] -- "build_template, pool_generation" --> TX

    TX -- "chase::relay (tx, slots)" --> TOUT["protocol_transaction_out_106"]
    TX -- "chase::transaction (link)" --> SVC["server protocols"]
    TX -- "chase::block_settled (link)" --> TPL
    TX -- "chase::block_settled (link)" --> SNP[chaser_snapshot]
    TX -- "chase::checked (h)" --> CHK[chaser_download]
    TX -- "chase::checked (h)" --> VAL[chaser_validate]
    TX -- "chase::unchecked (link)" --> HDR[chaser_header]

    TX -.->|"reads: to_duplicates, is_witness_match, get_tx_state, is_pooled,\nis_confirmed_tx, get_transaction, get_context, to_transactions,\npopulate_with_metadata, get_scan_start, get_latch_tx, pool.get_pool_candidate,\npool.get_pool_coverage, pool.get_pool_template, pool.get_pool_projection,\npool.get_pool_arrivals, pool.get_block_arrivals, pool.get_pooled_ancestry"| STORE[(query)]
    TX -.->|"writes: set_code (tx, block), pool.set_pooled, set_silent, set_pooling,\npool.set_pool_block, pool.set_pool_unvalidated, pool.set_pool_context,\npool.set_pooled_contexts, set_pool_top, pool.compact,\nset_scan_starts, set_block_unconfirmable"| STORE
```

---

## 10. Spec view

```
chaser_transaction : Process
  state: pool_ctx : Context, top : Link, pooling ∈ 𝔹, scanning ∈ 𝔹, due ∈ 𝔹,
         validating : Set(Hash), waiting : Seq(Set), projection (cache),
         arrivals (cache), marks : Row → Slots, rates : Slot → Rate
  inputs:  chase::{organized, block, reorganized, stop}
           submit(txs, test), submit_announced(txs, slot),
           submit_compact(txs, links, link), archive_block(block, link),
           build_template(), estimate(target, mode), get_projection(count),
           pool queries, relay slot calls
  outputs: chase::{transaction, relay, checked, unchecked, block_settled};
           handler codes, templates, rates, projections
  effects: tx archival, pool rows and transitions, silent rows,
           block association, scan starts, compaction
```

Safety: Pool-Validate-1 (every counted row is valid under a context
sufficient for the next block); Pool-Suffice-1; Pool-Coverage-1 (a
conflict enters only by paying for the component); Pool-Compact-1
(association after archival, in order); Pool-Compact-3; Pool-Reorg-1;
Pool-Estimate-1; Pool-Relay-1. Liveness: pooling resumes on the first
bump after the chain becomes current; waiting sets re-enter on every
completion; scan maps and revalidations complete or fault.

---

## 11. Notes for the formal model

- Strand-confined except set validation, revalidation and the scan map,
  which read under a captured context and report back by post, and
  `archive_block`, which writes off the strand only while the pool is
  closed.
- The pool is a store index ("pooled under context C"); model it as a
  set of (tx, context, arrival, cell) rows with the latch as a one-way
  flag. Conflicting rows coexist; the projection and coverage choose
  among their outcomes.
- The compact fill is the only place where a block is archived by a
  path other than the download protocol; its `checked` obligation is the
  same as doc 06 §8.3-1.
- Templates and estimates read the pool and write nothing; the
  projection cache can be modelled away (Pool-Estimate-1).

---

## Cross-references

- [`01-event-bus`](event-bus) §2.3, §2.6
- [`04-chaser-validate`](validation-chaser) §4.2 (pooled block path)
- [`05-chaser-confirm`](confirmation-chaser) §8 (organized/reorganized
  ordering)
- [`07-header-protocols`](header-protocols) §4 (compact fill)
- [`10-tx-protocols`](transaction-protocols) (submitters and relay)
- [`12-periphery-chasers`](periphery-chasers) §1 (`chaser_snapshot`
  consumes `block_settled`), §3 (`chaser_template` consumes
  `block_settled` and requests templates)
