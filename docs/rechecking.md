# rechecking a new version

if a new version comes out and you want to know if any of this changed, this is what i did.

## decompile

needs java 21 or newer, git and python 3.
download into `tools/`:

- Vineflower: https://github.com/Vineflower/vineflower/releases → `tools/vineflower.jar`
- Reconstruct: https://github.com/LXGaming/Reconstruct/releases → `tools/reconstruct.jar` (applies Mojang's mappings. 26.1+ ships unobfuscated, so it's skipped there)

then (works for old versions too, pre-1.18 jars just skip the bundler step):

```
python -I tools/decompile.py 26.4
```

it downloads the server jar from Mojang, decompiles it into `src/` and commits + tags it as `v26.4`. versions already tagged get skipped, so you can keep adding versions to the same `src/` and diff them:

```
git -C src diff v26.3 v26.4 -- net/minecraft/world/entity/item/FallingBlockEntity.java
```

`src/` isn't in this repo on purpose (it's Mojang's code), you generate it yourself.

## what to check

1. **new sinks.** list every file that drops items, in both versions, and diff the lists. a new file there is worth reading:
   ```
   for v in v26.3 v26.4; do git -C src grep -l -e 'spawnAtLocation(' -e 'new ItemEntity(' $v -- net | sed "s/^$v://" | sort > $v.txt; done
   diff v26.3.txt v26.4.txt
   ```
   (around 58 files in 1.21.4, renames show up too.) also check that `Items.BEDROCK` is still only used in `Items.java` and `CreativeModeTabs.java`.
2. **`fall()` callers.** `grep -rn "FallingBlockEntity.fall(" src/net` should still be the same 4, all from `tick()`.
3. **writes to `FallingBlockEntity.blockState`.** `grep -n "this.blockState = " src/net/minecraft/world/entity/item/FallingBlockEntity.java`. anything that reads the world is interesting.
4. **NBT sources.** callers of `EntityType.loadEntityRecursive`, `loadEntitiesRecursive` and `create(` with a tag, and whether `FALLING_BLOCK` is still in `OP_ONLY_CUSTOM_DATA`.
5. **bedrock's loot table.** `data/minecraft/loot_table/blocks/bedrock.json` still shouldn't exist.

if all 5 look the same, nothing changed.
