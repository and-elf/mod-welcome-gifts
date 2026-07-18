-- mod-welcome-gifts: fix ranged weapons reporting "Out of range".
--
-- The bow (900107) and wand (900106) were inserted without RangedModRange, so it defaulted to 0.
-- That field is the client-side ranged-attack range multiplier (percent); at 0 the client treats
-- the weapon's range as 0 and every shot/ability reports "Out of range". Ranged weapons need 100.
-- The base install SQL now sets this, but databases where the original file was already applied
-- need this corrective UPDATE. Idempotent, so re-running is harmless.

UPDATE `item_template` SET `RangedModRange` = 100 WHERE `entry` IN (900106, 900107);
