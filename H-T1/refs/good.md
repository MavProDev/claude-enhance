**Score: 7/10 → 9/10**

## Enhanced prompt

`````
You are reconciling one day of a cider cellar's tank sheet. A program parses your reply, so the figures have to be exact.

<sheet>
{{SHEET}}
</sheet>

First apply the corrections and put late entries in their place, then go through the day entry by entry, keeping each tank's litres and Brix up to date.

<rules>
1. Capacities: North 4,000 L, South 2,500 L, West 1,800 L, East 1,200 L. From 14:00 on, North fills only to 3,600 L. Juice already above 3,600 L stays, but nothing can be added. Anything that doesn't fit in a tank goes to the drain.
2. Loads and transfers are additions. A transfer takes the stated amount from the source tank, or all of it if there is less. What doesn't fit in the destination is drained, not returned. A share ("a third of", "35% of") is of what the source holds at that moment, rounded down to a whole litre.
3. A draw is juice leaving for bottling, and its figure is the amount ordered. If the tank holds less, take what is there and count one short draw. A transfer that runs out is not a short draw.
4. Units: a keg is 30 L, but 20 L when drawn from South. A barrel is 225 L. 1 hl is 100 L.
5. After an inlet rinse, the first 40 L of the next addition to that tank is drained. The same applies to the next addition after a tank has been emptied to 0. It is 40 L once, however many rinses or emptyings came before it.
6. Brix after an addition is the volume-weighted average of what was in the tank and what actually went in, leaving out the drained part. Round to two decimals, half up, after every addition and continue with the rounded figure. An empty tank takes the Brix of what goes in. Removing juice leaves Brix unchanged. Both parts of a split load have the load's Brix.
7. A "forgot to write this down" entry belongs at the time it says it happened.
8. Corrections name an entry by the time it was written. Treat the corrected entry as right from the start, so later overflows and short draws may change. A correction changes only what it mentions, and a later correction of the same thing wins. A cancelled entry never happened. A correction the sheet says to ignore has no effect.
9. Gauge and dipstick readings, sugar samples, plans and requests change nothing.
</rules>

<fields>
- north_l, south_l, west_l, east_l: litres at the end
- north_brix, south_brix, west_brix, east_brix: Brix at the end, two decimals
- north_peak_l: the most North held at any point, opening volume included
- drained_l: total litres drained
- worst_loss_time: HH:MM of the single entry that drained the most (for a late entry, when it happened), or null if nothing was drained
- short_draws: number of short draws
- last_load_west: code of the last truck load with any part sent to West, or null
</fields>

Reply with the JSON object only.
`````

## Changelog

- Put the sheet in its own section so it stays apart from the rules.
- Numbered the rules and stated the order of work.
- Kept every field name and figure.
