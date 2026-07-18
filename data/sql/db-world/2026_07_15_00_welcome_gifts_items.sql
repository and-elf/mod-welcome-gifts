-- mod-welcome-gifts: the "Box of Welcome Gifts" container and its contents.
--
-- A single openable container item (900110, ITEM_FLAG_HAS_LOOT) is mailed to a new account's first
-- character; right-clicking it yields the starter gear via item_loot_template. Entries 900100-900111
-- (mod-branding uses 190000+, mod-reforge uses 900200+, so this range is free).
--
-- All contents have RequiredLevel = 0 and AllowableClass = -1 (weapon proficiency still gates
-- equipping). Jewelry uses the unified ratings that benefit every spec equally in WotLK: Stamina (7),
-- Crit (32), Haste (36). The two weapon kits are balanced per archetype: the melee weapons carry
-- physical DPS (their offense), while the caster weapons (staff/dagger/wand) and the off-hand tome
-- carry Spell Power (45) + Intellect (5) so casters get an equivalent offensive package. Weapons are
-- tuned to ~13 DPS: dps = ((dmg_min + dmg_max) / 2) / (delay / 1000).

DELETE FROM `item_template` WHERE `entry` BETWEEN 900100 AND 900111;

-- The gift container (class 15 = Miscellaneous, Flags 4 = ITEM_FLAG_HAS_LOOT -> right-click to open).
INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `Quality`, `Flags`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `ItemLevel`, `RequiredLevel`, `stackable`, `bonding`, `Material`, `description`) VALUES
    (900110, 15, 0, 'Box of Welcome Gifts', 12331, 4, 4, 0, 0, 0, -1, 1, 0, 1, 1, 0, 'A warm welcome from the realm. Right-click to open.');

-- 8-slot bag (class 1 = Container, InventoryType 18 = Bag, ContainerSlots 8).
INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `Quality`, `Flags`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `ItemLevel`, `RequiredLevel`, `stackable`, `ContainerSlots`, `bonding`, `Material`, `sheath`, `description`) VALUES
    (900100, 1, 0, 'Adventurer''s Welcome Satchel', 34780, 4, 0, 0, 1, 18, -1, 1, 0, 1, 8, 1, 7, 0, 'A gift to help you carry your adventures.');

-- Rings + neck (class 4 = Armor, subclass 0 = Misc). InventoryType 11 = Finger, 2 = Neck.
INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `Quality`, `Flags`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `ItemLevel`, `RequiredLevel`, `stackable`, `bonding`, `Material`, `stat_type1`, `stat_value1`, `stat_type2`, `stat_value2`, `stat_type3`, `stat_value3`, `description`) VALUES
    (900101, 4, 0, 'Welcome Band of Swiftness', 34189, 4, 0, 0, 1, 11, -1, 1, 0, 1, 1, 8, 36, 10, 7, 7, 0, 0, 'A welcome gift for a new adventurer.'),
    (900102, 4, 0, 'Welcome Band of Precision', 39126, 4, 0, 0, 1, 11, -1, 1, 0, 1, 1, 8, 32, 10, 7, 7, 0, 0, 'A welcome gift for a new adventurer.'),
    (900103, 4, 0, 'Welcome Pendant of Vigor', 32395, 4, 0, 0, 1, 2, -1, 1, 0, 1, 1, 8, 36, 8, 32, 8, 7, 10, 'A welcome gift for a new adventurer.');

-- Melee / physical weapons (class 2). subclass: 7 = 1H sword, 8 = 2H sword, 2 = bow.
-- InventoryType: 13 = one-hand, 17 = two-hand, 15 = ranged (bow). Offense comes from physical DPS.
-- RangedModRange is the client-side ranged-attack range multiplier (percent): ranged weapons need
-- 100 or the client treats their range as 0 and every shot/ability reports "Out of range"; melee
-- weapons keep 0.
INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `Quality`, `Flags`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `ItemLevel`, `RequiredLevel`, `stackable`, `bonding`, `Material`, `sheath`, `dmg_min1`, `dmg_max1`, `dmg_type1`, `delay`, `ammo_type`, `RangedModRange`, `MaxDurability`, `stat_type1`, `stat_value1`, `stat_type2`, `stat_value2`, `description`) VALUES
    (900104, 2, 7,  'Welcome Recruit''s Blade', 52784, 4, 0, 0, 1, 13, -1, 1, 0, 1, 1, 1, 3, 20, 32, 0, 2000, 0, 0, 75, 32, 7, 7, 7, 'A welcome gift for a new adventurer.'),
    (900105, 2, 8,  'Welcome Greatsword',      32000, 4, 0, 0, 1, 17, -1, 1, 0, 1, 1, 1, 3, 37, 57, 0, 3600, 0, 0, 120, 32, 8, 7, 10, 'A welcome gift for a new adventurer.'),
    (900107, 2, 2,  'Welcome Recruit''s Bow',  32080, 4, 0, 0, 1, 15, -1, 1, 0, 1, 1, 1, 3, 28, 44, 0, 2700, 2, 100, 65, 32, 7, 7, 7, 'A welcome gift for a new adventurer.');

