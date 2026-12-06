# why it stops working after 1.12 (start here if you're new)

if you've never heard of threadstone this is the page to read first. it explains the pieces of the 1.12 trick, and then which version broke each one.
everything in the timeline was checked in the decompiled jars, not just taken from discord.

## the words you'll see everywhere

- **main thread**: minecraft runs the world on one thread, one thing after another. that's what keeps everything consistent.
- **async / another thread**: code that runs at the same time as the main thread. if both touch the same block at once, weird stuff happens. that's the whole game here.
- **palette / bit storage**: a chunk section (16x16x16) doesn't store "stone, stone, dirt...". it keeps a short list of the blocks it uses (the palette) and stores small numbers pointing into it, packed tight inside `long`s.
- **word tearing**: when one value is split across two `long`s, a thread can read half old and half new. you get a number that was never written, so a block that was never placed. that's how illegal blocks show up.
- **update suppression**: making a chain of block updates crash or stop on purpose, so the game skips the rest of what it was doing and leaves things half done.
- **loot table**: a data file that says what a block drops. bedrock's says nothing. if a drop goes through the loot table, bedrock gives zero.
- **falling block**: the entity that sand turns into while it falls. if it can't land (on a torch, for example) it drops its block as an item, *without* asking any loot table. that's the exit door for illegal blocks.

## the 1.12 recipe

1. get code running on **another thread**. in 1.12, placing or breaking stained glass near a beacon hands the beam color update to a separate thread, and with suppression + chunk tricks that thread ends up running a whole redstone line.
2. use it to **write blocks at the same time** as the main thread → word tearing → illegal block states.
3. turn that into an item. either **silk touch** (in 1.12 it drops `new ItemStack(block)` straight from code, no loot table) or a **falling block swap** dropped on a torch.

each version after that removed one piece.

## timeline (verified)

| version | what changed | what it kills |
|---|---|---|
| **1.12.2** | everything works. no block loot tables in the jar at all, drops are hardcoded | nothing, this is the good version |
| **1.13** | stained glass *still* sends the beacon update to another thread (`ListeningExecutorService.submit` in the 1.13.2 jar). but chunk sections get a lock: two threads **writing** at once crash (*"Writing into PalettedContainer from multiple threads"*). block drops are still hardcoded | writing at the same time. reading can still tear though, so 1.13 is an **open problem**, not dead |
| **1.14** | **615 block loot tables** show up, silk touch included (e.g. `glass.json` uses a `match_tool` silk touch condition). bedrock is `noDrops()`. and stained glass no longer calls the beacon async | silk touch as an exit, and the beacon thread |
| **1.15** | bit storage still splits values across two `long`s (`BitStorage.get` reads `data[i]` and `data[i+1]` when it crosses) | nothing new, tearing is still possible in theory |
| **1.16** | bit storage packs `64 / bits` values per `long` and pads the rest. one value = one `long` | **word tearing**. since a `long` read is atomic on 64 bit java, there's nothing to split anymore |
| **1.19** | block updates go through a queue (`CollectingNeighborUpdater`) with a limit (`max-chained-neighbor-updates`, 1,000,000 by default) instead of recursing | most classic update suppression |
| **1.21.2-1.21.4** | a new async shows up through the bundle packet ("thrundlestone") | nothing back. it gives dupes, not bedrock, see [async-1.21.4.md](async-1.21.4.md) |
| **26.1** | ships unobfuscated, and you can't downgrade worlds without external tools anymore | makes the legacy route harder |

and on top of all that, in every modern version the falling block takes its block from a local variable that was already checked, so there's no "swap" step to race against ([falling-blocks.md](falling-blocks.md)).

## so where are people actually working

- **1.12**: everything is possible, people build farms and speedruns.
- **1.13**: there's a long thread in the threadstone archive called *"Open Problem: 1.13 Falling Block or Word Tearing"* (since 2022). the plan was silk touching rails and hoping a torn read returns bedrock. the hard part is the write lock and that there's basically one async thread to work with. nobody finished it.
- **1.14+**: no theory for bedrock or any major unobtainable. the 1.21.4 async is the most broken thing found so far and it doesn't get there.

if you want to get into this, start with 1.12. the playlist linked in the README explains the whole chain step by step.

## where this was checked

| claim | where |
|---|---|
| no block loot tables in 1.12.2 / 1.13.2 | server jars, no `loot_tables/blocks/` |
| beacon async in 1.13.2 | obfuscated jar: stained glass (`bhv`) calls the beacon (`bcp.a`), which calls `ListeningExecutorService.submit` |
| write lock from 1.13 | 1.13.2 jar has the *"Writing into PalettedContainer from multiple threads"* string, 1.12.2 doesn't. 1.14.4 `PalettedContainer.java:30-54` (`ReentrantLock`) |
| loot tables + bedrock `noDrops()` in 1.14 | 1.14.4: 615 files in `loot_tables/blocks/`, `Blocks.java:88`, `Block.java:448-456` |
| beacon async gone in 1.14 | 1.14.4 `StainedGlassBlock` / `BeaconBlock` have no executor |
| split reads up to 1.15 | 1.15.2 `BitStorage.java:64-76` |
| padding from 1.16 | 1.16.5 `BitStorage.java:221, :266-272` |
| update queue from 1.19 | 1.19 `CollectingNeighborUpdater` (not in 1.18.2), `Level.java:136`, `DedicatedServerProperties.java:73` |
