# mod-welcome-gifts — Specification

## Purpose

Give every **new account** a one-time, openable **Box of Welcome Gifts**,
delivered by in-game mail on the first login of the account's first character.
Right-clicking the box yields starter containers (8-slot bags) and starter gear
(rings, a necklace, and both a melee and a caster weapon kit). Implements GitHub
issue #1.

## Behaviour

- The gift is sent from `PlayerScript::OnPlayerFirstLogin`.
- It is sent **once per account**, for the account's *first* character only.
  Detection: at first login the character is already persisted, so the gift is
  sent only when the account owns exactly one character
  (`WelcomeGifts::ShouldSend`). Creating additional characters later does not
  re-trigger it.
  - Known limitation: if a player deletes their only character and creates a new
    one, that new character is again "the first" and will receive the gift.
    Acceptable per the chosen design (no persistent per-account flag table).
- Delivery is by mail (`MailDraft` / `MailSender(MAIL_NORMAL, 0,
  MAIL_STATIONERY_GM)`), subject **"Box of Welcome Gifts"**. By default the mail
  carries a **single openable container item** (entry `900110`, with
  `ITEM_FLAG_HAS_LOOT`); opening it loots the bags + gear from
  `item_loot_template`.
- The mailed item list is configurable (`WelcomeGifts.Items`). Default is the box
  alone. If the list ever exceeds the per-mail attachment cap
  (`MAX_MAIL_ITEMS` = 12) it is split across several mails
  (`WelcomeGifts::PlanMails`).
- Disabled by default (`WelcomeGifts.Enable = 0`).

## Custom items (data/sql/db-world)

All custom items use **no level requirement** (`RequiredLevel = 0`),
`AllowableClass = -1` (any class — weapon proficiency still gates equipping),
and are bind-on-pickup. Item entries `900100`–`900111` (mod-branding uses
`190000+`, mod-reforge uses `900200+`; this range is free).

**Stat philosophy — archetype balance.** The jewelry (`900101`–`900103`) uses
only the *unified* WotLK ratings that benefit every spec equally — Stamina (7),
Crit Rating (32), Haste Rating (36) — so it is intentionally class-neutral. The
weapons are split into two balanced kits so casters and melee get an equivalent
offensive package:

- **Melee kit** — 1H sword ×2, 2H sword, bow (`900104/105/107`). Offense is the
  weapon's physical DPS (~13); stats add Crit + Stamina.
- **Caster kit** — staff, dagger, wand (`900108/109/106`) plus an off-hand tome
  (`900111`). Offense is **Spell Power** (stat type 45) + **Intellect** (type 5);
  the ~13 DPS is nominal (only there to make the item a valid weapon).

The gift gear is **Epic (purple)** quality and reuses
recognizable high-end Blizzard display models so the gift reads as special. Each
`displayid` is chosen from a real item of the matching class/subclass/slot
(verified against `item_template`), which also guarantees a valid inventory
icon and equipped model:

| Entry  | Item                          | `displayid` | Model reused from            |
|--------|-------------------------------|-------------|------------------------------|
| 900100 | Adventurer's Welcome Satchel  | 34780       | Frostweave Bag               |
| 900101 | Welcome Band of Swiftness     | 34189       | Ring of the Godslayer        |
| 900102 | Welcome Band of Precision     | 39126       | Band of the Eternal Champion |
| 900103 | Welcome Pendant of Vigor      | 32395       | Necklace of the Deep         |
| 900104 | Welcome Recruit's Blade       | 52784       | Quel'Serrar                  |
| 900105 | Welcome Greatsword            | 32000       | Ashkandi                     |
| 900106 | Welcome Apprentice Wand       | 35262       | Wand of the Whispering Dead  |
| 900107 | Welcome Recruit's Bow         | 32080       | Heartstriker                 |
| 900108 | Welcome Acolyte's Staff       | 47435       | The Nexus Key                |
| 900109 | Welcome Initiate's Spellblade | 58884       | Fang of Oblivion             |
| 900111 | Welcome Tome of Arcane Secrets| 31805       | Tome of Arcane Domination    |

> **Client patch required (3.3.5a).** A custom item entry is only fully usable
> if it exists in the client's `DBFilesClient/Item.dbc`. The server's item-query
> response supplies only the tooltip **name and stats** (cached in
> `WDB/ItemCache.wdb`); the client reads the **inventory icon**, the **equip slot
> / whether the item is equippable at all**, and the **equipped-weapon class used
> for spell requirement checks** from its own `Item.dbc`. If entries
> `900100`–`900111` are absent from the client's `Item.dbc`, the gifts show a
> name but **no icon**, cannot be **right-click equipped**, and equipped weapons
> raise *"Must have a melee weapon equipped"* on abilities. Clearing `WDB` does
> **not** fix this (it is the wrong cache). See the *Client patch* section below.

