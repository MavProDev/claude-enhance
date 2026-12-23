Turn this kennel booking message into JSON with name, run, days, meals and meds. Only the JSON object.

{{MESSAGE}}

- name: who the booking is for.
- run: S, M or L depending on how big the dog is. Under 8 kg is S, 8 kg to just under 22 kg is M, 22 kg and up is L.
- days: how long the stay is, as a number.
- meals: number of meals per day, 2 if they don't say. Dogs under a year old get 3, whatever the owner asks for.
- meds: true if there is anything we have to give the dog or put on it, vitamins and joint powder included. False if the owner comes in to do it.
