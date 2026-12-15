```
  BIP: ?
  Layer: Peer Services
  Title: Narrowcast Transaction Relay
  Authors: Eric Voskuil <eric@voskuil.org>
           Phillip Mienk <mienkphi@gmail.com>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-2-Clause
  Discussion: 2022-06-08: https://gnusha.org/pi/bitcoindev/005e01d87b89$3d99df60$b8cd9e20$@voskuil.org/
  Version: 0.1.0
  Requires: 133, 434
```

## Abstract

This document specifies how a node chooses the transactions that it announces to each peer, and how a node treats the transactions of one announcement. A node decides what to announce to a peer by the rule by which it decides what to accept, applied at the fee rate that the peer has advertised (BIP133) to what the peer holds. A transaction is announced together with the unconfirmed ancestors that the peer lacks, and only when the peer would accept them. The transactions of one `inv` message are considered together by the node that receives them.

No message, inventory type or field is added or changed. A BIP434 feature message identifies a peer that is bound by these rules. Such a peer is advertised a true fee rate, and may be disconnected for breaking the rules.

The working name of this proposal is `bip_narrowcast`. It is replaced by the number when one is assigned.

## Motivation

Transaction relay is a broadcast with a filter. A node tests each transaction alone against the fee rate that a peer advertised, and announces those that pass. A transaction that pays a low fee is therefore not announced to a peer whose rate is higher. A child that pays for it is announced, because the child passes alone, and the peer receives a transaction whose parent it does not have: an orphan.

The orphan is the source of several problems.

- Child pays for parent does not propagate. The peer cannot accept the child without the parent, and was not sent the parent.
- The peer must either discard the orphan or keep it and ask for its ancestors. A node that keeps orphans holds unvalidated transactions on behalf of any peer that sends them, in a buffer that must be bounded, and it is the bound that defeats the purpose.
- A node's handling of orphans can be observed, and has been used to recover the topology of the network.

Proposals for package relay (BIP331) leave the sender as it is and add messages by which the recipient of an orphan may ask for its ancestors as a package. The recipient then does the work, after the failure, of finding what the sender already knew.

The sender knows the rate that its peer advertised, and it knows which transactions it has sent to that peer and received from it. That is all that is required to send the peer a parent with the child that pays for it, and to send neither where the two together do not pay. A package is then not an object that propagates through the network. It is formed by each node for each peer against that peer's rate, and it dissolves at the next node, which forms its own for each of its peers.

Among peers that follow these rules:

- an orphan is not received,
- a child pays for its parent on every link where the two together clear the peer's rate,
- a conflicting transaction is relayed like any other, on the fee that its package carries, with no signal required of it, and
- a parent with fee to spare carries a child that is below the peer's rate, whether the child is sent with it or later,
- a wallet does no packaging: it sends transactions to its node, and the node packages for each of its peers.

Packaging is therefore not a facility that is invoked. It is what relay does, for every transaction and every peer.

- No package composed in advance can serve. What a peer requires depends on its rate and on what it holds, which differ from link to link and change. A package fixed by a wallet, or by the first node to see it, is right for one peer at one moment.
- Nothing outside the node changes. There is no package format, no submission interface and no wallet to upgrade. A bump is the ordinary spending of an output, by any party able to spend one.
- It is not opted into. Every transaction is packaged on every link, including those of software that knows nothing of packages.

This design was first posted to the bitcoin-dev mailing list on 8 June 2022 as "Packaged Transaction Relay". It then identified a package by a new inventory type. That type is withdrawn here, because the grouping that an `inv` message already provides is all that the type conveyed.

## Specification

### Terms

The **rate** of a peer is the value of the last `feefilter` message received from it (BIP133), in satoshis per 1,000 virtual bytes. It is zero until one is received.

The **pool** of a node is the set of unconfirmed transactions that it retains.

