# 10 — Transaction Protocols

> Companion to [`06-sessions-and-protocols`](sessions-and-protocols),
> [`08-block-out-protocols`](block-out-protocols) and
> [`11-chaser-transaction`](transaction-chaser).
>
> The transaction protocols relay unconfirmed transactions between the
> pool (`chaser_transaction`) and peers. Each direction is a ladder of
> levels, each inheriting the one below:
>
> | Direction | 106 | 60002 (BIP35) | 70001 (BIP37) | 70013 (BIP133) | 70016 (BIP339) |
> | --------- | --- | ------------- | ------------- | -------------- | -------------- |
> | in        | `inv` → `getdata` → `tx` → `submit` | — | `not_found` accepted | fee / suspension violations drop the peer | wtxid identity |
> | out       | `chase::relay` → `inv`; `getdata` → `tx` | `mempool` → slot sweep | `not_found` reported | `feefilter` both ways; peer rate set on its slot | wtxid identity |
>
> Relay is gated on `network.enable_relay`; currency is signalled to
> peers by the fee filter rather than by attaching late (doc 06 §2.4).

| File                                                    | Lines | Role                                                              |
| ------------------------------------------------------- | ----- | ----------------------------------------------------------------- |
| `src/protocols/protocol_transaction_in_106.cpp`         | 223   | Request announced txs, submit received txs to the pool             |
| `src/protocols/protocol_transaction_in_70001.cpp`       |  84   | Accept `not_found` for requested txs                               |
| `src/protocols/protocol_transaction_in_70013.cpp`       |  62   | Drop peers that send while the chain is not current                |
| `src/protocols/protocol_transaction_in_70016.cpp`       |  63   | Identify by wtxid                                                  |
| `src/protocols/protocol_transaction_out_106.cpp`        | 309   | Hold a relay slot, announce relayed txs, serve `get_data`          |
| `src/protocols/protocol_transaction_out_60002.cpp`      |  73   | Answer `mempool` with a sweep of the slot                          |
| `src/protocols/protocol_transaction_out_70001.cpp`      |  74   | `not_found` accumulation                                           |
| `src/protocols/protocol_transaction_out_70013.cpp`      | 166   | Fee filter                                                         |
| `src/protocols/protocol_transaction_out_70016.cpp`      |  63   | Identify by wtxid                                                  |

---

## 1. Attachment

From `session_peer.ipp:158-189`:

```
if (relay) {
    witness_tx = network.enable_witness_tx && peer.wants_witness_tx() && peer bip339
    tx in:  70016 if witness_tx else 70013 if bip133 else 70001 if bip37 else 106
    if (peer_version.relay)
        tx out: 70016 if witness_tx else 70013 if bip133 else 70001 if bip37 else 60002 if bip35 else 106
}
```

> **Invariant (TxAttach-1).** The in protocol is attached whenever
> relay is enabled; the out protocol additionally requires that the
> peer asked for relay in its version message. Our own relay request is
> made only when the confirmed chain is current
> (`session_peer::relay()`, doc 06 §1.2).

> **Invariant (TxAttach-2).** Exactly one level per direction; the
> ladders are strict `if/else if`.

---

## 2. The in ladder

### 2.1 `protocol_transaction_in_106`

State: `requested_` (an unordered set of announced-and-requested hashes,
`protocol_transaction_in_106.hpp:88`) and `tx_type_` (`witness_tx` iff
`node.require_witness`, `:39-40`).

```mermaid
sequenceDiagram
    autonumber
    participant PEER as peer
    participant TIN as protocol_transaction_in_106
    participant TX as chaser_transaction

    PEER->>TIN: inv(tx hashes)
    alt not current
        Note over TIN: ignore (relay implied by attachment, not a violation)
    else requested_.size() > max_inventory
        TIN->>PEER: stop(stalled_channel)
    else
        TIN->>TIN: set_announced(each hash)
        TIN->>PEER: getdata(hashes not archived), requested_ ∪= hashes
    end
    PEER->>TIN: tx
    alt not in requested_
        TIN->>PEER: stop(protocol_violation)
    else
        TIN->>TX: submit({tx}, test=false)
        TX-->>TIN: handle_submit(ec) → POST do_handle_submit
        alt ec is a tolerated code
            Note over TIN: ignore
        else ec
            TIN->>PEER: stop(ec)
        end
    end
```

Source: `handle_receive_inventory` `:82-117`, `create_get_data`
`:120-141`, `handle_receive_transaction` `:155-176`,
`do_handle_submit` `:186-217`.

> **Invariant (TxIn-Request-1).** Only announced txs are requested and
> only requested txs are accepted; an unrequested `tx` is a protocol
> violation. The backlog of outstanding requests is bounded by
> `max_inventory` (measured between messages, so it may exceed the bound
> by one message).

