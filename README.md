# mod-welcome-gifts

An AzerothCore module that mails a one-time, openable **Box of Welcome Gifts** to
the first character of every new account. Opening the box yields 8-slot bags plus
starter gear (rings, a necklace and a mixed weapon set).

Implements [issue #1](https://github.com/and-elf/azerothcore-playerbots/issues/1).

## Behaviour

- Sent on `OnPlayerFirstLogin`, **once per account** (the account's first
  character only). Later characters do not re-trigger it.
- Delivered by GM-stationery mail (subject "Box of Welcome Gifts"). The mail
  carries a single openable container item; right-click it to loot the gear.
- Disabled by default — set `WelcomeGifts.Enable = 1`.

## Custom items

The module ships custom item templates (entries `900100`–`900111`) in
[data/sql/db-world](data/sql/db-world): the openable box (`900110`) and its
contents — all with **no level requirement**, equippable by any class, combining
Stamina / Crit / Haste; weapons tuned to ~13 DPS. The SQL is applied
automatically by the AzerothCore DB updater.

See [docs/SPEC.md](docs/SPEC.md) for the full item table and design notes.

## Client patch (required)

Because these are **custom** item entries, the 3.3.5a client must have them in its
`DBFilesClient/Item.dbc` or the gifts show **no icon**, cannot be **right-click
equipped**, and equipped weapons raise *"Must have a melee weapon equipped"* on
abilities. The client gets an item's name/stats from the server (cached in
`WDB/`), but reads the icon, equip slot and equipped-weapon class from its own
`Item.dbc` — so clearing `WDB/` does **not** fix it.

The [tools/](tools) directory builds a client patch MPQ that merges the module's
12 custom rows into a stock `Item.dbc` (the SQL is the single source of truth, so
the DBC never drifts from `item_template`):

```bash
cd tools
uv run welcome-gifts-patch --base-dbc /path/to/stock/Item.dbc
```

Use your server's extracted `data/dbc/Item.dbc` (or any stock 3.3.5a `Item.dbc`)
as `--base-dbc`. Outputs land in `tools/dist/`:

- `patch-4.mpq` — drop into each player's client `Data/` folder, then have them
  **clear `Cache/` and relog**. (Rename with `--patch-name` if `patch-4` is taken;
  a later letter/number wins over the client's own patches.)
- `Item.dbc` — the merged loose file, if you prefer your own MPQ tooling.

## Install

1. Clone into `modules/` and rebuild (`-DMODULES=static` or `dynamic`).
2. Copy `conf/mod_welcome_gifts.conf.dist` to your config dir as
   `mod_welcome_gifts.conf` and set `WelcomeGifts.Enable = 1`.
3. Start worldserver; the custom-item SQL applies on boot.
4. Build and distribute the **client patch** (see above) — required for icons,
   equipping, and weapon recognition.

## Configuration

See [conf/mod_welcome_gifts.conf.dist](conf/mod_welcome_gifts.conf.dist).

## Tests

Pure decision logic (`src/core`) has a standalone GoogleTest target:

```bash
cmake -S tests/standalone -B build/tests
cmake --build build/tests && ctest --test-dir build/tests --output-on-failure
```

The client-patch tool ([tools/](tools)) has its own Python test suite (pure
standard library):

```bash
cd tools && uv run pytest
```