A node considers a transaction of its pool to be **held** by a peer when the node has announced it to the peer, when the peer has announced it to the node, or when the peer has sent it to the node. Each unconfirmed ancestor of a transaction held by a peer is also held by that peer. The record that a transaction is held is a **mark**. A mark lasts as long as both the connection and the node's retention of the transaction. A mark is exact: a transaction is not considered held unless one of these events has occurred.

An **announcement** is the transaction items of one `inv` message (`MSG_TX`, or `MSG_WTX` under BIP339), in the order given.

The **package** of a transaction, for a peer, is that transaction and each of its unconfirmed ancestors that the peer does not hold.

The transactions of an announcement form **groups**, in the order announced. A transaction joins the group of each of its ancestors in the announcement whose group is not yet sufficient, and those groups become one. A transaction with no such ancestor begins a group. A group is tested when a transaction joins it. Once it is sufficient it is complete: no transaction joins it, and its transactions are held by the peer for what follows in the announcement.

The **cost** of a transaction at a rate is its virtual size (BIP141) multiplied by the rate and divided by 1,000. Its **surplus** is the amount by which its fee exceeds its cost, and its **shortfall** the amount by which its fee falls short.

The **held ancestors** of a group, for a peer, are the unconfirmed ancestors of its transactions that the peer holds.

A group is **sufficient** for a peer when its fees, together with the surplus available to it, are not less than its cost at the peer's rate together with the shortfalls of its held ancestors. The surplus available to a group is the surplus of its held ancestors, less the shortfalls of the other descendants of those ancestors that the peer holds, and is not less than zero. A descendant that the peer holds offers no surplus.

A group is considered with its held ancestors only where the whole can be contained in one block. Otherwise it is sufficient only if each of its transactions pays its own cost.

Two transactions **conflict** when they spend the same output. Conflicting transactions cannot all be confirmed, so their fees are not added. Conflicting transactions that the peer holds or is announced, with the descendants of each, count as one transaction: its fee is the greatest total fee of those of them that can be confirmed together, and its size is the size of all of them.

This is the rule by which a node decides what it accepts to its own pool, applied at the peer's rate to what the peer holds.

### Identification

A node implementing this BIP implements BIP434, and so advertises a protocol version of `70017` or higher.

It sends a `feature` message to each peer whose protocol version is `70017` or higher, as BIP434 provides, between `version` and `verack`. The `featureid` is `bip_narrowcast` and the `featuredata` is empty.

A **narrowcast peer** is a peer from which that message has been received. A `feature` message with this `featureid` and `featuredata` that is not empty does not identify one.

Nothing is negotiated. Each node states that it follows these rules, and neither waits on the other.

### Announcing

These rules apply to what a node announces to every peer, whether or not it is a narrowcast peer.

1. A transaction is announced to a peer only if each of its unconfirmed ancestors is held by the peer or precedes it in the same announcement.
2. A transaction is announced to a peer only in an announcement in which its group is sufficient for the peer.
3. A transaction that a peer holds should not be announced to it.

It follows that the package of a transaction is announced whole, in one announcement, with every ancestor before its descendants. An announcement may carry any number of groups, including transactions that are sufficient alone.

Where a leading part of a package is sufficient by itself, the node may announce that part first, in an announcement of its own, or announce the whole together. The choice is the sender's.

A node considers a transaction for each of its peers when it accepts the transaction to its pool. Where no announcement satisfies the rules, the transaction is not announced to that peer. It is not then held by the peer, so it belongs to the package of any descendant accepted later.

A node judges what a peer holds only by its marks. It is not expected to know what the peer has obtained elsewhere.

When a peer lowers its rate, a node should consider again, for that peer, each transaction of its pool that the peer does not hold. When a peer raises its rate nothing is required. A node may remove its marks for that peer on transactions that the new rate excludes, or leave them.

A node may limit the work that it does on a peer's behalf, including how often it responds to a change of rate. Considering its pool again for a peer costs a node in proportion to its pool, so a node may instead disconnect a peer that lowers its rate. A peer that reconnects is held to have nothing, and is sent what is accepted from then on.

