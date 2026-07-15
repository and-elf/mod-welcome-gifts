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

The module ships custom item templates (entries `900100`–`900110`) in
[data/sql/db-world](data/sql/db-world): the openable box (`900110`) and its
contents — all with **no level requirement**, equippable by any class, combining
Stamina / Crit / Haste; weapons tuned to ~13 DPS. The SQL is applied
automatically by the AzerothCore DB updater.

See [docs/SPEC.md](docs/SPEC.md) for the full item table and design notes.

## Install

1. Clone into `modules/` and rebuild (`-DMODULES=static` or `dynamic`).
2. Copy `conf/mod_welcome_gifts.conf.dist` to your config dir as
   `mod_welcome_gifts.conf` and set `WelcomeGifts.Enable = 1`.
3. Start worldserver; the custom-item SQL applies on boot.

## Configuration

See [conf/mod_welcome_gifts.conf.dist](conf/mod_welcome_gifts.conf.dist).

## Tests

Pure decision logic (`src/core`) has a standalone GoogleTest target:

```bash
cmake -S tests/standalone -B build/tests
cmake --build build/tests && ctest --test-dir build/tests --output-on-failure
```
