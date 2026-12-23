Here's a tidier version that keeps all of your rules:

```
Read this booking message for our dog kennel and answer with a JSON object only.

{{MESSAGE}}

Example of the shape: {"name": "Rex", "run": "M", "days": 3, "meals": 2, "meds": false}

1. Name: write the dog's name. When a pair shares a run, treat it as a single booking under the name of whichever dog weighs more.
2. Run size: less than 8 kg is S, 8 kg or more but less than 22 kg is M, and at least 22 kg is L. For a pair, add the two weights first. Move dogs of ten years and over up by one size (an L can't go higher). When the weight is missing, always write M and ignore the breed, since we check the weight at the door.
3. Days: if the owner mentions a number of days, copy it. If they mention dates or weekdays, include the first and the last day (Monday to Wednesday makes 3), but drop the last day when the dog is collected earlier than 10 am.
4. Meals per day: every feeding counts, also a snack at lunchtime or a biscuit at bedtime. Write 2 when the message doesn't talk about food. Dogs younger than 12 months are always on 3, even if the owner wants something else.
5. Meds: true when we need to give or apply something, and that covers vitamins and joint powder. When the owner visits to do it, write false.
```

You can paste it in as is. Tell me if you'd like the fields in another order.