### Advertising a rate

The rate that a node advertises to a narrowcast peer is its statement that it does not decline, for its fee, a transaction that it receives in an announcement in which the transaction's group is sufficient at that rate, counting as held what both peers have marked.

A node may hold descendants of a transaction that it obtained elsewhere, and these may have drawn on a surplus that the peer counted. A node that declines a transaction for that reason has not been sent an extra.

A node may advertise to a narrowcast peer a higher rate than it applies. A node that advertises a lower one is sent packages that it declines in part, and the descendants of what it declined then arrive without their ancestors.

What a node advertises to a peer that is not a narrowcast peer is not specified here.

### Receiving

A node requests the transactions of an announcement that it does not have, in the order announced. It considers those that it then receives as one set, in that order: each with its group, and not each alone.

A received transaction has a **gap** when one of its unconfirmed ancestors is neither in the node's pool nor before it in the set.

A received transaction is an **extra** when its group in the set is not sufficient at the rate that the node advertised to the peer, counting as held only what the node has marked as held by that peer. The marks of the two peers record the same events, so each can apply the test that the other applied.

A node need not retain a transaction that has a gap, and need not request its missing ancestors. The rest of the set is considered without it.

A node marks each transaction that it receives from a peer and retains, and each of its unconfirmed ancestors, as held by that peer.

### Memory pool requests

A `mempool` message (BIP35) from a peer is a request that each transaction of the node's pool that the peer does not hold be considered again for that peer, as on a fall of the peer's rate. The response is made by announcements that satisfy the rules above, in as many `inv` messages as it requires. A node may limit how often it responds, and may decline to respond.

### Enforcement

A node may disconnect a narrowcast peer that sends it a gap or an extra.

For this purpose:

- size is virtual size, and no other measure, and
- the rate is the lowest that the node advertised to the peer in the grace interval before the announcement was received.

A gap or an extra from a peer that is not a narrowcast peer implies nothing about that peer.

### Draft values

| Value | Draft |
| ----- | ----- |
| Feature identifier | `bip_narrowcast` |
| Grace interval | 60 seconds |

## Rationale

**Packaging is automatic.** A mechanism that a wallet must invoke serves only the transactions of wallets that invoke it, and requires of the wallet a knowledge of peers' rates and holdings that it does not have. A node has that knowledge for each of its peers, and applies it to every transaction that it accepts. A transaction stranded below a peer's rate is carried by whatever descendant later pays for it, with nothing resubmitted and nothing asked of whoever created either.

**Packaging by the sender, for each link.** The orphan is created by the sender, which announces a child to a peer that it has not sent the parent. Only the sender can prevent it without a further exchange, and the sender has what is required: the peer's rate, and its own record of what the peer holds. A recipient can only repair the failure after it occurs, by asking.

**No inventory type.** The transactions of one `inv` message are already a set, in an order. A type that marked them as a package would say nothing more. Nodes already place unrelated transactions in one `inv` message, and they may continue to: the rules judge each group by itself, so transactions that are sufficient alone may share an announcement with packages.

**Fees are shared along ancestry.** A transaction cannot be confirmed without its unconfirmed ancestors, so a child pays for its parent, and a parent with fee to spare carries a child, whether the child is sent with it or later. Transactions of which neither is an ancestor of the other can each be confirmed without the other, and have no claim on each other's fee. They share a group only while both wait on an ancestor that is not yet paid for.

**One rule for acceptance and relay.** A node decides what to announce to a peer by the rule by which it decides what to accept, at the peer's rate, over what the peer holds. A peer that applies the rule to what it receives therefore accepts what it was sent. A second rule for relay, however simple, would differ from the first somewhere, and where it differed a node would either withhold what its peer would accept or send what its peer would decline.

