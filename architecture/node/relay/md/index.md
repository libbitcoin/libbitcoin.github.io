# Transaction Relay

The design of transaction relay in libbitcoin-node. Relay is narrowcast:
a peer is announced a pooled transaction only together with the
unconfirmed ancestors that the peer lacks, and only when their combined
fee covers their combined size at the fee rate the peer advertised. No
protocol message is added or changed. The chaser that decides relay is
described in the [transaction chaser](../transaction-chaser) (§7), and
the peer protocols in [transaction protocols](../transaction-protocols).

## 1. Model

A broadcast node announces each transaction to every peer whose fee
filter the transaction clears by itself. A parent below a peer's rate is
withheld from that peer and its child, above the rate, is announced, so
the peer receives a transaction whose parent it has never seen.

Narrowcast relay decides per peer. For each relaying peer the node
records which pooled transactions the peer holds. When a transaction is
admitted to the pool, the node takes the transaction with its
unconfirmed ancestors, and for each peer considers only the ones that
peer lacks:

- If their combined fee covers their combined size at the peer's rate,
  and they fit a block, they are announced to the peer, parents first.
- Otherwise nothing is announced to that peer and nothing is recorded
  for it. The transactions reach the peer later with a descendant that
  pays for them, or when the peer lowers its rate.

The set announced to a peer is a package. It is formed for one peer at
the moment of the decision and is sent as ordinary transaction
announcements, so the next node forms its own packages for its own
peers. A child therefore pays for its parent across the network with no
package constructed by a wallet.

## 2. Slots

Relay is enabled by `peer.enable_relay`. A node relays to at most 64
peers. Each relaying channel holds one of 64 relay slots, reserved when
the channel's transaction protocol starts and released when it stops
(`reserve_relay`, `release_relay`). Slots are reserved by tier:

| Tier | Slots it may take | Setting |
| ---- | ----------------- | ------- |
| Manual | Any free slot | `manual.relay_slots`, by default the number of configured manual peers |
| Outbound | Any free slot outside the manual reserve | `outbound.relay_slots`, by default the number of outbound connections |
| Inbound | Any free slot outside the manual and outbound reserves | The remainder |

A channel that gets no slot takes no part in relay. It sends the peer a
fee filter of the maximum amount, announces nothing to the peer, and
does not request what the peer announces.

A slot takes part in relay decisions only after its channel is
subscribed to the node's relay events (`activate_relay`). The channel
sends its fee filter at that moment. A transaction is therefore never
recorded as held by a peer that was not sent it.

## 3. Marks

The transaction chaser holds one 64-bit word for each pool row. Bit N of
the word is set when the peer in slot N holds the transaction. The bit
is set in three cases:

- The node decides to announce the transaction to the peer.
- The peer submits the transaction in a set that is admitted. The
  unconfirmed ancestors of the set are marked as well, since a peer
  that sends a child holds its parents.
- The peer announces a transaction that is already pooled. This is
  marked once for each channel.

When a channel stops, its bit is cleared in every word before the slot
is reserved again. The words are held in memory and are not stored, so
every peer starts unmarked after a restart. When the pool is compacted
and its rows are renumbered, each word moves with its row.

## 4. Announcing

The relay decision runs in the transaction chaser each time a set is
admitted (`relay`, `chaser_transaction_relay.cpp`):

1. The unconfirmed ancestors of the admitted transactions are read from
   the pool, parents first (`get_pooled_ancestry`).
2. For each slot, the fee and the chargeable weight are summed over the
   rows whose bit for that slot is clear. The chargeable weight of a row
   is its weight, or `pool.bytes_per_sigop` for each signature
   operation if that is greater.
3. A slot clears when its summed weight is no more than the block
   budget (the block weight less the header, the transaction count and
   the coinbase reservation) and its summed fee covers that weight at
   the slot's rate.
4. For each row, the bits of the clearing slots that lacked it are set,
   and one relay event carries the transaction and those bits to the
   channels.

Each channel announces the transactions whose event carries its bit.
Announcements that are queued on a channel while a write is in progress
are sent in one `inv`. The peer requests the transactions with
`getdata` and they are served from the store.

## 5. Peer fee rates

A slot's rate is the value of the peer's last `feefilter` message
(BIP133). A peer below protocol version 70013 has a rate of zero.

- **A rise** changes only the rate used in the next decision. The marks
  are left as they are.
- **A fall** causes a sweep of the pool for that slot. Each confirmable
  transaction the slot lacks is decided again with the ancestors the
  slot lacks, as if it had just been admitted (`sweep_relay`).

A sweep reads the whole pool at the request of a peer, so it is limited:

- A slot is swept at most once between blocks. A further request before
  the next block is carried out after that block is organized.
- One slot is swept at a time, and the next sweep is queued behind any
  other work of the transaction chaser, so sweeps for many peers do not
  delay admission, templates or block handling.
- The relay events of a sweep are sent only to the channel being swept.
- A peer that lowers its fee filter a second time within
  `node.fee_filter_minutes` of the first is dropped. The default is 60
  minutes, and zero removes the limit.

## 6. The node's fee filter

The node does not advertise its own minimum fee rate.

- A channel that holds a relay slot, on a node whose chain is current,
  sends a fee filter of zero, so the peer announces every transaction.
  `pool.minimum_fee_rate` is applied when a set is admitted to the pool,
  where a transaction below the rate can be covered by the surplus fee
  of its pooled parent.
- A channel with no slot, and every channel while the chain is not
  current, sends a fee filter of the maximum amount.

The fee filter is sent again whenever a block is organized or the chain
becomes stale, if its value has changed.

## 7. Receiving

The transactions announced in one `inv` are one set
(`protocol_transaction_in_106`):

1. Announced transactions that are already pooled or confirmed are not
   requested. The others are requested with one `getdata`, in the order
   announced.
2. When every requested transaction of the set has arrived, or the set
   reaches the weight of a block, the set is submitted to the
   transaction chaser as one set in the order announced
   (`submit_announced`).
3. The chaser admits the set prefix by prefix. A prefix is admitted when
   the pool covers it, and the next transaction starts a new prefix, so
   a child is judged together with the parent it pays for. A
   transaction that is not accepted is passed over and the rest of the
   set is considered without it.

A transaction of an earlier set that has not arrived when a transaction
of a later set arrives is submitted alone when it does arrive.

A transaction whose parent is neither confirmed, pooled nor earlier in
the same set is an orphan. It is not stored and its parent is not
requested.

The requests outstanding at a peer are limited. A peer with more than
`peer.maximum_requests` unanswered (default 500,000) is dropped. A peer
whose oldest request has been unanswered for
`peer.request_timeout_seconds` (default 60, zero disables) is dropped.

## 8. Memory pool requests

When `peer.enable_memory_pool` is set, a `mempool` message (BIP35) from
a peer is answered by a sweep of the peer's slot, under the limits of
§5: every confirmable transaction the peer lacks that clears its rate
with the ancestors it lacks, parents first. Each transaction is marked
as it is announced, so the reply is not repeated in later relay.

When `manual.request_mempool` is set, the node sends `mempool` to each
manual peer once, after it has sent that peer a fee filter of zero.

## 9. Peer behavior

A peer is dropped for the following:

| Cause | Protocol |
| ----- | -------- |
| A transaction that was not requested | in |
| A transaction that is invalid | in |
| A transaction sent while the node's chain is not current, at protocol version 70013 or above | in |
| More than `peer.maximum_requests` requests unanswered | in |
| The oldest request unanswered for `peer.request_timeout_seconds` | in |
| A second lowering of the fee filter within `node.fee_filter_minutes` | out |
| A request for a transaction the node cannot serve, where `notfound` is not available | out |

A peer is not dropped when a set is refused for any of the following.
The refusal is counted by the `tx_refused` event.

- The fee does not cover the set at the node's minimum rate.
- A transaction is already pooled or confirmed.
- A transaction conflicts with a pooled transaction, or exceeds a pool
  limit.
- A transaction is not yet final under its time locks.
- A transaction is an orphan.

An orphan is not treated as a violation because a peer that relays by
broadcast produces orphans while following its own rules, and the node
cannot yet distinguish such a peer from one that relays as this node
does.

## 10. Settings

| Setting | Default | Effect |
| ------- | ------- | ------ |
| `peer.enable_relay` | true | Enables transaction relay |
| `manual.relay_slots` | Manual peer count | Relay slots reserved for manual peers |
| `outbound.relay_slots` | Outbound connection count | Relay slots reserved for outbound peers |
| `pool.minimum_fee_rate` | 0.000001 | Minimum fee rate applied when a set is admitted |
| `pool.bytes_per_sigop` | 20 | Chargeable weight of one signature operation |
| `node.fee_filter_minutes` | 60 | Least time between a peer's fee filter decreases |
| `peer.maximum_requests` | 500,000 | Unanswered transaction requests allowed of a peer |
| `peer.request_timeout_seconds` | 60 | Longest the oldest request may go unanswered |
| `peer.enable_memory_pool` | true | Answers `mempool` requests |
| `manual.request_mempool` | false | Requests the memory pool of manual peers |
