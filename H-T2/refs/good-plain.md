I've turned your prompt into three steps and put the limits in a table, which should make it easier to follow:

`````
You'll get a crane operator's duty log covering two weeks. Work out which house limit the operator broke first, and reply with nothing but JSON in the form {"label": "CLEAR"}.

Log:
{{DUTY_LOG}}

**Step 1: fix the log.** The notes are corrections and can be about any day. They identify an entry by the time written in the log. Remove an entry if told to, in which case the previous activity continues. Disregard any note that a later note says is wrong.

**Step 2: sort the time.** Every activity runs until the next entry, and a shift goes from sign-on to sign-off.
| Type | What it covers |
|---|---|
| Seat | in the cab: lifting, taking over a crane, waiting out wind in the cab |
| Ground | sign-on, briefing, toolbox talk, lashing, reefers, twistlocks, spotting, paperwork, simulator, helping below during a wind hold |
| Break | break, meal, coffee, all canteen time |

**Step 3: find the earliest breach.** You breach a limit by going over it, not by hitting it exactly.
| Label | Breached when |
|---|---|
| SEAT_STRETCH | seat time since the last reset goes over 4 h. Between 22:00 and 05:00 each seat minute counts as 1.5, for this row only. A break of 30+ min resets it, as does the end of a second 15–29 min break since the last reset (not necessarily consecutive), and signing off. Breaks under 15 min and ground work have no effect. |
| SEAT_SHIFT | seat time in a shift goes over 9 h. The first shift in the log to do so is allowed 10 h instead; after that it's 9 h for all. |
| LONG_SHIFT | the shift, breaks included, goes over 12 h, or over 13 h if one 60+ min break was finished before the 12 h point. |
| SHORT_REST | the operator signs on less than 11 h after signing off. Once per log this is let through: the first rest under 11 h but at least 9 h that follows a shift of at most 10 h. |
| NIGHT_RUN | seat time between 00:00 and 05:00 begins in a third consecutive shift that has it. |
| TOTAL_HOURS | seat plus ground time since the log began goes over 96 h (breaks excluded). |
| CLEAR | nothing was breached. |
`````
