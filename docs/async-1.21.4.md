# the 1.21.4 async ("thrundlestone"), checked against the code

this is the one lead people kept pointing at: it's the most broken known thing in modern versions.
it only exists in **1.21.2 to 1.21.4** (bundles arrive in 1.21.2). not in 1.21.1.

## how it gets off the main thread

- `ServerGamePacketListenerImpl.java:517` `handleBundleItemSelectedPacket` doesn't call `ensureRunningOnSameThread`, unlike basically every other handler (e.g. `:523`). so it runs on the netty thread.
- it calls `AbstractContainerMenu.java:305` `setSelectedBundleItemIndex` → `slot.getItem()`
- if that slot is in a chest minecart with an ungenerated loot table: `ContainerEntity.java:142` `getChestVehicleItem` → `:98` `unpackChestVehicleLootTable`, so the loot gets generated on the netty thread
- that triggers a comparator update, and the dimension's neighbor update queue starts getting processed on that thread. while it lasts, updates from the main thread also get queued into it and run async.

what people got out of it: unanchoring pistons, moving immovable blocks, a crafter race (a dupe, but needs shadow items, which nobody can make in 1.21.2+), comparator dupes, savestates, chunk regen.
katietheqt, 4 oct: *"there doesnt appear to be any TOCTOU bugs that would let you get an item version of any unobtainable"*. mikarific, 14 nov: *"no useful races still"*.

## can it give bedrock?

i went through the ways it could, in the code:

**1. can the async thread call `fall()`?**
no. all 4 callers are inside `tick()` (see [falling-blocks.md](falling-blocks.md)), and ticks run on the main thread. a neighbor update can only *schedule* a tick.

**2. can it change the block inside an existing falling block?**
no. none of the writes to `blockState` read the world.

**3. palette race: reading a subchunk while another thread resizes the palette gives a wrong block?**
this was an idea in the channel (if there's bedrock in the subchunk, a wrong readout could give bedrock somewhere unexpected). in 1.21.4 it doesn't happen:

```java
private volatile PalettedContainer.Data<T> data;           // :31

protected T get(int index) {                                // :145-147
    PalettedContainer.Data<T> d = this.data;                // read once
    return d.palette.valueFor(d.storage.get(index));
}
```

palette and storage always come from the same snapshot. `onResize` (`:97-103`) builds the whole new `Data` first and then swaps it in.
if an id somehow isn't in the palette, `LinearPalette:75` and `HashMapPalette:62` throw `MissingPaletteEntryException`. worst case is a crash, never a different block.
two threads writing at once crash on purpose (`ThreadingDetector`).

**4. can a loot race change what item something is?**
no. `ItemStack.item` is `final` (`ItemStack.java:180`). races during loot generation can mess with counts or components (enchants on the wrong stack, that kind of thing), not the item type.

**5. block entities with a stale cached state?**
nothing in `block/entity/` turns `getBlockState().getBlock()` into an item.

## so

java doesn't corrupt memory. a race can reorder, duplicate or lose operations on objects that are already valid, but it can't turn sand into bedrock.
block states and items are immutable or `final`, and the only sink takes its block from a validated local variable or its own NBT.

**dupes and crashes yes, bedrock no.** for that you'd need a new sink, not a race.
