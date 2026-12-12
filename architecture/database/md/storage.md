# 04 — Storage

> Companion to [`02-primitives`](primitives) and [`06-queries`](queries).
>
> Heads and bodies sit on the `storage` interface
> (`memory/interfaces/storage.hpp:31-153`), implemented by
> `mmap<Widths...>` (`memory/mmap.hpp:43-572`): one memory-mapped file, or
> a multi-record aggregate of several files that share one size and one set of
> locks (`memory/mmaps.hpp`).

---

## 1. Sizes

Each storage keeps a chain of sizes as atomics (`memory/mmap.hpp:457-459`,
`:519-520`):

```
settled ≤ frontier ≤ logical ≤ capacity ≤ file
```

| Size | Meaning |
| ---- | ------- |
| logical  | Bytes allocated to rows. This is what `size()` reports and what a head records as the body count. |
| frontier | End of the contiguous run of rows whose writes have completed. |
| settled  | Rows flushed and moved to a read-only file mapping (staged bodies only). |
| capacity | Mapped and usable without a remap. |
| file     | Bytes reserved on disk. |

> **Invariant (Storage-1).** The size chain is monotone in that order at
> every observable point (`impl/memory/mmap.ipp:206-241`).

### 1.1 Allocation and growth

`allocate(count)` claims rows by a compare-exchange on `logical` while
the claim fits in capacity, which is the common case and takes no lock
(`impl/memory/mmap_storage.ipp:484-497`). A claim past capacity takes the
growth mutex (one grower at a time), then the remap lock exclusively, and
grows (`:499-525`).

Growth targets `required × (1 + rate/100)` (default rate 5%). Staged maps
grow by at least a chunk of `min(256 MiB, RAM/256)` within the file's
provisioned extent (`impl/memory/mmap.ipp:138-178`). If the disk refuses
the target, the surplus is halved toward the exact requirement before
giving up (`impl/memory/mmap_private.ipp:164-198`).

---

## 2. The remap lock

Growing a map can move it, which invalidates every pointer into it. Each
storage therefore has a shared mutex over its mapping
(`memory/mmap.hpp:468-470`):

- Every read and write goes through an **accessor** (`memory`), which holds
  the shared side for its lifetime and bounds access at the logical size
  (`memory/accessor.hpp:28-34`, `impl/memory/mmap_dispatch.ipp:107-131`).
- Growth, unload, reload and shrink take the exclusive side.

Accessors are short-lived: a query takes one, reads or writes a row, and
releases it. A table iterator holds one for its life, which is why writing
to the same table while iterating it will deadlock
(`impl/query/query.ipp:49-56`).

> **Invariant (Storage-2).** No pointer into a storage outlives the shared
> lock under which it was obtained, except the unguarded `get_raw` used
> for fixed-size heads that never remap and for rows read under an
> accessor already held on the same storage
> (`impl/memory/mmap_dispatch.ipp:90-104`).

---

## 3. Mapping modes

| Mode | Platform | Used by | Behaviour |
| ---- | -------- | ------- | --------- |
| native  | Windows (all storages) | — | File-backed shared mapping. Flush is `FlushViewOfFile` and `FlushFileBuffers` (`src/memory/mman.cpp`). A background reader touches head pages to keep them resident (`impl/memory/mmap_native.ipp:231-281`). |
| staged  | Linux, macOS | bodies | Writes land in anonymous memory and are written to the file with `pwrite` at flush, then the flushed range is remapped read-only from the file (settled). A worker settles and evicts under memory pressure; writers are throttled at the staging bound (`impl/memory/mmap_body.ipp`). |
| managed | Linux, macOS | heads | An anonymous copy of the head with a dirty-page bitmap. Dirty pages are written back lazily and at flush (`impl/memory/mmap_head.ipp`). |
| shared  | Linux, macOS | the strong, envelope, pool_index and spends_index heads; the rig and worker bodies | A file-backed shared mapping (`impl/store/store.ipp:76`, `:106`, `:128-135`). |

Bodies are staged because they are append-only, and heads stay resident
because they update in place. [`05-memory`](memory) describes each mode. The strong head is the exception: it is
appended in tx order and goes cold behind its top, so it maps its file
and its pages can be dropped (`store.hpp:504-506`). Rig rows are updated
in place, so the rig and worker bodies map their files
(`store.hpp:413-420`). Compaction maps a staged body shared while it moves
rows, then stages it again (`restage`,
`impl/memory/mmap_storage.ipp:277-315`).

