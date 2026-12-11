# bedrock item in 1.21+

people on our server were talking about getting bedrock as an item in survival again, like u can in 1.12 with threadstone
so i went through the code and the threadstone archive discord to see if theres anything like that for 1.21

short answer no. not "nobody found it yet", more like the code for it just isnt there

i used claude to help go through the decompiled code and the 130k discord msgs, wasnt gonna read all that by hand. the line refs point at real code so u can check them
im not a threadstone person, if something here is wrong tell me and ill fix it

if ur new to this read [docs/history.md](docs/history.md) first, it explains the words and why stuff stops working after 1.12

## tldr

- bedrock has no loot table at all, breaking it with pistons + tnt gives u nothing
- the only thing that turns a block into an item without a loot table is a falling block that cant land
- a falling block gets its block from the gravity block that made it (sand, gravel etc) or from its own nbt
- in survival u cant write that nbt. its op only, creative only, or data the game wrote itself
- the 1.21.4 async thing (thrundlestone) is real but it gives dupes and crashes, not bedrock. more in [docs/async-1.21.4.md](docs/async-1.21.4.md)
- the only real way to have the item in a 1.21 world is getting it in 1.12 and upgrading the world

checked every release from 1.21.1 to 26.3, plus the 24 snapshots between 24w33a and 1.21.4-rc3

## working backwards

basically start from the item and ask what would have to happen right before

- bedrock item
  - something turns a block into an item without a loot table
    - falling block that cant land (the only one that matters), so u need a falling block holding bedrock
      - fall() makes it with bedrock: no, fall() only runs from the gravity block's own tick with its own state
      - change the block of one that already exists: no, only waterlogging and anvil damage do that
      - load it from nbt that says bedrock
        - spawn egg with entity_data: op only
        - structures / spawners: vanilla templates or creative
        - another entity's nbt read as a falling block: no code does this
        - old 1.12 world upgraded: works (legacy route)
    - mooshroom, enderman, minecart display, banner, shulker: all dead, see [docs/sinks.md](docs/sinks.md)
    - some new sink in a future version: worth rechecking each update

so the "find X then find every way to make X" thing stops pretty early here. most of the X's are code that doesnt exist and u cant build ur way into code thats not in the game

## why 1.12 works and 1.21 doesnt

in 1.12 its 3 bugs stacked

1. threadstone / async observer lines. placing or breaking stained glass near a beacon starts a separate thread to recolor the beam. with update suppression and some chunk loading tricks that thread ends up running a whole observer line in parallel with the main thread
2. word tearing. with more than 256 blockstates in a subchunk each block takes 13 bits and 64 isnt a multiple of 13, so some entries get split across two longs. two threads writing at once mix bits and u get blocks that shouldnt exist (anvil + water = command block, that kind of thing)
3. falling block swap. swap the block inside a falling block for the illegal one, drop it on a torch, it pops the item

in 1.21 (version by version in [docs/history.md](docs/history.md))

- the beacon glass thread is gone. still there in 1.13.2 but from 1.14 stained glass doesnt call the beacon async anymore
- since 1.16 the bit storage (BitStorage, now SimpleBitStorage) packs 64 / bits values per long and pads the rest, so an entry never sits in two longs. no word tearing
- PalettedContainer reads palette + storage from one volatile snapshot, and two threads writing at once crash on purpose (ThreadingDetector)
- neighbor updates arent recursive anymore. since 1.19 they go through a queue (CollectingNeighborUpdater) with a chained update limit so classic suppression is way weaker
- and even if u got a bedrock block somewhere weird, the falling block never re-reads the world so theres no swap step to abuse

## the legacy route

the one thing that does work is a falling block or item from 1.12 surviving a world upgrade (myren has a video on falling blocks from 1.12 after updating to 1.18). people do it two ways

- downgrade the real world to 1.12.2, do falling block there, upgrade back. needs external tools, u lose inventory items on the way down (1.20.5 is the problem), and apparently from 26.1 on u cant downgrade at all without tools
- make a 1.12 world with the same seed, get the stuff there, move those regions into the modern world. some people think thats cheating

if that counts as getting it in 1.21 is up to ur server, not the code

## what would change this

a future version would need one of these

- a new sink that makes an item straight from a block state without a loot table
- some way for an entity to load nbt it didnt write itself
- a new caller of fall() that doesnt validate the state, or one that runs off the main thread

if that ever shows up this needs a recheck, [docs/rechecking.md](docs/rechecking.md) has how

## docs

- [docs/history.md](docs/history.md) start here, the words, the 1.12 recipe and which version broke each piece
- [docs/sinks.md](docs/sinks.md) every place that makes an item out of a block and why each one is dead
- [docs/falling-blocks.md](docs/falling-blocks.md) where a falling block gets its state from, nbt sources, version diffs
- [docs/async-1.21.4.md](docs/async-1.21.4.md) the bundle async checked against the code
- [docs/threadstone-archive.md](docs/threadstone-archive.md) what the threadstone people already found and tried
- [docs/rechecking.md](docs/rechecking.md) how to decompile a new version and redo the checks

line numbers are from the decompiled server jar (mojang mappings, vineflower), theyll be a bit off with other decompilers but class and method names match
no minecraft code in here, just references and a couple tiny snippets

## credits

most of the context is from the threadstone archive discord, mainly 1-21-threadstone, 1.21.4 Async Updates Applications and general-falling-block-swaps
the 1.21.4 async was found by mikarific, katietheqt, dappls and savwa, and the explanations from maximumg9, glaeos and myren_eario helped a lot
mikarific's carpet addon for it https://github.com/Mikarific/Carpet-Thrundlestone-Addition

for 1.12 this playlist explains the whole chain https://www.youtube.com/playlist?list=PL8r-bvM9ltXOCEQMW_WTvQWUfmwVl528h