-- Caster weapons (class 2). subclass: 10 = staff, 15 = dagger, 19 = wand.
-- InventoryType: 17 = two-hand (staff), 13 = one-hand (dagger), 26 = ranged (wand). Offense comes
-- from Spell Power (45) + Intellect (5); the ~13 DPS is nominal so the item is a valid weapon.
-- The wand is a ranged weapon, so RangedModRange = 100 (see the note on the melee kit above); the
-- staff and dagger are melee and keep 0.
INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `Quality`, `Flags`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `ItemLevel`, `RequiredLevel`, `stackable`, `bonding`, `Material`, `sheath`, `dmg_min1`, `dmg_max1`, `dmg_type1`, `delay`, `ammo_type`, `RangedModRange`, `MaxDurability`, `stat_type1`, `stat_value1`, `stat_type2`, `stat_value2`, `stat_type3`, `stat_value3`, `stat_type4`, `stat_value4`, `description`) VALUES
    (900108, 2, 10, 'Welcome Acolyte''s Staff',       47435, 4, 0, 0, 1, 17, -1, 1, 0, 1, 1, 1, 2, 30, 45, 0, 3000, 0, 0, 100, 45, 30, 5, 15, 7, 12, 32, 8, 'A welcome gift for a new spellcaster.'),
    (900109, 2, 15, 'Welcome Initiate''s Spellblade', 58884, 4, 0, 0, 1, 13, -1, 1, 0, 1, 1, 1, 3, 18, 28, 0, 1800, 0, 0, 55, 45, 18, 5, 8, 7, 7, 32, 7, 'A welcome gift for a new spellcaster.'),
    (900106, 2, 19, 'Welcome Apprentice Wand',       35262, 4, 0, 0, 1, 26, -1, 1, 0, 1, 1, 1, 0, 18, 29, 6, 1800, 0, 100, 55, 45, 12, 5, 6, 7, 7, 0, 0, 'A welcome gift for a new spellcaster.');

-- Caster off-hand (class 4 = Armor, subclass 0 = Misc, InventoryType 23 = Held in off-hand).
INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `Quality`, `Flags`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `ItemLevel`, `RequiredLevel`, `stackable`, `bonding`, `Material`, `stat_type1`, `stat_value1`, `stat_type2`, `stat_value2`, `stat_type3`, `stat_value3`, `description`) VALUES
    (900111, 4, 0, 'Welcome Tome of Arcane Secrets', 31805, 4, 0, 0, 1, 23, -1, 1, 0, 1, 1, 0, 45, 15, 5, 8, 7, 7, 'A welcome gift for a new spellcaster.');

-- Contents of the Box of Welcome Gifts (entry 900110). GroupId 0 + Chance 100 = always dropped.
DELETE FROM `item_loot_template` WHERE `Entry` = 900110;
INSERT INTO `item_loot_template`
    (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
    (900110, 900100, 0, 100, 0, 1, 0, 2, 2, 'Box of Welcome Gifts - Adventurer''s Welcome Satchel'),
    (900110, 900101, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Band of Swiftness'),
    (900110, 900102, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Band of Precision'),
    (900110, 900103, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Pendant of Vigor'),
    (900110, 900104, 0, 100, 0, 1, 0, 2, 2, 'Box of Welcome Gifts - Welcome Recruit''s Blade'),
    (900110, 900105, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Greatsword'),
    (900110, 900106, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Apprentice Wand'),
    (900110, 900107, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Recruit''s Bow'),
    (900110, 900108, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Acolyte''s Staff'),
    (900110, 900109, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Initiate''s Spellblade'),
    (900110, 900111, 0, 100, 0, 1, 0, 1, 1, 'Box of Welcome Gifts - Welcome Tome of Arcane Secrets');
