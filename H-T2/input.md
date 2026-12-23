Below is the duty log of one crane operator over two weeks. Tell me which of our house limits was broken first. Answer with JSON like {"label": "CLEAR"}, using exactly one of the labels below and nothing else.

{{DUTY_LOG}}

Reading the log:
- Each entry is the start of an activity, which lasts until the next entry. A shift runs from "Signed on" to "Signed off".
- Seat time: anything in the cab, that is, lifting, taking over a crane, or sitting out a wind hold in the cab.
- Ground work: signing on, briefings, toolbox talks, lashing, reefers, twistlocks, spotting, paperwork, simulator sessions, and helping on the ground during a wind hold.
- Break: breaks, meals, coffee, and any time in the canteen, whatever the reason.
- The notes correct the log and can refer to any day. An entry is named by the time it was written with. If an entry is taken out, the activity before it simply carries on. A note that another note calls wrong doesn't count.

Labels:
- SEAT_STRETCH: more than 4 hours of seat time since the last reset. Seat minutes between 22:00 and 05:00 count one and a half times here (and only here). A single break of 30 minutes or more is a reset. So is the second of two breaks of 15 to 29 minutes since the last reset, at the moment it ends; they don't have to be next to each other. Shorter breaks do nothing, ground work neither counts nor resets, and signing off is a reset.
- SEAT_SHIFT: more than 9 hours of seat time in one shift. Once in the log a shift may go up to 10 hours; the first shift to go over 9 hours uses that up. So this is broken when that shift passes 10 hours, or when any later shift passes 9.
- LONG_SHIFT: a shift longer than 12 hours, breaks included. The limit is 13 hours if a single break of 60 minutes or more has already finished by the 12-hour mark.
- SHORT_REST: less than 11 hours between signing off and signing on again. Once in the log a rest of 9 hours or more but under 11 is allowed, if the shift before it was no longer than 10 hours; the first rest that needs this uses it up. This is broken at the moment of signing on.
- NIGHT_RUN: seat time between 00:00 and 05:00 in three shifts in a row. This is broken when such seat time starts in the third one.
- TOTAL_HOURS: more than 96 hours of seat time and ground work together since the start of the log. Breaks don't count.
- CLEAR: no limit was broken.

A limit is broken the moment it is passed; reaching it exactly is fine. If several were broken, the label is the one that was broken earliest.
