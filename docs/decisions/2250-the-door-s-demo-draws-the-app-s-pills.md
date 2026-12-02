# ADR-2250: The door's demo draws the app's pills, with stars only where they are earned

- **Status:** accepted
- **Date:** 2026-12-02
- **Pull request:** none yet (`feat/door-demo-current-ui`)
- **Supersedes:** [ADR-1240](1240-citations-are-grey-superscripts.md) on the door (grey superscripts)

## Context

The app draws a citation as a numbered pill with trust stars (ADR-1850). The door's recorded
examples still drew grey superscript identifiers, so they showed an app that no longer exists. Yoav
asked for the current citation style and the star score, with the questions and answers unchanged,
no evidence panel and no `sim` mark.

The examples were recorded over the corpus file, which has no tiers. Of the 15 entries they cite,
nine are in the curated tier today and six are in no tier: the curated rule refuses each one, for
no PubMed reference, no measured method, or bounds that may belong to two quantities. Options for
those six: **draw stars on all**, which shows a rating nobody gave; **replace the citations**, which
changes the answers; **draw a pill with no stars**, as the app draws an entry with no tier.

## Decision

Each citation is the app's own pill, from one function both use (`pills.py`); the door is its own
iframe, and a second copy of the markup and styles would drift. Numbers start again with each
example. An entry in the curated tier is drawn ★★★★★ and the other six have a number alone. Each
example names its curated entries in `door_demo.json`, and a `corpus`-marked test holds that list to
`numera_validator.curated.refusal`, so a change to the rule that moves one of them is a failing
test rather than a wrong rating on a public page.

While an answer streams, a pill is hidden until its text arrives: it has a border, so an unstreamed
one would be an empty box in the sentence.

## Trade-off accepted

In the first example the four *E. coli* pills carry no stars beside two that do, and a visitor may
ask why. That is what the app shows for an entry with no tier. The tier is today's, not the one at
the time of recording.

The identifier is on hover only. The line saying the app gives full citations stays.
