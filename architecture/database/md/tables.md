# 03 — Tables

> Companion to [`02-primitives`](primitives) and [`06-queries`](queries).
>
> Each table is declared in `tables/<category>/<name>.hpp` with its schema
> in `tables/schema.hpp`. The store owns them (`store.hpp:530-573`) and
> binds them to storages and settings (`impl/store/store.ipp:41-198`).
> Schema version `{4,0,39,0}` (`tables/schema.hpp:86`).

---

## 1. Relations

Arrows are foreign keys (navigation), labelled with the field that holds
the link. Dotted arrows are searches through a hash head, labelled with the
search key. Headmaps are indexed by the link of the table they annotate.

```mermaid
flowchart LR
    hash(["block hash"]) -.-> header
    txid(["txid"]) -.-> tx
    point(["spent point"]) -.-> ins
    script(["script hash"]) -.-> outs
    witness(["wtxid"]) -.-> wtxid

    header -- parent_fk --> header
    candidate -- header_fk --> header
    confirmed -- header_fk --> header
    state -. "indexed by\nheader link" .- header
    txs -. "indexed by\nheader link" .- header
    txs -- "tx_fks" --> tx
    strong -. "indexed by\ntx link" .- tx
    strong -- header_fk --> header
    tx -- point_fk --> ins
    tx -- outs_fk --> outs
    ins -- "sequence.input_fk" --> input
    ins -- "sequence.tx_fk" --> tx
    outs -- "puts.output_fk" --> output
    output -- parent_fk --> tx
    wtxid -. "aligned by\npool link" .- pool
    tx -. "tx link" .-> pool
    pool -- "edges.spends_fk" --> spends
    spends -- parent_fk --> tx
    share -. "worker key" .-> worker
    worker -. "rig key" .-> rig
    share -- header_fk --> header
```

Reading a block: `header` by hash, `txs` at the header link, then each
`tx`, whose `point_fk` and `outs_fk` are the first of its contiguous
`ins` and `outs` rows (`ins_count`, `outs_count` give the extent). Each
`ins` row leads to the `input` (script and witness) and each `outs` row
to the `output` (value and script).

> **Invariant (Table-2).** A transaction's `ins` and `outs` rows are
> contiguous and allocated before the tx row is written, so `point_fk`
> and `outs_fk` with the two counts determine them exactly
> (`impl/query/archive/chain_writer.ipp:174-220`).

---

## 2. Archive tables

| Table  | Map / head | Link | Key | Row | Fields |
| ------ | ---------- | ---- | --- | --- | ------ |
| header | hash_map, cell 4 | 3 / 23 | block hash | 79 (+35 index) | ctx flags 4, ctx height 3, ctx mtp 4, parent_fk 3, version 4, timestamp 4, bits 4, nonce 4, merkle root 32, work 16, flags 1 |
| tx     | hash_map, cell 4 | 4 / 31 | txid | 28 (+36 index) | light 3 (coinbase bit 23), heavy 3 (pruned bit 23), locktime 4, version 4, ins_count 3, outs_count 3, point_fk 4, outs_fk 4 |
| ins    | hash_maps, cell 8 | 4 / 32 | point (hash 32, index 3) | point 39, sequence 13 | point: next 4 + key 35. sequence: sequence 4, input_fk 5, tx_fk 4 |
| outs   | hash_maps, cell 4 | 4 / 32 | script hash (search, 0 bytes) | address 4 (or 0), puts 5 | address: next link. puts: output_fk 5 (excluded bit 39) |
| txs    | array_map slab | 5 / 40 | header link | ≥ 12 | light 3 (interval bit 23), heavy 3 (pruned bit 23), count 2, tx_fk × count, optional interval hash 32 |
| input  | no_map slab | 5 / 40 | — | ≥ 2 | script (prefixed), witness (prefixed) |
| output | no_map slab | 5 / 39 | — | ≥ 6 | parent tx_fk 4, value varint, script (prefixed) |

Sources: `tables/archives/*.hpp`, `tables/schema.hpp:123-322`.

- **header** stores the chain context (flags, height, median time past)
  computed at archival, so validation does not recompute it from ancestors.
  `work` is the low-order bytes of the header's proof.
- **ins** is the spent-point index and the per-input navigation in one
  table. A null point's index is terminal, so coinbase inputs carry no
  real point and land in bucket zero.
