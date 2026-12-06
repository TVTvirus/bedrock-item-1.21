# bedrock item in 1.21+ (why it doesn't seem possible)

people on our server were talking about getting bedrock as an item in survival again, like you can in 1.12 with threadstone.
so i spent a while reading the code and the threadstone archive discord to see if anything like that exists for 1.21.

short answer: **no.** not "nobody found it yet", more like the code path just isn't there.
this repo is the stuff i read and checked, condensed so nobody has to scroll 130k discord messages again.

i'm not a threadstone person, i just read a lot. if something here is wrong, tell me and i'll fix it.

new to all this? read [docs/history.md](docs/history.md) first, it explains the words and why things stop working after 1.12.

## tl;dr

- bedrock has **no loot table** at all. breaking it (piston + tnt) gives you nothing.
- the only thing in the game that turns a block into an item *without* a loot table is a **falling block that can't land**.
- a falling block only gets its block from two places: the gravity block that made it (sand, gravel, etc) or its own **NBT**.
- in survival there's no way to write that NBT yourself. it's op only, creative only, or data the game wrote itself.
- the 1.21.4 async thing ("thrundlestone") is real, but it gives dupes and crashes, not bedrock. details in [docs/async-1.21.4.md](docs/async-1.21.4.md).
- the only real way to have the item in a 1.21 world is to **get it in 1.12 and upgrade the world**.

checked: every release from **1.21.1 to 26.3**, plus the 24 snapshots between 24w33a and 1.21.4-rc3.

## the tree

this is basically working backwards from the item and asking "what would have to happen right before this".

```
bedrock item
└─ something turns a block into an item without a loot table
   ├─ falling block that can't land            <- the only one that matters
   │   └─ need: a falling block entity holding bedrock
   │       ├─ fall() creates it with bedrock
   │       │     └─ fall() only runs from the gravity block's own tick(), with its own state. dead
   │       ├─ change the block of one that already exists
   │       │     └─ only waterlogging and anvil damage do that. dead
   │       └─ load it from NBT that says bedrock
   │             ├─ spawn egg with entity_data      -> op only
   │             ├─ structures / spawners           -> vanilla templates or creative
   │             ├─ another entity's NBT read as a falling block -> no code does this
   │             └─ old 1.12 world upgraded         -> works (legacy route)
   ├─ mooshroom, enderman, minecart display, banner, shulker -> dead (see docs/sinks.md)
   └─ some new sink in a future version          -> worth rechecking each update
```

so the "find X, then find every way to make X" approach kinda stops early here. most of the X's are "code that doesn't exist", and you can't build your way into code that isn't in the game.

## why 1.12 works and 1.21 doesn't

in 1.12 the chain is 3 bugs stacked:

1. **threadstone / async observer lines.** placing or breaking stained glass near a beacon starts a separate thread to recolor the beam. with update suppression and some chunk loading tricks, that thread ends up running a whole observer line in parallel with the main thread.
2. **word tearing.** with more than 256 blockstates in a subchunk each block takes 13 bits, and 64 isn't a multiple of 13, so some entries are split across two longs. two threads writing at once mix bits and you get blocks that shouldn't exist (anvil + water = command block, that kind of thing).
3. **falling block swap.** swap the block inside a falling block entity for the illegal one, drop it on a torch, it pops the item.

in 1.21 (full version by version timeline in [docs/history.md](docs/history.md)):

- the beacon glass thread is gone. it's still there in 1.13.2, but from 1.14 stained glass doesn't call the beacon async anymore.
- since 1.16 the bit storage (`BitStorage`, now `SimpleBitStorage`) packs `64 / bits` values per long and pads the rest, so an entry never sits in two longs. no word tearing.
- `PalettedContainer` reads palette + storage from a single `volatile` snapshot, and two threads writing at once crash on purpose (`ThreadingDetector`).
- neighbor updates aren't recursive anymore. since 1.19 they go through a queue (`CollectingNeighborUpdater`) with a chained update limit, so classic suppression is way weaker.
- and even if you got a bedrock *block* somewhere weird, the falling block never re-reads the world, so there's no "swap" step to abuse.

## the legacy route

the one thing that does work: a falling block or item from 1.12 survives upgrading the world (myren has a video on falling blocks from 1.12 after updating to 1.18).
people do it two ways:

- downgrade the real world to 1.12.2, do falling block there, upgrade back. needs external tools, you lose inventory items on the way down (1.20.5 is the problem), and apparently from 26.1 on you can't downgrade at all without tools.
- make a 1.12 world with the **same seed**, get the stuff there, move those regions into the modern world. some people consider this cheating.

whether that counts as "getting it in 1.21" is up to your server, not the code.

## what would change this

one of these would have to show up in a future version:

1. a new sink that makes an item straight from a block state without a loot table
2. some way for an entity to load NBT that it didn't write itself
3. a new caller of `fall()` that doesn't validate the state, or one that runs off the main thread

if a new version adds any of that, this whole thing needs a recheck. [docs/rechecking.md](docs/rechecking.md) has how.

## docs

- [docs/history.md](docs/history.md): start here. the words, the 1.12 recipe, and which version broke each piece
- [docs/sinks.md](docs/sinks.md): every place that makes an item out of a block, and why each one is dead
- [docs/falling-blocks.md](docs/falling-blocks.md): where a falling block gets its state from, NBT sources, version diffs
- [docs/async-1.21.4.md](docs/async-1.21.4.md): the bundle async, checked against the code
- [docs/threadstone-archive.md](docs/threadstone-archive.md): what the threadstone people already found and tried, condensed
- [docs/rechecking.md](docs/rechecking.md): how to decompile a new version and redo the checks

line numbers are from the decompiled server jar (Mojang mappings, Vineflower). they'll be a bit off if you decompile with something else, but the class and method names match.
no Minecraft code is in this repo, only references and a couple of tiny snippets.

## sources / credits

most of the context comes from the **Threadstone Archive** discord, mainly the `1-21-threadstone`, `1.21.4 Async Updates Applications` and `general-falling-block-swaps` channels.
the 1.21.4 async was found by mikarific, katietheqt, dappls and savwa, and the explanations from maximumg9, glaeos and myren_eario helped a lot.
mikarific's carpet addon for it: https://github.com/Mikarific/Carpet-Thrundlestone-Addition

for 1.12, this playlist explains the whole chain: https://www.youtube.com/playlist?list=PL8r-bvM9ltXOCEQMW_WTvQWUfmwVl528h

everything else is me reading the decompiled code.
