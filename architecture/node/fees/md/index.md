# Fee Estimation

The design of fee estimation in libbitcoin-node. An estimate is the
lowest fee rate at which a transaction submitted now is projected to
confirm within a target number of blocks. It is computed from the pool
as it is and from the transactions expected to arrive before each block.
The chaser that computes it is described in the
[transaction chaser](../transaction-chaser) (§6).

## 1. Projection

The pool is projected into successive blocks: pooled transactions are
taken by chunk rate, a transaction with its untaken ancestors at their
combined rate, best first, into blocks of the block budget. Each
projected block records the weight it takes at or above each rate. A
block that leaves pooled transactions behind is full at its projected
weight, and the blocks beyond the projected pool have the whole budget.

A rate **reaches** a target of N blocks when, block by block, the weight
pooled at or above the rate, plus the weight carried from the blocks
before it, leaves at least the mode's **room** below the rate in some
block. The weight expected to arrive at or above the rate in each block
interval is carried into every block, the next block included, so new
transactions compete for the next block as well as for later ones. A
block's excess over its capacity carries into the one after it. The
estimate is the lowest rate that reaches the target, found by binary
search, since each rate above one that reaches it also reaches it
(`pool::algorithm::estimate`, `reaches`). It is never below
`pool.minimum_fee_rate`.

Estimates made within `pool.estimate_cache_seconds` of one another
share one projection, which is extended only by the blocks a longer
target needs.

## 2. Arrivals

The estimator holds the arrivals of the last 144 block intervals, newest
first: for each interval, the rate and weight of the transactions that
entered the pool in it.

- **Seeding.** Once the pool is open and the store is coalesced at the
  pool's top (the block last applied to the pool is the top confirmed
  block), the intervals are filled from the transactions of the last 144
  confirmed blocks (`get_block_arrivals`). The pool opens when the chain
  is current, up to a day behind the top, and a node catching up after a
  restart did not see the transactions of those blocks arrive, so
  intervals read from the pool then would be nearly empty.
- **Update.** After seeding, each confirmed block adds the pool arrivals
  of the interval it closes (`get_pool_arrivals`), at most one interval
  per height, and the oldest interval is dropped.
- **Reset.** Closing the pool clears the seeding, so the intervals are
  filled again from the chain when it reopens.

## 3. Modes

| Mode | Arrivals per block interval | Room below the rate | Least target |
| ---- | --------------------------- | ------------------- | ------------ |
| `basic` | None, the pool as it is | `pool.estimate_room` | 1 |
| `geometric` | Every interval, each weighted half the one after it | `pool.estimate_room` | 1 |
| `economical` | The mean of the 12 newest intervals | A quarter of a block | 2 |
| `conservative` | The mean of the heaviest 32 × N of the 144 intervals, and at least the economical value | A quarter of a block | 2 |

At each rate, conservative ranks the intervals by their weight at or
above that rate and averages the heaviest 32 per block of the target: 64
for one or two blocks, 96 for three, 128 for four, and all 144 from five.
A short target so prices the busiest hours of the last day, and a long
one the day as a whole. Economical and conservative estimate a target of
one block as two (`minimum_estimate_blocks`). The shares and windows are
node constants (`include/bitcoin/node/types/constants.hpp`).

By construction an estimate never rises as its target grows, and
conservative is never below economical. A low estimate is returned
rather than none.

## 4. Interfaces

| Interface | Method | Mode |
| --------- | ------ | ---- |
| Electrum | [`blockchain.estimatefee`](../../../interfaces/electrum#blockchainestimatefee) | Its `mode`, `economical` by default; `bs` adds `basic` and `geometric` |
| bitcoind RPC | [`estimatesmartfee`](../../../interfaces/bitcoind-rpc#estimatesmartfee) | `economical` by default, or `conservative`; a target of 1 is reported as 2 blocks |
| btcd | [`estimatefee`](../../../interfaces/btcd#estimatefee) | `basic` |
| Esplora | [`/fee-estimates`](../../../interfaces/esplora#fee_estimates) | `basic` |
| Native | [`/v1/fees`](../../../interfaces/native#fees) | All four, for targets of 1, 3, 6, 12 and 144 blocks |

Estimates require `peer.enable_relay`, and a target is at most 1,008
blocks.

## 5. Results

The estimator was replayed over Bitcoin Core's mempool, recorded every
ten minutes on mainnet from 2026-11-29 to 2026-12-04 (heights 978,089 to
978,764) and from 2026-12-09 to 2026-12-14 (heights 979,446 to 980,186),
and compared with Bitcoin Core 32.1 `estimatesmartfee` (its default
estimator), read live in the same rounds. Rounds within the first 144
blocks of each recording are not scored, since the estimator's history
there is seeded from block contents rather than observed, leaving 1,142
rounds. Over 68 of the later rounds a live node ran the same estimator,
and its estimates matched the replay within 1% at every target. A round
is scored at a target by following the transactions within 20% above the
estimate to confirmation.

![Fee estimate: confirmed within target](figures/fee-estimate-confirmed.png)

Conservative confirms 91-94% of such transactions within one to three
blocks, 87-90% within six to twelve, 92% within 24, and 96-100% within
72 and 144. Bitcoin Core's conservative confirms 81-86% within one to
twelve blocks, 88% within 24 and 94% within 144 (84% within 72).
Economical confirms 76-79% within one to twelve blocks and 78-84% from
24, where Bitcoin Core's economical rises from 70% within one or two
blocks to 87-94% within 12, 24 and 144 (84% within 72).

![Fee estimate: cost relative to the rate needed](figures/fee-estimate-cost.png)

The rate needed is the lowest rate above which every band of
transactions confirmed 95% within the target. Conservative costs 2.2
times that rate for one or two blocks, 1.75 times for three, and 1.1-1.2
times from six. Economical, and both of Bitcoin Core's modes, cost
1.0-1.2 times the rate needed at every target. So conservative is the
more reliable estimate at every target, at about twice the rate needed
for one to three blocks.
