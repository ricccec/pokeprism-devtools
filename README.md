# pokeprism-devtools

Adds [Pokémon Prism](https://www.pokemonprism.com/) support to
[Crystal Studio](https://github.com/ricccec/crystal-studio), plus Prism's own
command-line tools.

Prism's disassembly is not a pokecrystal fork in the places that matter — its map
format, its event-flag scheme, its text engine and its sprite handling all differ.
This package is the adapter that teaches the studio to read and write that tree,
and nine commands that work on it directly.

To work on pokeprism-devtools' own source, see [CONTRIBUTING.md](CONTRIBUTING.md).

## AI disclosure

pokeprism-devtools was developed with substantial assistance from AI coding agents, with humans leading the ideas, architecture, design decisions, testing, and debugging.

We say this openly because AI assistance fundamentally shaped how the project was built. If you're not comfortable using AI-developed software, pokeprism-devtools might not be for you.

## Install

```bash
pip install git+https://github.com/ricccec/pret-toolkit \
            git+https://github.com/ricccec/crystal-studio-sdk \
            git+https://github.com/ricccec/pokeprism-devtools
```

Not on PyPI yet. Every dependency in this family is named by URL in the
same command, which is how pip finds the ones PyPI does not have.
Add `git+https://github.com/ricccec/crystal-studio` to the same command to get the IDE.

Requires Python 3.11 or newer. Installing it alongside `crystal-studio` is what
makes the IDE recognise a Prism checkout; the adapter registers itself through
the `crystal_studio.plugins` entry-point group, with no configuration.

## The commands

```bash
prism-maps                 # list the maps, with their headers
prism-map      MAP         # one map: header, connections, objects, events
prism-mapview  MAP         # render it as blocks
prism-gfx      FILE        # view a graphics file
prism-newmap               # scaffold a new map, wired into the tree
prism-mapfit   MAP         # does it still fit its bank
prism-metatiles            # the tileset's metatile definitions
prism-maplint              # lint the maps, with Prism's own rules
prism-dev                  # build, patch a save, and boot
```

`docs/devtools.md` is the reference. Three further commands — `pret-sym`,
`pret-usage` and `crystal-studio` — arrive with the two packages this one depends
on, and are documented there.

## Credits

Pokémon Prism is developed by [RainbowDevs](https://rainbowdevs.com). This
package is an independent tool for working on its disassembly, and is not
affiliated with or endorsed by RainbowDevs.

Not affiliated with or endorsed by Nintendo, Game Freak, Creatures or The
Pokémon Company. Pokémon is a trademark of Nintendo.

## Licence

MIT. See `LICENSE`.
