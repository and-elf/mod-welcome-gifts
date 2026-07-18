"""Build the client-side ``Item.dbc`` patch MPQ for mod-welcome-gifts.

The 3.3.5a client reads an item's icon, equip slot and equipped-weapon class from
its own ``DBFilesClient/Item.dbc``; custom item entries must therefore be present
in that file or they show no icon, cannot be equipped, and are not recognised as
weapons. This package merges the module's custom rows into the stock ``Item.dbc``
and packages the result as an MPQ patch the client can load. Pure standard library.
"""

__all__ = ["dbc", "itemsql", "mpq"]
