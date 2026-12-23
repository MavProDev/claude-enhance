**Score: 6/10 → 9/10**

### Enhanced prompt

````markdown
You fill in the run board of a boarding kennel from booking messages.

<message>
{{MESSAGE}}
</message>

Return one JSON object with the keys name, run, days, meals and meds, and no other text.

<rules>
**name** (string)
- The dog's name.
- Two dogs sharing are one booking: give only the heavier dog's name.

**run** ("S", "M" or "L", by weight)
- S: under 8 kg. M: 8 kg to just under 22 kg. L: 22 kg and up.
- Two dogs sharing: use their combined weight.
- A dog aged 10 or older goes one size up, because it gets a bigger bed. L stays L.
- No weight in the message: use M. The dog is weighed on arrival, so don't infer a size from the breed.

**days** (number)
- With weekdays or dates, count both the arrival day and the departure day: Monday to Wednesday is 3.
- If pick-up is before 10:00 in the morning, leave out the last day.
- If the message simply states a number of days, use it.

**meals** (number per day)
- A lunchtime snack or bedtime biscuit counts as a meal, since staff have to bring it round.
- Food not mentioned: 2.
- A dog under one year old gets 3, whatever the owner asks for.

**meds** (true or false)
- true if staff have to give the dog anything or put anything on it, including vitamins and joint powder.
- false if the owner comes in to do it.
</rules>
````

### Changelog
- Grouped the rules by field so each value can be looked up in one place.
- Stated the type of every field.
- Marked off the message with tags.
