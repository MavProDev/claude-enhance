Work through this tank sheet from our cider cellar and give me JSON with how things stood after the last entry.

{{SHEET}}

Fields:
- north_l, south_l, west_l, east_l: litres in each tank at the end
- north_brix, south_brix, west_brix, east_brix: Brix of each tank at the end, two decimals
- north_peak_l: the most North held at any point, counting the opening volume
- drained_l: total litres lost to the drain
- worst_loss_time: time of the one entry that lost the most to the drain, as HH:MM (for a late entry, the time it happened), null if nothing was lost
- short_draws: number of draws that came up short
- last_load_west: code of the last truck load that had any part sent to West, null if none

How our sheets work:
- Capacity is North 4,000 L, South 2,500 L, West 1,800 L, East 1,200 L. From 14:00 on, North can only be filled to 3,600 L; juice already above that level stays where it is, but nothing can be added. Whatever doesn't fit in a tank goes to the drain.
- Loads and transfers are additions. A transfer takes the stated amount out of the first tank, or everything in it if there is less. What then doesn't fit in the second tank is drained, not sent back. A share like "a third of" or "35% of" is a share of what that tank holds at that moment, rounded down to a whole litre.
- A draw is juice leaving for bottling. The figure is what was ordered. If the tank holds less, they take what's there and that counts as a short draw. A transfer that runs out isn't a short draw.
- A keg is 30 L, except for kegs drawn from South, which are 20 L. A barrel is 225 L and 1 hl is 100 L.
- After a tank's inlet is rinsed, the first 40 L of the next addition to that tank goes to the drain. The same happens to the next addition after a tank has been emptied to 0. It's 40 L once, even if there were two rinses or a rinse and an emptying.
- Brix after an addition is the average weighted by volume of what was in the tank and what actually went in (not the drained part). Round it to two decimals, half up, after every addition, and carry on with the rounded figure. An empty tank just takes the Brix of what goes in. Taking juice out doesn't change Brix. In a split load each part has the load's Brix.
- Entries are written in time order, but a "forgot to write this down" entry belongs at the time it says it happened.
- Corrections refer to an entry by the time it was written. Work out the whole day as if the entry had been right from the start. A correction changes only what it mentions, and a later correction of the same thing wins. A cancelled entry never happened, and a correction we say to ignore doesn't count.
- Gauge and dipstick readings, sugar samples, plans and requests don't change anything.

Reply with the JSON object only.