| Entry  | Item                          | Slot        | Key stats / role              |
|--------|-------------------------------|-------------|-------------------------------|
| 900110 | Box of Welcome Gifts          | —           | Openable container (mailed)   |
| 900100 | Adventurer's Welcome Satchel  | Bag (8 slot)| ×2 in box                     |
| 900101 | Welcome Band of Swiftness     | Finger      | Haste 10, Stam 7              |
| 900102 | Welcome Band of Precision     | Finger      | Crit 10, Stam 7               |
| 900103 | Welcome Pendant of Vigor      | Neck        | Haste 8, Crit 8, Stam 10      |
| 900104 | Welcome Recruit's Blade       | 1H sword    | Crit 7, Stam 7, ~13 DPS (×2)  |
| 900105 | Welcome Greatsword            | 2H sword    | Crit 8, Stam 10, ~13 DPS      |
| 900107 | Welcome Recruit's Bow         | Bow         | Crit 7, Stam 7, ~13 DPS       |
| 900108 | Welcome Acolyte's Staff       | 2H staff    | SP 30, Int 15, Stam 12, Crit 8|
| 900109 | Welcome Initiate's Spellblade | 1H dagger   | SP 18, Int 8, Stam 7, Crit 7  |
| 900106 | Welcome Apprentice Wand       | Wand        | SP 12, Int 6, Stam 7          |
| 900111 | Welcome Tome of Arcane Secrets| Off-hand    | SP 15, Int 8, Stam 7          |

The mailed item is the box (`900110`). Its `item_loot_template` yields, on open,
2 bags, 2 rings, 1 neck, the melee kit (2×1H sword, 2H sword, bow) and the caster
kit (staff, dagger, wand, off-hand tome) — 13 items, all `Chance` 100,
`GroupId` 0 = guaranteed.

## Client patch (`Item.dbc`)

Because the custom entries do not ship in the retail client, the module provides
a build tool that produces a **client patch MPQ** carrying an `Item.dbc` with the
12 custom rows appended to the stock table. Every player must install this patch
(or the gifts exhibit the icon / equip / weapon symptoms above).

- Tooling lives in `tools/` (pure-Python, standard-library only; run with `uv`).
- Input: the stock `DBFilesClient/Item.dbc` (extracted from the client, or the
  server's `data/dbc/Item.dbc`) as the merge base, plus the module's
  `data/sql/db-world/*.sql` as the **single source of truth** for the custom row
  values — the DBC rows are parsed from the same `INSERT`s that populate
  `item_template`, so the two can never drift.
- Each custom `Item.dbc` row is
  `(id, class, subclass, soundOverrideSubclassId = -1, material, displayId,
  inventoryType, sheatheType)`, taken verbatim from the item's `item_template`
  columns (`class`, `subclass`, `Material`, `displayid`, `InventoryType`,
  `sheath`).
- Output: a valid MPQ v1 archive (`patch-<letter>.mpq`, uncompressed
  `DBFilesClient\Item.dbc`) to drop in the client's `Data/` folder, plus the
  merged loose `Item.dbc` for admins who prefer their own MPQ tooling.
- The tool never mutates the stock base file; it reads it and writes new outputs.

## Configuration

| Option                     | Default                       | Meaning                              |
|----------------------------|-------------------------------|--------------------------------------|
| `WelcomeGifts.Enable`      | `0`                           | Master switch.                       |
| `WelcomeGifts.Mail.Subject`| `Box of Welcome Gifts`        | Mail subject.                        |
| `WelcomeGifts.Mail.Body`   | (welcome text)                | Mail body.                           |
| `WelcomeGifts.Items`       | `900110:1`                    | Whitespace `entry:count` list to mail.|

## Pure core (src/core, unit-tested)

- `ShouldSend(enabled, characterCountIncludingThis)` — gift due only when
  enabled and the account has exactly one character.
- `ParseGiftList(spec)` — parse `"entry:count …"`; count defaults to 1; invalid
  tokens skipped.
- `PlanMails(gifts, maxPerMail)` — split into batches of ≤ `maxPerMail`
  attachment slots (each copy = one slot; a line may straddle a batch boundary).

## Verification

1. Apply the SQL, build with the module, start worldserver.
2. Build the client patch (`tools/`) and install it in the test client's `Data/`
   folder; clear the client's `Cache/` and relog so it re-reads `Item.dbc`.
3. Create a brand-new account and its first character; log in.
4. Confirm a "Box of Welcome Gifts" mail arrives with the single box attachment.
   Take the box, right-click to open, and confirm the bags + gear drop, show
   icons, are right-click equippable at level 1, and that equipped weapons let
   abilities fire (no "Must have a melee weapon equipped").
5. Create a second character on the same account, log in: no new mail.