**A conflict pays for what it conflicts with.** A peer that holds one of two conflicting transactions stores both if it accepts the other, and can confirm only one. The fee that can be collected must therefore pay for the size of both, at the rate of the peer that is to hold both. A peer that does not hold the first is sent the second on its own fee. There is one rate, and no second rate for an increment. A conflicting transaction need not pay more than what it conflicts with, because nothing need be discarded to accept it. Where acceptance of one transaction requires that another be discarded, the cost of discarding can be raised by whoever controls what is discarded, which is pinning. Under this rule that cost does not exist.

**Only what was exchanged is counted.** A node knows that its peer holds a transaction only because one of them announced or sent it to the other. The surplus that a node counts for a peer, and the shortfalls that it charges against that surplus, are those of transactions so marked. A peer may hold more, obtained elsewhere, and may decline what the node sends on that account. Neither has broken a rule.

**No extra.** A fee rate is a node's protection against being made to store and relay at no cost. If one announcement were judged on its total, any transaction could be carried below the rate on the fee of others unrelated to it, and what a node accepted would depend on how its peer happened to compose its announcements. Judged by group, every byte announced is paid for at the rate by the fee of an ancestor or a descendant.

**Division is the sender's.** A recipient that considers a set in order accepts a sufficient leading part as it reaches it, so the result is the same whether the sender announced that part first or with the rest.

**Marks are exact and bounded.** A record that is adequate for suppressing the echo of an announcement, such as a probabilistic filter, is not adequate for deciding which ancestors to send. A mark is a statement about what a node now retains, and is discarded with the transaction and with the connection. No history of the channel is kept, so the state for a peer is bounded by the pool.

**Marks may be stale.** A peer may discard a transaction that a node has marked as held by it, or decline it on receipt under a policy of its own, such as a limit on the size of a data carrier. Descendants are then sent without it, and arrive with a gap. A rate states what a peer accepts for its fee. It is the only policy of a peer that a node honors, and a mark records what has passed between the two, not what the peer has since done. A peer that does not retain what clears the rate that it advertised has accepted that it will receive orphans. It may retain them and request their ancestors, as nodes do now, and no other node is required to do so. It may disconnect the sender, as it may disconnect any peer for any reason, but it then disconnects those that sent it what it asked for, to its own loss. For this reason no exception is made for such a gap: the node that would apply it is the one that caused the gap. A node that does not discard what it has accepted, other than by confirmation, causes no such gap.

**A feature message, and no negotiation.** The rules operate without discovery, since nothing in the relay of transactions differs. What cannot be told from that relay is whether a peer follows them. Until it can, an orphan is ambiguous, as it is now. The feature message removes the ambiguity. Nothing is negotiated because there is nothing to agree: a node may disconnect a peer for any reason, and the message only makes this reason attributable. A protocol version of its own would serve as well, but BIP434 exists so that a feature need not claim one.

**A true rate.** A peer that relays by broadcast tests each transaction alone, so a node that advertises its true rate to such a peer is sent the child and not the parent. Such a node may do better to advertise a rate of zero, receive everything, and decide for itself. A narrowcast peer forms packages, and can do so only against a rate that is true. A node that advertises zero to it is sent every transaction alone, declines the parent that is below its actual rate, and has made its own orphan. The feature message tells a node which of the two it is speaking to. The same holds of a rate that is varied or rounded for privacy, as BIP133 suggests: it must not fall below the rate applied.

**A common rate, not a randomized one.** A rate that differs from the rates of other nodes identifies the node that advertises it, and BIP133 suggests randomizing the value for that reason. A randomized rate is not a true one, and a node that advertises a rate below the one that it applies makes its own orphans. A rate that all nodes advertise identifies none of them, so the protection is had where nodes advertise the same rate, which also removes the asymmetry described below. A rate derived by a common rule from blocks has been suggested for this. None is specified here.

**A grace interval.** A `feefilter` message is not acknowledged, so an announcement formed under one rate may arrive after the node has raised it.

**Rate asymmetry.** A node relays only what it has accepted, and accepts only what clears its own rate. A peer whose rate is lower is therefore not sent what lies between the two rates. This is a property of any relay in which a node limits what it retains, including the present one, and is not a defect of this proposal. Rates are advertised, so a node that wants transactions at a given rate connects to peers whose rate is no higher. A transaction that is stopped at a node also moves as soon as a descendant pays for it.

