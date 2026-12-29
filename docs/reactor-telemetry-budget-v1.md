# Reactor telemetry budget (draft)

Integrate with [async JSONL #7](https://github.com/atto-lang/atto-otel/pull/7), [Java scoped spans #1661](https://github.com/atto-lang/atto-source.java/pull/1661) and legacy [bounded parser #20](https://github.com/ores-truffle-oreslang/oreslang-otel/pull/20); do not add a competing exporter.

Define low-cardinality candidate metrics: reactor lag (duration), runnable queue depth, mailbox messages and bytes, retained buffer bytes, cross-core handoffs, worker queue rejection, continuation frame bytes and cancellation retirement duration. Use bounded buffers, non-parking export, explicit dropped-sample count and saturation-safe counters. No raw actor/tenant/request IDs as unbounded metric labels; no payload recording by default. Propagate trace context via existing capability-safe message metadata and restore it at continuation boundaries, never global mutable thread-local semantics alone.

Acceptance: slow or failed exporter cannot block reactor or alter application result; queue reaches fixed cap and reports drops; nested spans close exactly once on cancellation; concurrent tenants do not share context; trace sampling configuration and cardinality limits are recorded. Compare disabled/enabled telemetry at fixed offered rate with p99 and CPU/request. Proposed contract only.