---

## 4. Disk full and faults

A storage has two error states (`memory/mmap.hpp:455-460`):

- **space**: the bytes a refused growth needed. Set when the free-space
  probe leaves less than the configured disk headroom or `fallocate`
  returns `ENOSPC`; the map stays loaded
  (`impl/memory/mmap_private.ipp:164-198`, `:264-333`).
- **fault**: the first unrecoverable error code, latched. Any other
  resize or map failure sets it and unmaps.

At the query level, `is_full()` is space without fault, and `get_code()`
reports `disk_full` before any fault (`impl/query/query.ipp:117-139`).

Recovery from disk full is `store::reload()`: it takes the transactor
exclusively, marks the store dirty if any storage was full, and reloads
every storage, which clears space
(`impl/store/store_reload.ipp:29-127`, `impl/memory/mmap_storage.ipp:153-164`).
The node drives this from `chaser_storage` once space is freed.

> **Invariant (Storage-3).** A refused allocation publishes nothing:
> `logical` is not advanced, so no row exists past the last successful
> claim.

---

## 5. The transactor and store lifecycle

Every query write holds the store's **transactor**, the shared side of a
timed mutex (`store.hpp:47`, `impl/store/store.ipp:387-391`). Lifecycle
operations take it exclusively, so they run only between writes: create,
open, migrate and restore with `try_lock`; close, snapshot, reload and
trim by waiting, raising `wait_lock` events while they wait.

```mermaid
stateDiagram-v2
    [*] --> closed
    closed --> closed: migrate
    closed --> open: create / open
    closed --> open: restore (flush.lock present)
    open --> open: snapshot, reload, trim, compact, reconfigure
    open --> closed: close (no fault), flush.lock removed
    open --> faulted: close (fault), flush.lock kept, fault.lock set
```

- **open** takes the process lock (an OS file lock), refuses a store
  with `fault.lock`, and creates `flush.lock`, which exists only while the
  store is open (`impl/store/store_open.ipp:28-140`, `locks/flush_lock.hpp`).
  It loads the envelope before any table and fails unless the stored
  schema is the compiled schema (`impl/store/store_open_load.ipp:50-64`).
  Stored bucket counts and filter k override configuration. Once every
  table verifies, it compacts the pool (§6.2); a failed compaction leaves
  `flush.lock`.
- **migrate** runs on a closed store. It steps the stored envelope from a
  migratable schema to the compiled one, migrating the tables each step
  changes, purges the snapshots, and rewrites the envelope. A failure once
  the store is changed leaves `fault.lock` and `flush.lock`
  (`impl/store/store_open.ipp:184-320`).
- **reconfigure** brings the stored soft forks to those configured,
  re-evaluating the affected block states. It holds `fault.lock` while it
  changes the store (`impl/store/store_reconfigure.ipp:32-78`).
- **close** writes each table's body count into its head, unloads and
  closes every storage, and removes `flush.lock` only if no storage
  faulted; a fault sets `fault.lock` instead
  (`impl/store/store_close.ipp:30-110`).
- A `flush.lock` found at open means the store was not closed cleanly, and
  only **restore** will open it. A `fault.lock` is refused by open,
  migrate and restore.

---

## 6. Snapshot and restore

A snapshot is the heads alone. Bodies are flushed in place and never
copied; each head records its body's count, and restore truncates every
body back to that count. The pool and rig tables are not in the
snapshot.

```mermaid
sequenceDiagram
    participant S as store
    participant B as bodies
    participant H as heads
    participant D as directories
    S->>S: lock transactor (exclusive)
    S->>B: flush (msync or pwrite, then fsync)
    S->>H: backup, body count into each head
    S->>D: clear temporary
    S->>D: primary renamed to secondary
    S->>D: dump heads from RAM to temporary
    S->>D: temporary renamed to primary
    S->>D: delete secondary
```

Sources: `impl/store/store_snapshot.ipp:29-80`,
`impl/store/store_backup.ipp:29-127`, `impl/store/store_dump.ipp:30-80`.

