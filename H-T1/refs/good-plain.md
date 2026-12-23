Here's a clearer version of your prompt. I grouped the rules and kept all the field names as they were.

`````
Here is a day's tank sheet from a cider cellar:

{{SHEET}}

Calculate the position after the final entry and return one JSON object, with no other text, holding these keys: north_l, south_l, west_l, east_l (closing litres); north_brix, south_brix, west_brix, east_brix (closing Brix, 2 decimals); north_peak_l (highest volume North reached, including at opening); drained_l (all litres drained); worst_loss_time (HH:MM of the entry with the biggest drain loss, using the real time for late entries, null if no loss); short_draws (how many draws fell short); last_load_west (code of the latest truck load that went at least partly to West, or null).

**Reading the sheet**
Put any "forgot to write this down" entry at the time it happened. Corrections point to an entry by its written time; redo the day as though the entry had been correct all along. They only alter what they mention, the latest one on the same point counts, a cancelled entry is removed, and a correction marked to be ignored is dropped. Skip gauge and dipstick readings, sugar samples, plans and requests.

**Tanks**
North takes 4,000 L, South 2,500 L, West 1,800 L and East 1,200 L. After 14:00 (inclusive) North may only be filled up to 3,600 L, though juice already above that can stay. Excess goes down the drain. The first 40 L of the next load or transfer into a tank is also drained if its inlet has been rinsed or the tank has been run down to 0 since the last addition (40 L in total, not per rinse).

**Movements**
Transfers move the stated amount or, if less, everything in the source tank; whatever the receiving tank can't hold is drained. Fractions and percentages apply to the source tank's contents at that moment, rounded down to whole litres. Draws are orders from bottling: when the tank has less than ordered, take what is left and count it as short. Transfers are never counted as short. Kegs are 30 L, or 20 L from South; barrels 225 L; hl 100 L.

**Brix**
After each addition, set the tank's Brix to the volume-weighted mean of the old contents and the juice that really went in (not the drained part), rounded half up to 2 decimals, and use that rounded value from then on. An empty tank takes the incoming Brix. Draws and outgoing transfers don't affect it. Both halves of a split load share its Brix.
`````
