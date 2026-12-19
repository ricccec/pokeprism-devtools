# Contributing to pokeprism-devtools

This page is for working on pokeprism-devtools' own source. To use the
commands or the Crystal Studio support, the [README](README.md) is enough.

## Setting up

Clone the repository and install it in editable mode, with the static-check
tools. Name its dependencies by URL, because none of them is on PyPI;
`crystal-studio` is optional, for trying the adapter in the IDE:

```bash
git clone https://github.com/ricccec/pokeprism-devtools
cd pokeprism-devtools
python3 -m venv .venv && . .venv/bin/activate
pip install git+https://github.com/ricccec/pret-toolkit \
            git+https://github.com/ricccec/crystal-studio-sdk \
            git+https://github.com/ricccec/crystal-studio \
            -e '.[checks]'
```

> Name them in the same `pip install` as `-e '.[checks]'`: pip resolves the
> bare dependency names only against URLs given in the same command.

## The package

The import name is `pokeprism_devtools`: the adapter and Prism's data model are
in `pokeprism_devtools.prism`, and each command has its own package beside it.
It imports `pret_toolkit` and `crystal_studio_sdk.contract`. It does **not** import
`crystal_studio`: an adapter never reaches up into the IDE, which is the whole
point of the plugin seam.

## Running the tests

The suite runs on [`pret-test`](https://github.com/ricccec/pret-toolkit/blob/main/docs/pret-test.md),
which comes with pret-toolkit:

```bash
pret-test               # pyflakes, then the tests, against the pinned trees
pret-test --checks      # only the static checks
pret-test --worktree    # the tests against your own checkouts, edits and all
```

Many tests read a **real Prism tree** rather than a fixture, because what they
check is whether the reader agrees with an actual tree. This repository pins
these trees, in `pyproject.toml` under `[tool.pret-test.upstreams]`:

| Repository | Pinned commit |
|---|---|
| [ricccec/pokeprism](https://github.com/ricccec/pokeprism) (Pokémon Prism v0.95.0254) | `aafe54a` |
| [pret/pokecrystal](https://github.com/pret/pokecrystal) | `31880ea` |

Test cases that need a built ROM skip until you run `make` in the pinned copy;
`pret-test --fetch` prints where it is.

## Before you open a pull request

- `pret-test` passes, with no new skips you can't explain.
