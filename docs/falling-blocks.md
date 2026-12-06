# falling blocks: where does the block inside come from?

the falling block is the only sink that matters (see [sinks.md](sinks.md)), so the question is: can a `FallingBlockEntity` ever hold bedrock?

## every write to `blockState` (1.21.4)

`FallingBlockEntity.java`:

| line | what | can it be bedrock? |
|---|---|---|
| `:72` | constructor, called from `fall(level, pos, state)` | only if `fall()` gets bedrock, see below |
| `:184` | sets `WATERLOGGED` on its own state | no, same block |
| `:266` | anvil damage, `AnvilBlock.damage(this.blockState)` | no, anvil → chipped → damaged |
| `:290` | `readAdditionalSaveData`, reads `BlockState` from NBT | **yes, if you control the NBT** |
| `:310` | fallback to sand if the NBT state is air | no |
| `:352` | `recreateFromPacket` | client only |

the entity never re-reads the world. once it exists, its block is decided.

## who calls `fall()`

same 4 in every version from 1.21.1 to 26.2 (26.2 renames the dripstone one to `SpeleothemBlock`):

| caller (1.21.4) | from |
|---|---|
| `FallingBlock.java:44` | `tick()` |
| `ScaffoldingBlock.java:111` | `tick()` |
| `BrushableBlock.java:82` | `tick()` |
| `PointedDripstoneBlock.java:310` | `spawnFallingStalactite`, called from `tick()` at `:168-172` |

block ticks come from `ServerLevel.tickBlock` (`:736-741`):

```java
BlockState state = this.getBlockState(pos);
if (state.is(block)) {
    state.tick(this, pos, this.random);
}
```

so `FallingBlock.tick()` only ever runs with a sand/gravel/etc state, and passes that same local state into `fall()`. the dripstone one re-reads each block of the stalactite but checks `isStalactite` first and also passes the local state.
`BlockState` is immutable, so no other thread can change it halfway. that's the step that was abusable in 1.12 and just isn't here.

## who loads entities from NBT

the only way left is NBT. every caller of `EntityType.loadEntityRecursive / loadEntitiesRecursive / create(tag)` in 1.21.4:

| source | where | verdict |
|---|---|---|
| `/summon` | `SummonCommand.java:85` | op |
| spawn eggs / items with `entity_data` | `EntityType.java:1055` `OP_ONLY_CUSTOM_DATA` | `FALLING_BLOCK` is in that set, so op only |
| player vehicle, ender pearls | `ServerPlayer.java:505, :576` | data the game wrote |
| parrot on shoulder | `Player.java:1799` | the parrot's own save |
| spawner | `BaseSpawner.java:117, :255` | you can only change its type with a spawn egg. a spawner with `SpawnData` = `{id: falling_block}` makes **sand** by default |
| trial spawner | `TrialSpawner.java:211`, `TrialSpawnerData.java:254` | worldgen config (data pack) |
| beehive | `BeehiveBlockEntity.java:409` | `addOccupant(Bee)` (`:162`), checks `BEEHIVE_INHABITORS` (`:410`) |
| chunks, saved entities, generation | `ChunkStatusTasks.java:163`, `EntityStorage.java:69`, `SerializableChunkData.java:585` | data the game wrote |
| structures | `StructureTemplate.java:451` | vanilla templates, or structure blocks (creative) |

so in survival, the NBT of a falling block was always written by a falling block, and that one came from `fall()` with a validated gravity block. closed loop.
the exception is a world that already has one from an older version (the legacy route in the README).

## snapshots

i also checked the 24 snapshots between 24w33a and 1.21.4-rc3 (the window where the async exists). nothing new, just renames:

| snapshot | change | matters? |
|---|---|---|
| 24w33a | `applyEffectsFromBlocks()` in `tick()` | no |
| 24w34a | `getMinBuildHeight` → `getMinY` | no |
| 24w39a | `spawnAtLocation(level, block)` takes the `ServerLevel` | no, same 3 drops, same block |
| 24w40a | `changeDimension` → `teleport(TeleportTransition)` | no |
| 1.21.4-pre1 | `onlyOpCanSetNbt()` leaves the class | no, it moves to `EntityType` and `FALLING_BLOCK` is still op only |

the NBT sources are the same set in all of them (`ChunkSerializer` → `SerializableChunkData` is just a rename).
