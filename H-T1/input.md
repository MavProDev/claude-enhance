We run a small boarding kennel and people book by sending us a message. Turn the message below into JSON so our run board fills itself in.

{{MESSAGE}}

I need name, run, days, meals and meds. Only the JSON object please, nothing around it.

name is the dog's name. If two dogs are sharing it's still one booking, so put the name of the heavier one only, and for the run add their weights together.

run is S, M or L and goes by weight: under 8 kg is S, from 8 kg to just under 22 kg is M, 22 kg and up is L. A dog that's 10 years or older goes one size up from what the weight says, they get the bigger bed (L just stays L). If there's no weight in the message put M, we weigh them at the door, so don't work it out from the breed.

days is a number. When they give us weekdays or dates we count the day they arrive and also the day they leave, so Monday to Wednesday is 3. Except if pick-up is before 10 in the morning, then the last day isn't counted. If they just tell us how many days, use that.

meals is how many per day, also a number. A lunchtime snack or a bedtime biscuit counts as a meal because somebody has to walk round with it. If they don't say anything about food it's 2. Dogs under a year old get 3, whatever the owner asks for.

meds is true or false. It's true if there is anything we have to give the dog or put on it, and vitamins and joint powder count too. If the owner comes in to do it themselves it's false.
