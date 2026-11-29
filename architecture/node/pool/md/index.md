# Transaction Pool

The design of the transaction pool of libbitcoin-node: an index over
archived transactions, the states of a transaction, and how the server
answers queries about unconfirmed transactions. The current
implementation is described in the
[transaction chaser](../transaction-chaser).

This section is a stub. Planned contents:

- **Pool model.** The pool as a store index over archived transactions,
  under the context of the next block.
- **Transaction states.** Confirmed, confirmable, unconfirmable, and
  stored only.
- **Conflicts.** Admission, replacement, and pruning when one side of a
  conflict confirms.
- **Wallet and spend queries.** Existence, spenders, lists, counts and
  totals of unconfirmed transactions, across the server interfaces.
- **Consistency.** What a query can observe as transactions confirm.
