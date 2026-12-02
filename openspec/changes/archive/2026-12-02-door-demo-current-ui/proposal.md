## Why

The door's demo draws citations as grey superscript identifiers. The app has drawn numbered pills
with trust stars since `add-answer-view-redesign`, so the door shows an app that no longer exists.

## What Changes

- The demo draws the app's pills. An entry in the curated tier has its stars; one in no tier has
  none. Questions and answers are unchanged; there is no evidence panel and no simulated mark.

## Capabilities

### Modified Capabilities
- `user-identity`: "The sign-in door may play a demo drawn from real answers": the citations are
  numbered pills, starred only where the entry is in a tier.

## Impact

- `src/numera_ask/door_demo.py`, `door_demo.json`, `pills.py` (moved out of `web.py`); ADR-2250.
