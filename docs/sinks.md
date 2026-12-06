# sinks: where can a block turn into an item?

bedrock has no loot table. there's no `loot_table/blocks/bedrock.json` in the data pack, and no recipe, trade or advancement mentions it.
in the code, `Items.BEDROCK` is only registered (`Items.java:110` in 1.21.4) and put in the creative tab (`CreativeModeTabs.java:951`).

so anything that drops items through `getDrops()` / loot tables gives zero. what's left is code that makes an item straight from a block, like `new ItemStack(state.getBlock())`. i went looking for every one of those.

| sink | where | verdict |
|---|---|---|
| **falling block can't land** → `spawnAtLocation(block)` | `FallingBlockEntity.java:169, :218, :224` (1.21.4) | **the only real one.** uses the entity's own `blockState`. see [falling-blocks.md](falling-blocks.md) |
| sheared mooshroom → `new ItemStack(variant.blockState.getBlock())` | `MushroomCow.java:187` (1.21.1) | dead, the variant is only red or brown mushroom. by 1.21.4 it's a loot table anyway (`SHEAR_MOOSHROOM`) |
| enderman dies holding a block | `EnderMan.java:336-350` (1.21.1) | dead, goes through `getDrops()` (loot table) with a silk touch axe. also bedrock isn't in `enderman_holdable` |
| minecart with a display block | `AbstractMinecart.java:630, :752` (1.21.1) | dead, the display block is just visual, it drops the minecart item |
| shulker box `new ItemStack(state.getBlock())` | `ShulkerBoxBlock.java:114` (26.2) | dead, only with `preventsBlockDrops()` (creative) and always the shulker's own block |
| banner `getItem()` from the cached state | `BannerBlockEntity.java:79` (26.2) | only called by pick block, which doesn't give items in survival |
| server side pick block (1.21.4+) | `ServerGamePacketListenerImpl.tryPickItem` | in survival it only selects what you already have, it adds items only with `hasInfiniteMaterials()` |
| `transmuteCopy` (1.21.2+, 10 callers in 1.21.4) | various | always into a fixed item, or one from a recipe or loot table |

none of the releases from 1.21.1 to 26.3 added a new one. the falling block is still the only door.

## other stuff people bring up

- **breaking bedrock** with pistons + tnt works fine in 1.21, it just drops nothing (no loot table).
- **dragon respawn rumor.** there was an old claim about getting bedrock by messing with the dragon respawn. in 1.21.4 the respawn animation explodes each pillar while rebuilding it (`DragonRespawnAnimation.java:64`, `ExplosionInteraction.BLOCK`), and `SpikeFeature.java:117` places bedrock under the crystal. that's probably where the rumor came from. but explosion drops go through `getDrops()`, so bedrock gives zero.
- **pistons, gravity, endermen.** bedrock isn't pushable, doesn't fall and endermen can't pick it up, so it never gets near any of the sinks above.
