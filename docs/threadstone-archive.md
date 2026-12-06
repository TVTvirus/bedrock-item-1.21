# what the threadstone people already found

condensed from the Threadstone Archive discord (read up to early dec 2026). this is the stuff relevant to bedrock in modern versions, not the whole server.

## the general opinion

myren_eario, feb 2026:
> Nobody has any good theory for how to get bedrock items, end portal frame items or any other interesting unobtainables in any 1.13+ version.

the only "unobtainables" known in 1.13+ are minor ones, like armor with invalid enchantments in 1.14.

## differences from 1.12 (from mikarific's pinned message, 4 oct)

- updates aren't recursive: LIFO queue since 1.19, with a limit of 1M chained updates.
- off the main thread, `getBlockEntity` returns null, so async code can't see block entities. the one exception is cleaning up old block entities inside the chunk's `setBlockState` (glaeos).
- no instant tile tick.
- word tearing is impossible: since 1.16 each entry lives in a single `long`, and the JMM guarantees it doesn't split.
- palette and bits are swapped together in one record, so reads don't desync (maximumg9, glaeos).
- the chained update counter can overflow (more than 2.1 billion) and give recursive updates again.

## bedrock specifically

- **1.12** has three or more methods: silk touch on end gateway bedrock (needs a savestate), async + silk touch with word tearing (farms around 1320/h, speedrun in 31 min), and falling block. they all rely on silk touch in 1.12 dropping the block without a loot table.
- **1.21.4**: someone asked about silk touch + a palette race. katietheqt: *"silk touch doesnt work like that anymore, everything is loot tables now"*.
- the b36 (moving piston) was tried too: *"can we explode the b36 and get the bedrock? (you can't)"*, it drops by loot table.

## other things that came up and don't help

- **ghost dimension**: a 1.12.2 thing (there's a 1.14-1.15 version that's described as "quite useless"). someone asked if it could give easy bedrock, nobody followed up.
- **infinite empty shulker box** (LeafcraftSMP, 1.13 to 1.20.2): a dupe, no illegal blocks.
- **async error when loading a swapped tile entity in 1.21.1+**: the chunk loading thread rejecting bad data. nobody got anything out of it.
- bedrock farms, iTear palettes, 1.7/1.8 crystal tower methods: all 1.7 to 1.12.

## the legacy route

- a falling block from 1.12 survives upgrading to 1.18+ (myren has a video: "What to do with your falling blocks from 1.12 after updating to 1.18").
- cactuscreative downgraded a 1.21.11 survival world to 1.12.2 to do falling block and come back (feb-mar 2026). you lose inventory items going down (the 1.20.5 step), so everything went into chests first. putting spawn chunks as read only made them keep populating, which turns off ITT.
- inferjal's alternative: a 1.12 world with the same seed, get the falling blocks there, move the regions. cactus considers that cheating.
