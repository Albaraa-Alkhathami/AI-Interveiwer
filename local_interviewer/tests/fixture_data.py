"""Scripted study text for schema tests, never a production answer fallback."""
IMPROVED=(
    'I start by identifying the shared state and the operations that must remain consistent. '
    'I use a mutex around the smallest complete operation that preserves that invariant, rather '
    'than protecting unrelated work with the same lock. I make ownership and release explicit '
    'and arrange cleanup so that an exception cannot leave the resource permanently locked. '
    'I then consider whether the operation can wait and whether a different ordering could '
    'create a deadlock. I keep lock acquisition order consistent and avoid holding a lock '
    'while calling an unknown dependency. I test interleavings around the critical section '
    'and inspect contention before changing the design. If contention dominates, I consider '
    'partitioning state or reducing shared mutation. I explain that a narrower locking scope '
    'can improve concurrency but must still protect the complete invariant. I verify correctness '
    'before treating a performance improvement as a successful change.'
)
