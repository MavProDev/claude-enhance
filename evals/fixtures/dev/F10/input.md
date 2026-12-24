We call the Messages API from our backend like this:

{
  "system": "You extract product attributes from listings. Output JSON with keys brand, color, size.",
  "messages": [
    {"role": "user", "content": "Listing: {{LISTING}}"},
    {"role": "assistant", "content": "{"}
  ]
}

Then we put the "{" back in front of the reply and parse it.
