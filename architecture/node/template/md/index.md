# Template Generation

The design of block template generation in libbitcoin-node: selecting
pooled transactions into candidate blocks for mining. The current
implementation is described in the
[transaction chaser](../transaction-chaser) and the
[template chaser](../periphery-chasers).

This section is a stub. Planned contents:

- **Template model.** Projection of the pool into a candidate block.
- **Selection.** Packages, fees and block limits.
- **Updates.** When a template is rebuilt, and how miners are notified.
- **Interfaces.** Templates served over getblocktemplate, Stratum v1 and
  Stratum v2.