- **outs** stores no key bytes. With the address index enabled, a bucket
  is selected by the output's script hash and each candidate is verified
  against the output's script (`tables/archives/output.hpp:129-149`). With
  it disabled the keyed record is unbacked (width 0) and only `puts` is
  stored (`tables/archives/outs.hpp:277-291`).
- **txs** is written once per block, after the header and every tx are
  archived. Its presence is the block's association
  ([`06 §2.3`](queries)).

---

## 3. Index tables

| Table | Map / head | Link | Indexed by | Cell / row | Content |
| ----- | ---------- | ---- | ---------- | ---------- | ------- |
| candidate | head_map | 3 / 23 | height | 4 | header_fk |
| confirmed | head_map | 3 / 23 | height | 4 | header_fk |
| strong    | value_map | 4 / 31 | tx link | 4 | header_fk with "positive" bit 23 |
| state     | value_map | 3 / 24 | header link | 1 | `block_state` flags |
| duplicate | hash_map, cell 4 | 3 / 24 | point | 38 (key only) | none |
| wtxid     | hash_map, cell 4 | 4 / 32 | wtxid (search, 0 bytes) | 4 | next link; row aligned with pool |
| scan      | arraymaps | 4 / 32 | header link | identity 4, point 33, outputs 7 | tx_fk; tweak point; first prefix + count |
| scan_prefix | no_map | 4 / 32 | — | 8 | output key prefix |

Sources: `tables/indexes/*.hpp`, `tables/schema.hpp:324-553`.

- **candidate** and **confirmed** are the two chains. Push and truncate
  change only the head's logical size ([`06 §4`](queries)).
- **strong** associates each tx with the block that makes it strong, so
  confirmation of a spend is a cell read, not a search. A zero cell is a
  negative association, so an unset tx is never strong
  (`tables/indexes/strong.hpp:30-77`).
- **state** holds `associated`, `valid`, `confirmable`, `unconfirmable`,
  `milestoned`, `checkpointed`, `scanned` and `filtered`
  (`types/block_state.hpp:28-56`), updated atomically by merge and clear.
- **duplicate** is the set of points spent by more than one archived tx,
  written at archival when a point push collides with an existing spender
  (`impl/query/archive/chain_writer.ipp:239-261`). Absence from it proves
  a point has a single spender, so conflict detection for every other
  point is a filter test (`consensus/consensus_prevouts.ipp:205-238`).

---

## 4. Cache tables

| Table | Map / head | Link | Row | Content |
| ----- | ---------- | ---- | --- | ------- |
| prevout | array_map slab, by header link | 5 / 40 | ≥ 6 | conflict count, conflict tx_fks, then per spend: parent tx_fk 4 (coinbase bit 31), sequence 4 |
| pool | hash_maps, cell 4 | 4 / 32 | time 12, id0..id3 8 each, totals 16, edges 8, flags 4, heights 4, medians 4 | key: tx link 4. time: arrival 4. id0..id3: witness hash lanes. totals: fee 8, weight 4, sigops 4. edges: spends_fk 4, inputs 4. flags, heights, medians: validation context |
| spends | no_map | 4 / 32 | 4 | parent tx_fk (coinbase bit 31), per pooled input |
| pool_index | head_maps, by pool link | 4 / 32 | cells 4, children 4 | state and component label of the row; first input spending the row |
| spends_index | head_maps, by spends link | 4 / 32 | rows 4, siblings 4, rivals 4 | pool row the input spends; next input spending the same row; next input spending the same point |
| ecdsa0, ecdsa1 | nomaps | 4 / 32 | 6 / 32 / 33 / 64 | identity, digest, key, signature |
| schnorr0, schnorr1 | nomaps | 4 / 32 | 3 / 32 / 32 / 64 | identity, digest, x-only key, signature |
| silent0, silent1 | nomaps | 4 / 32 | 4 / 33 / 32 / 7 | tx_fk, sum, hash, outputs |
| silent{0,1}_prefix | no_map | 4 / 32 | 8 | output key prefix |
| prevalid0, prevalid1 | no_map | 3 / 23 | 3 | header_fk pending batch validation |
| presilent0, presilent1 | no_map | 3 / 23 | 3 | header_fk pending silent batch |
| rig | hash_map, cell 4 | 4 / 32 | 76 (+8 index) | key: rig id 4. rejected 4, connected 4, active 1, flags 1 (service, transport), extranonce size 1, extranonce 16, client 31, address 16, port 2 |
| worker | hash_map, cell 4 | 4 / 32 | 100 (+12 index) | key: worker id 8. rig id 4, address type 1, address hash 32, name 63 |
| share | no_map | 4 / 32 | 20 | worker id 8, target 4, time 4, outcome 1, header_fk 3 |
| envelope | headmap slab | 2 / 16 | — | the store envelope |