> **Invariant (TxIn-Tolerance-1).** These submit results are *not*
> misbehaviour at 106 and are ignored: `pooling_disabled`,
> `insufficient_fee`, `duplicate_transaction`, `database::error::pool_limit`,
> `double_spend`, `absolute_time_locked`, `relative_time_locked`,
> `missing_previous_output` (`:204-212`). A conflict with an unconfirmed
> tx, a conflict component larger than the pool evaluates (doc 11 §3.2),
> an orphan, a lock evaluated against the presumed next block, and a
> rate the peer could not know are all legitimate from the peer's view.
> Everything else (consensus failure, faults) drops the peer.

### 2.2 `protocol_transaction_in_70001`

Adds `not_found` handling (`:39-78`): each tx item must be in
`requested_`, else protocol violation.

### 2.3 `protocol_transaction_in_70013`

Overrides `do_handle_submit` (`:39-56`): because the peer was sent the
maximum rate while the chain is not current, a tx refused then
(`pooling_disabled`) was sent against instruction and drops the peer. A
relaying peer is sent a rate of zero (§3.4), so no fee is below it.

### 2.4 `protocol_transaction_in_70016`

Overrides identity (`:37-57`): announcements and requests use
`type_id::wtxid`, the request record is keyed by the witness hash, and
"archived" is tested with `to_witness_tx`.

---

## 3. The out ladder

### 3.1 `protocol_transaction_out_106`

```cpp
// :39-55 start: reserve_relay; subscribe_chase; SUBSCRIBE_CHANNEL(get_data)
// :58-70 subscribed: activate_relay(key)
// :72-80 stopping: unsubscribe_chase; release_relay
// :105-129 handle_chase: chase::relay{ link, slots } → POST(do_announce, link, slots) if is_relayed(slots)
// :134-149 do_announce → announce(hash) if the channel's slot bit is set in slots
// :151-210 announce: skip if was_announced or null; queue; one inv per write (do_flush, send_queued)
// :215-225 handle_receive_get_data → send_transaction(success, 0, message, gate())
// :230-303 send_transaction: loop over tx items, witness gate, get_transaction, unservable → stop(not_found) at 106
```

The channel reserves a relay slot when it starts and releases it when
it stops. The slot takes part in relay decisions once the channel is
subscribed to the node's events (`activate_relay`). Which peers are
announced a pooled tx is decided in the transaction chaser (doc 11 §7,
[transaction relay](relay/index)): each `chase::relay` event carries the
tx link and a word with one bit per relay slot, and the channel
announces the tx only if its slot's bit is set. A channel with no slot
announces nothing. Announcements queued while a write is in progress
are sent in one `inv`.

The send loop has the same shape as block-out (doc 08 §2.5): drain
unservable items (106 stops the channel; 70001 accumulates), report,
send one tx, continue from the completion.

> **Invariant (TxOut-Announce-1).** Same anti-echo discipline as
> block-out and header-out: a peer that announced a tx to us does not
> receive an echo.

> **Invariant (TxOut-Witness-1).** A node that does not provide witness
> drops a peer requesting a witness tx (`witness_tx` or `wtxid` items,
> `:180-187`).

### 3.2 `protocol_transaction_out_60002` — `mempool`

When `network.enable_memory_pool`, subscribes to `mempool` (`:39-52`).
`handle_receive_memory_pool` (`:58-67`) calls `relay_pool()`, a sweep of
the channel's relay slot in the transaction chaser: each confirmable
pooled tx the peer lacks is decided again with the ancestors the peer
lacks, at the peer's rate, and the txs that clear are announced, parents
first, through `chase::relay` events sent only to this channel. Each is
marked as held by the peer, so it is not announced again. A sweep is
limited to one per slot between blocks ([transaction relay](relay/index)
§5).

### 3.3 `protocol_transaction_out_70001` — `not_found`

As for block-out 70001: unservable items are accumulated when
`enable_not_found_` and reported with one `not_found` whose completion
resumes the send loop (`:40-68`).

### 3.4 `protocol_transaction_out_70013` — fee filter

- Sends a fee filter once the slot is activated (`subscribed`,
  `:59-67`) and again whenever `chase::block` or `chase::stale` changes
  its value (`do_send_fee_filter`, `handle_chase`, `:74-120`): zero for
  a channel that holds a relay slot while the chain is current, so the
  peer announces every tx, and `max_money` otherwise. A channel sent
  `max_money` is silenced, and the in protocol does not request what the
  peer announces. `pool.minimum_fee_rate` is applied at admission to the
  pool (doc 11 §3), not advertised. This is how currency is signalled to
  peers.
- When `manual.request_mempool` is set, sends `mempool` once, after the
  first fee filter of zero (`:91-95`).
- Records the peer's `feefilter` on the channel and as its slot's relay
  rate (`set_minimum_fee`, `set_relay_rate`, `:125-151`). The rate is
  applied in the transaction chaser's relay decision. A lower rate
  sweeps the slot as for `mempool` (§3.2).
- A peer that lowers its fee filter a second time within
  `node.fee_filter_minutes` of the first is dropped
  (`protocol_violation`, `:133-146`). Zero removes the limit.

