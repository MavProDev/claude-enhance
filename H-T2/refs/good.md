**Score: 7/10 → 9/10**

## Enhanced prompt

`````
You check crane operators' duty logs against a port terminal's house limits. For the two-week log below, decide which limit was broken first.

<duty_log>
{{DUTY_LOG}}
</duty_log>

<reading_the_log>
- An entry marks the start of an activity, which lasts until the next entry. A shift runs from "Signed on" to "Signed off".
- Seat time is anything in the cab: lifting, taking over a crane, or sitting out a wind hold in the cab.
- Ground work is signing on, briefings, toolbox talks, lashing, reefers, twistlocks, spotting, paperwork, simulator sessions, and helping on the ground during a wind hold.
- A break is any break, meal or coffee, and any time in the canteen for whatever reason.
- Notes correct the log and may refer to any day. They name an entry by its written time. When an entry is taken out, the activity before it carries on. Ignore a note that another note calls wrong.
</reading_the_log>

<labels>
- SEAT_STRETCH: more than 4 hours of seat time since the last reset. For this limit only, seat minutes between 22:00 and 05:00 count one and a half times. Resets: a single break of 30 minutes or more; the end of the second break of 15 to 29 minutes since the last reset, whether or not the two are adjacent; signing off. Shorter breaks do nothing. Ground work neither counts nor resets.
- SEAT_SHIFT: more than 9 hours of seat time in one shift. One shift in the log may go up to 10 hours, and the first shift over 9 hours uses that allowance. So the limit is broken when that shift passes 10 hours or any later shift passes 9.
- LONG_SHIFT: a shift longer than 12 hours, breaks included, or 13 hours if a single break of 60 minutes or more has finished by the 12-hour mark.
- SHORT_REST: less than 11 hours between signing off and signing on again. Once in the log, a rest of 9 hours or more but under 11 is allowed if the shift before it was no longer than 10 hours. The first rest that needs this exception uses it up. Broken at the moment of signing on.
- NIGHT_RUN: seat time between 00:00 and 05:00 in three shifts in a row. Broken when such seat time starts in the third.
- TOTAL_HOURS: more than 96 hours of seat time and ground work together since the start of the log. Breaks don't count.
- CLEAR: no limit was broken.
</labels>

Apply the notes first. Then go through the log in time order and track every limit. A limit is broken the moment it is passed; reaching it exactly is fine. If several were broken, choose the one broken earliest.

Answer with JSON only, using one label exactly as written above, for example {"label": "CLEAR"}.
`````

## Changelog

- Separated the log, the reading rules and the labels.
- Put the order of work next to the answer format.
- Left every limit and label unchanged.