Heads are written from memory, not copied as files, so the snapshot does
not depend on the head files having been flushed. Each rotation step is a
rename, so at every instant at least one complete snapshot exists in
`primary` or `secondary`.

**Restore** (`impl/store/store_restore.ipp:29-258`) requires the
`flush.lock` left by an unclean close, and no `fault.lock`. It replaces
`heads/` with `primary` (or `secondary`, or recreates the store if neither
exists), creates empty pool and rig heads, opens, and for each snapshotted
table verifies its head and truncates its body to the recorded count. The
batch tables are dropped, and the pool and rig tables are created empty
with no pool top.

> **Invariant (Snapshot-1).** Restore yields a state that was reachable at
> the snapshot: every row a restored head publishes was fully written and
> flushed before the head was dumped, because bodies are flushed first
> and are append-only (Body-1).

> **Invariant (Snapshot-2).** The snapshotted headmaps (candidate,
> confirmed, strong, state, envelope) have no body; their content is
> restored with the heads (`primitives/headmap.hpp:31-37`).

### 6.1 Trim

`trim()` requires the candidate and confirmed chains to coincide
(`is_coalesced`). Under the exclusive transactor it clears the prevout
head, snapshots with a zero body count for prevout, prevalid and
presilent, truncates the prevout body, and shrinks the prevout and batch
bodies to reclaim disk (`impl/store/store_trim.ipp:29-123`). The pool
tables are untouched.

### 6.2 Compaction

Pool compaction drops the pool records that cannot confirm
(`impl/store/store_compact.ipp:45-144`). It runs at open, in full, unless
the pool top is the confirmed top (`:33-43`). The node also runs it
through `pool.compact` after it applies a block to the pool, on a
coalesced chain, with the `compactor_ratio` setting
(`pool.compactor_ratio`, default 10): it compacts only if the rows it
would drop are at least that percentage of the pool
(`impl/query/tx_pool/tx_pool_index.ipp:27-41`).

- When the pool top is the confirmed top, rows are retained by their
  `pool_index` cells: a row is dropped if its cell is a boundary, or
  absent for a lost cause (rivaled, conflicted or purged), or if it spends
  a pooled parent dropped other than as a boundary (`retain_cells`,
  `impl/store/store_compact.ipp:179-225`).
- Otherwise the first record of each tx is retained if the tx is not
  confirmed, every unconfirmed ancestor is pooled, and no confirmed tx
  spends a point of it or of its unconfirmed ancestry (`retain_pool`,
  `is_retained`, `impl/store/store_compact.ipp:146-286`).
- Kept records and their spends runs move down over dropped ones in
  order; the pool head is cleared and each record committed at its new
  row; pool and spends are truncated to the kept counts; wtxid is rebuilt
  from the id columns, and pool_index and spends_index from the pool
  (`impl/store/store_compact.ipp:288-399`,
  `impl/query/tx_pool/tx_pool_index.ipp:43-118`).
- With nothing to drop, a pool whose top is not the confirmed top has
  pool_index and spends_index rebuilt.

The pool and spends bodies are mapped shared for the move and staged
again after it, which reclaims disk to the logical extent. A failure
leaves the pool undefined.

Rig compaction (`compact_rigs`, `impl/store/store_compact.ipp:401-552`)
keeps each rig that is active and connected, each worker of a kept rig,
and the newest `limit` shares of kept workers. Kept rows move down in row order, each rig and worker
committed to its cleared head under its key. The node runs it through
`rig.compact` every `mine.compactor_blocks` organized blocks, with limit
`mine.maximum_shares`.

Both compactions require that nothing reads the tables they move. Each
query member tries its compaction mutex exclusively and skips the
compaction while readers hold it
(`impl/query/tx_pool/tx_pool_index.ipp:36-38`,
`impl/query/rig_pool/rig_pool_writer.ipp:143-145`).

---

## 7. Dirty

`dirty` means the archive may hold a point spent more than once, so
tx archival must detect duplicates ([`06 §2.1`](queries)). It is set at
open when the header table holds more than genesis, by a candidate pop
(reorganization), by `set_pooling`, and by a reload after disk full
(`impl/store/store_open_load.ipp:210-212`, `impl/store/store.ipp:317-341`,
`impl/store/store_reload.ipp:43-47`, `impl/query/height.ipp:66`). While
clean, archival of a bypassed (milestone or checkpoint) block skips the
duplicate search (`impl/query/archive/chain_writer.ipp:233-271`).