**A package discloses nothing.** What a node announces to a peer is determined by the rate that the peer advertised and by what has passed between the two, both of which the peer knows. The peer could have computed it. It does not distinguish a node at which a transaction originated from one that relays it, since both form packages by the same rule from the same inputs. A request for a missing ancestor is the contrary: it states what the requesting node lacks, which is a fact about that node and its other connections.

**Orphans are not retained.** A node that never retains an orphan and never requests a missing ancestor holds no unvalidated transactions for its peers, and does not exhibit the behavior from which network topology has been inferred.

**Memory pool requests.** A response to a `mempool` message that is made by the same rules is free of orphans and may be validated as it arrives. It is not limited by the capacity of one `inv` message.

## Backward Compatibility

No message is added or changed, so a node that implements this BIP interoperates with every peer.

A peer that is not a narrowcast peer receives a package as the ordinary transactions that it is. One that tests each transaction alone may decline the parent and receive the child as an orphan, which is what occurs today when only the child is announced.

A node that implements this BIP continues to receive orphans from peers that relay by broadcast. It declines them, and may advertise to such peers whatever rate serves it best.

A peer that does not implement BIP434, or that does not send the `feature` message of this BIP, is not a narrowcast peer. It is relayed to by the same rules, and nothing is required of it.

This BIP neither requires nor conflicts with BIP331. A node that implements both has no occasion to request ancestors from a narrowcast peer.

## Reference Implementation

The announcing and receiving rules are implemented in [libbitcoin-node](https://github.com/libbitcoin/libbitcoin-node), over the transaction pool of libbitcoin-database. The sufficiency rule as specified here is on a branch that is not yet merged. In that implementation:

- marks are one bit for each of at most 64 relaying peers, in one 64-bit word for each pool transaction,
- the decision for all peers is made once, when a group of transactions is accepted, by the query that decides acceptance, run for each peer at its rate over the transactions marked for it,
- a package is announced whole and is not divided,
- a set is accepted group by group, in the order announced,
- a fall of a peer's rate and a `mempool` request are answered by the same pass over the pool, at most once for each peer between blocks, and
- a peer that lowers its rate is disconnected, unless a period is configured, in which case one fall is answered and a second within the period disconnects the peer.

BIP434 is not yet implemented there, and its protocol version is `70016`, so it does not yet distinguish narrowcast peers. It advertises a rate of zero to every relaying peer and does not disconnect for a gap or an extra.

## References

- [BIP35](https://github.com/bitcoin/bips/blob/master/bip-0035.mediawiki): mempool message.
- [BIP125](https://github.com/bitcoin/bips/blob/master/bip-0125.mediawiki): Opt-in Full Replace-by-Fee Signaling.
- [BIP133](https://github.com/bitcoin/bips/blob/master/bip-0133.mediawiki): feefilter message.
- [BIP141](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki): Segregated Witness (Consensus layer).
- [BIP331](https://github.com/bitcoin/bips/blob/master/bip-0331.mediawiki): Ancestor Package Relay.
- [BIP339](https://github.com/bitcoin/bips/blob/master/bip-0339.mediawiki): WTXID-based transaction relay.
- [BIP434](https://github.com/bitcoin/bips/blob/master/bip-0434.md): Peer Feature Negotiation.
- E. Voskuil, "Packaged Transaction Relay", bitcoin-dev mailing list, 8 June 2022.
- E. Voskuil and P. Mienk, "Narrowcast Transaction Relay: Adaptive Packaging for Bitcoin Transaction Propagation", revision of December 2026.
- S. Delgado-Segura et al., "TxProbe: Discovering Bitcoin's Network Topology Using Orphan Transactions", Financial Cryptography and Data Security, 2019.

## Copyright

This BIP is licensed under the BSD 2-clause license.