> **Invariant (TxOut-Fee-1).** A peer is never announced a tx unless the
> tx with the ancestors the peer lacks covers the rate it advertised, and
> is told `max_money` whenever the node is not current or the channel
> has no relay slot, so the node receives no relay while catching up.

### 3.5 `protocol_transaction_out_70016`

Identity by wtxid (`:39-57`): announcements carry `type_id::wtxid` with
the witness hash, and `wtxid` get_data items resolve through
`to_witness_tx`.

---

## 4. Bus integration

| Protocol                          | Subscribes to                        | Emits |
| --------------------------------- | ------------------------------------ | ----- |
| `protocol_transaction_in_*`       | none                                 | none  |
| `protocol_transaction_out_106/60002/70001/70016` | `chase::relay`  | none  |
| `protocol_transaction_out_70013`  | `chase::relay`, `chase::block`, `chase::stale` | none |

The in protocols reach the pool through the `submit` RPC
(`protocol → session → full_node → chaser_transaction`). The chaser's
relay decision emits `chase::relay`, which drives announcements to the
peers whose slots it names. The out protocols reach the chaser through
`reserve_relay`, `activate_relay`, `release_relay`, `set_relay_rate` and
`relay_pool`.

---

## 5. State machine view (out)

```mermaid
stateDiagram-v2
    [*] --> SUBSCRIBED: start (reserve slot, subscribe bus + get_data; activate slot, feefilter at 70013)
    SUBSCRIBED --> SUBSCRIBED: chase∷relay with slot bit → do_announce → SEND inv (unless echo)
    SUBSCRIBED --> SUBSCRIBED: chase∷block / stale → resend feefilter if changed (70013)
    SUBSCRIBED --> STREAMING: get_data → send_transaction(0, msg) under gate
    STREAMING --> STREAMING: SEND tx or not_found, send_transaction(next, msg)
    STREAMING --> SUBSCRIBED: items exhausted
    STREAMING --> DROPPED: witness mismatch / not_found at 106 / send error
    SUBSCRIBED --> [*]: stop / chase∷stop
    STREAMING --> [*]: stop
    DROPPED --> [*]
```

---

## 6. Error / outcome inventory

| Site                                              | Code                                  | Trigger                                                     |
| ------------------------------------------------- | ------------------------------------- | ----------------------------------------------------------- |
| `in_106.cpp:100-106`                              | `error::stalled_channel`              | more than `max_inventory` requested txs outstanding         |
| `in_106.cpp:164-170`, `in_70001.cpp:68-74`        | `protocol_violation`                  | unrequested `tx` or `not_found`                             |
| `in_106.cpp:204-216`                              | submit code                           | consensus failure or fault from the pool                    |
| `in_70013.cpp:47-53`                              | `pooling_disabled`                    | tx sent while the chain is not current                      |
| `out_106.cpp:252-258`                             | `protocol_violation`                  | witness requested but `provide_witness` false               |
| `out_106.cpp:286-296`                             | `system::error::not_found`            | tx requested but missing from store (106 only)              |
| `out_70013.cpp:134-142`                           | `protocol_violation`                  | fee filter lowered again within `node.fee_filter_minutes`   |

---

## 7. Spec view

```
tx_in : Process
  state: requested : Set Hash
  inputs:  peer inv(tx) → request unknown; peer tx → submit; peer not_found (70001+)
  outputs: peer getdata, submit(tx) RPC, drop_channel

tx_out : Process
  state: slot ∈ 0..63 | none; sent_fee ∈ ℕ, lowered ∈ Bool (70013)
  inputs:  bus chase::relay(link, slots) → inv if slot ∈ slots (filtered by was_announced)
           bus chase::block / stale → feefilter 0 | max_money (70013)
           peer get_data → stream tx | not_found
           peer mempool → relay_pool(slot) (60002)
           peer feefilter → minimum_fee, set_relay_rate(slot); second fall in period → drop (70013)
  outputs: peer inv | tx | not_found | feefilter
```

Safety: request discipline (TxIn-Request-1); anti-echo
(TxOut-Announce-1); fee filter honoured both ways (TxOut-Fee-1); witness
consistency (TxOut-Witness-1). Liveness: bounded entirely by the pool and
the peer.

---

## Cross-references

- [`01-event-bus`](event-bus) §2.6 (`chase::relay`, `block`,
  `stale` — emitter / consumer table)
- [`06-sessions-and-protocols`](sessions-and-protocols) §2.3
  — attach predicates; §3 — `minimum_fee_rate`
- [`08-block-out-protocols`](block-out-protocols) §2.5
  (streaming send loop — same pattern)
- [`11-chaser-transaction`](transaction-chaser) (the pool that
  `submit` reaches and that emits `chase::relay`, §7)
- [Transaction relay](relay/index) (slots, marks, peer rates, sweeps)
- BIPs 35, 37, 133, 144, 339 (external)