---

## 8. Locking

Progress is classified by the standard non-blocking definitions. An
operation is **wait-free** if it completes in a bounded number of its own
steps, and an algorithm is **lock-free** if, run long enough, some thread
always makes progress, whatever the scheduling of the others. Code in
which a thread can wait on another is **blocking**, and for blocking code
the property that matters is **deadlock-freedom**. Non-blocking guarantees
hold whatever the scheduler does; blocking guarantees assume that every
thread keeps being scheduled, so that a lock holder eventually releases.

| | Non-blocking (no scheduler assumption) | Blocking (fair scheduling) |
| --- | --- | --- |
| Every thread progresses | wait-free | starvation-free |
| Some thread progresses | lock-free | deadlock-free |
| Progress only when running alone | obstruction-free | — |

Two things do not affect the classification. A lock that only provides an
atomic read or write of one value is a primitive, interchangeable with an
atomic. A join on the parts of one operation (a parallel query fanned out
over the pool) blocks only the thread that started it. A lock counts when
it is held across steps of an algorithm while independent operations wait
on it.

### 8.1 Non-blocking

| Mechanism | Progress | Source |
| --------- | -------- | ------ |
| Head reads (hash cells, array buckets, headmap cells) | wait-free | `impl/primitives/hashhead.ipp:328-357`, `arrayhead.ipp:142-178`, `headmap.ipp:153-220` |
| Headmap push (single writer, published by size) | wait-free | `impl/primitives/headmap.ipp:297-338` |
| Hash head push | lock-free | `impl/primitives/hashhead.ipp:360-412` |
| Headmap `set` (`state` merge and clear, `strong` replace) | lock-free | `impl/primitives/headmap.ipp:380-462` |
| `allocate` within capacity | lock-free | `impl/memory/mmap_storage.ipp:484-497` |
| Staged write completion (extent `claim_`) | lock-free | `impl/memory/mmap_extent.ipp:146-183` |

Each lock-free step is a compare-exchange loop in which a failed exchange
means another thread's exchange succeeded.

Parallel queries fan out through standard library algorithms under a
parallel execution policy (`std::for_each`, `transform`,
`transform_reduce`, `reduce`, `sort`, `all_of`), whose join blocks only the
initiating thread. The one other fan-out is the unspent output set
commitment, which pipelines its sequential hash fold on a dedicated thread
beside the parallel bucket fill (`impl/unspent/unspent_serial.ipp:59-101`);
it is likewise joined within the one operation.

### 8.2 Blocking

**Memory map.** These locks are private to one storage (`mmap`) and
contend only among accessors of that storage.

| Lock | Held across | Waiters | Source |
| ---- | ----------- | ------- | ------ |
| Remap lock (exclusive side) | growing a storage's mapping | every accessor of that storage | `memory/mmap.hpp:468-470`, `impl/memory/mmap_storage.ipp:417-442`, `:499-525`, `impl/memory/mmap_dispatch.ipp:33-62` |
| Growth mutex | the growth of one storage | other writers that need growth | `memory/mmap.hpp:464-466` |
| Extent ring mutex | ring maintenance and a staged claim | other staged writers of that body | `impl/memory/mmap_extent.ipp:188-241` |
| Restore mutex | restoring a released head segment | head writers and the head worker | `impl/memory/mmap_head.ipp:574`, `:656` |

The write throttle parks a staged writer until the settle worker has
written to disk (`impl/memory/mmap_body.ipp:186-203`). That is a wait on
I/O, not on another thread's progress.

**Store and query.** These locks are taken by queries and lifecycle
operations.