Sources: `tables/caches/*.hpp`, `tables/schema.hpp:364-661`.

- **prevout** caches, per block, the parent tx and sequence of every
  spent output, and the txs that conflict with it, so confirmation reads
  one row instead of one search per input ([`06 §5`](queries)).
- **pool**, **spends** and **wtxid** are the transaction pool index over
  archived transactions; a pooled tx is archived exactly like a
  confirmed one ([`06 §6`](queries)). The pool's keyed record holds only
  the arrival time; every other field is a column aligned with its row.
  **pool_index** and **spends_index** are head-only columns aligned with
  the pool and spends rows, updated in place. Compaction moves the pool
  and spends rows and rebuilds wtxid and both indexes
  ([`04 §6.2`](storage)).
- **rig**, **worker** and **share** record the mining rigs of each
  channel, their workers, and their accepted shares and found blocks
  (`tables/caches/rig.hpp`). A worker refers to its rig and a share to its
  worker by key, as compaction moves rows. A rig's rejected, connected
  and active cells are updated in place.
- The pool and rig tables are not in the snapshot; restore creates them
  empty ([`04 §6`](storage)).
- The **batch** tables come in two banks so one can be filled while the
  other is verified. Each is truncated to zero when its batch completes,
  and all are dropped at restore.

### 4.1 Envelope

The envelope is a single slab element, written at create and read at open
(`tables/envelope.hpp:31-212`, `src/tables/envelope.cpp`). Stored values
govern the store; configuration is consumed only at creation.

| Group | Content |
| ----- | ------- |
| schema | version, 4 × u32; open requires the compiled schema, and `migrate` brings a migratable schema (`{4,0,30,0}` or later) to it |
| system | network, fork flags, subsidy, retarget and timing parameters, BIP9 deployments, activation heights and thresholds, top checkpoint, milestone, signet challenge |
| database | interval depth; bucket counts for header, ins, outs, tx, duplicate, pool, wtxid, rig, worker; filter k for header, ins, outs, tx, duplicate, pool, wtxid |
| network | limited_blocks, provide_filters |
| node | require_witness, silent_start_height (`max_uint32` = disabled) |
| state | pooling, scan_frontier, latch_tx, pool_top, fork activations (rewritten in place by `set_pooling`, `set_pool_top`, `set_activation`) |

---

## 5. Optional tables

| Table | Map / head | Link | Row | Content |
| ----- | ---------- | ---- | --- | ------- |
| filter_bk | array_map, by header link | 3 / 24 | 64 | BIP157 filter hash 32, filter header 32 |
| filter_tx | array_map slab, by header link | 5 / 40 | ≥ 1 | BIP158 filter, varint length prefixed |

Filters are enabled by `provide_filters` in the envelope
(`impl/query/extent.ipp:330-334`), and their tables are created empty
without it. The address search is enabled when
`outs` has buckets (`extent.ipp:323-328`). Silent-payment scanning is
enabled by `silent_start_height` in the envelope (`extent.ipp:336-340`),
and the scan table is created empty without it.

---

## 6. Hash heads and their filters

| Table | Buckets setting | Cell | Link bits | Filter bits | k max |
| ----- | --------------- | ---- | --------- | ----------- | ----- |
| header | `header` | 4 | 23 | 9 | 9 |
| ins | `ins` | 8 | 32 | 32 | 12 |
| duplicate | `duplicate` | 4 | 24 | 8 | 8 |
| tx | `tx` | 4 | 31 | 1 (off) | — |
| outs | `outs` | 4 | 32 | 0 | — |
| pool | `pool` | 4 | 32 | 0 | — |
| wtxid | `wtxid` | 4 | 32 | 0 | — |
| rig | `rig` | 4 | 32 | 0 | — |
| worker | `worker` | 4 | 32 | 0 | — |

The two point filters carry the load: archival of an input in a dirty
store asks whether its point is already in `ins`, and building a block's
prevout cache asks whether each of its points is in `duplicate`. Nearly
all of these answers are "no", and the filter gives them without touching
the body ([`02 §2.1`](primitives)).

![Hash head cells of the store](figures/hash-cells.png)

---

## Cross-references

- [`02-primitives`](primitives) — the templates behind each map type
- [`06-queries`](queries) — how the tables are written and read