| Lock | Held across | Waiters | Source |
| ---- | ----------- | ------- | ------ |
| Candidate reorganization mutex | a candidate pop | candidate height readers (fork, sequence queries) | `query.hpp:1392`, `impl/query/height.ipp:69`, `impl/query/consensus/consensus_forks.ipp:53`, `:106`, `:126`, `:182`, `impl/query/sequences.ipp:41` |
| Confirmed reorganization mutex | a confirmed pop | confirmed height readers (fork, sequence queries) | `query.hpp:1393`, `impl/query/height.ipp:126`, `impl/query/consensus/consensus_forks.ipp:54`, `:107`, `:153`, `impl/query/sequences.ipp:62` |
| Pool compaction mutex (exclusive side) | a pool compaction | pool readers off the pool strand | `query/tx_pool.hpp:378`, `impl/query/tx_pool/tx_pool_index.ipp:36-38` |
| Rig compaction mutex (exclusive side) | a rig compaction | rig readers off the writer's thread | `query/rig_pool.hpp:110`, `impl/query/rig_pool/rig_pool_writer.ipp:143-145` |
| Transactor (exclusive side) | create, open, migrate, restore, snapshot, trim, reload, close | all writers | `store.hpp:440`, §5 |

These locks are extremely low frequency and contention. Readers and writers take
only their shared sides, which do not contend with each other. The
reorganization mutexes are taken exclusively only by a chain pop, which
occurs only in a reorganization. The compaction mutexes are taken
exclusively only by a compaction, which tries them and skips if readers
hold them. The transactor is taken exclusively only by:

- create, open, migrate and restore, which only try the lock, before any
  writer exists (`impl/store/store_create.ipp:31`, `store_open.ipp:34`,
  `:195`, `store_restore.ipp:31`); open compacts the pool under the same
  hold;
- snapshot (`impl/store/store_snapshot.ipp:32`);
- trim, which snapshots under the same hold (`impl/store/store_trim.ipp:34`);
- reload after disk full (`impl/store/store_reload.ipp:32`);
- close (`impl/store/store_close.ipp:33`).

**Files.** Three file locks guard the store directory, not threads. All
are only tried, never waited on.

| Lock | Taken | Released | Purpose | Source |
| ---- | ----- | -------- | ------- | ------ |
| Process lock (`process.lock`) | create, open, migrate, restore | close, migrate | an exclusive OS file lock, so one process opens the store | `locks/interprocess_lock.hpp`, `impl/store/store_open.ipp:37`, `store_close.ipp:94` |
| Flush lock (`flush.lock`) | create, open, migrate | close, if no storage faulted; migrate, unless it failed after changing the store | a sentinel whose presence at open marks an unclean close, which only restore accepts | `locks/flush_lock.hpp`, `impl/store/store_open.ipp:50`, `store_close.ipp:103`, `store_restore.ipp:48` |
| Fault lock (`fault.lock`) | close with a fault; migrate and reconfigure while they change the store | migrate and reconfigure, on success | a sentinel whose presence refuses open, migrate and restore | `locks/flush_lock.hpp`, `impl/store/store_open.ipp:43`, `store_close.ipp:97-101`, `store_restore.ipp:40`, `store_reconfigure.ipp:60-75` |

### 8.3 Deadlock-freedom

By design every blocking lock is a leaf or is taken in a fixed order:

- The extent ring, restore and reorganization mutexes acquire no lock while
  held. The restore mutex is taken after the shared remap lock, by writers
  and by the head worker alike.
- Growth takes the growth mutex, then the remap lock exclusively, and holds
  no accessor while doing so.
- The fork queries take the candidate mutex before the confirmed mutex,
  both shared; a pop takes one exclusively.
- Lifecycle operations take the transactor exclusively only between
  writes; a writer holds its shared side only for the duration of a write.
- A compaction only tries its compaction mutex.

> **Invariant (Storage-4).** No accessor or iterator on a storage is held
> while allocating on that storage. Growth waits for every accessor of the
> storage to release, so an accessor held across an allocation on the same
> storage deadlocks against it (`impl/memory/mmap_storage.ipp:438-442`,
> `impl/query/query.ipp:49-56`).

This is the one rule deadlock-freedom depends on, and it binds only code
inside the store. The query interface exposes no accessor or iterator
(the accessor sets are protected, `query.hpp:1313-1334`), so no caller can
hold one across a write. The store is deadlock-free for any use of its
public interface.

Starvation-freedom is not claimed: the shared mutexes make no fairness
guarantee.

---

## Cross-references

- [`06-queries`](queries) — the writes these locks protect
- [Node periphery chasers](../node/periphery-chasers.html) —
  `chaser_snapshot` and `chaser_storage`, which drive snapshot and reload
