"""A citation as a reader sees it: a numbered pill with its stars (ADR-1850).

**Presentation, not core.** One drawing of it, shared by the page and by the sign-in door's demo
(`door_demo`), which sits in its own iframe and would otherwise carry a second copy that drifts.
"""

from __future__ import annotations

import html

from . import bionumbers, trust_marks
from .corpus import entry_key

#: Colours are `currentColor` with opacity, so a pill follows the reader's light or dark theme.
CSS = """.sn-pill { display: inline-flex; align-items: center; gap: 0.3em; margin-left: 0.25em;
  padding: 0 0.4em; border: 1px solid rgba(128, 128, 128, 0.45); border-radius: 4px;
  font-size: 0.78em; line-height: 1.55; white-space: nowrap; vertical-align: baseline; }
.sn-pill b { font-weight: 600; }
.sn-pill .sn-stars, .sn-ev .sn-stars { letter-spacing: 0.02em; }
.sn-sim { font-style: italic; opacity: 0.7; }"""


def stars_html(stars: str) -> str:
    """The drawn tier with `sim` set apart: "★★★☆☆ sim ⚠️" is stars, mark, caution."""
    if not stars:
        return ""
    words = stars.split(" ")
    out = [f'<span class="sn-stars">{html.escape(words[0])}</span>']
    for word in words[1:]:
        if word == trust_marks.SIMULATED:
            out.append(f'<span class="sn-sim">{html.escape(word)}</span>')
        else:
            out.append(html.escape(word))
    return " ".join(out)


def pill(number: int, entry_id: str, stars: str) -> str:
    """One citation: the entry's number, then its tier where it has one; the id on hover."""
    title = html.escape(bionumbers.label(entry_key(entry_id)), quote=True)
    inner = f"<b>{number}</b>" + (f" {stars_html(stars)}" if stars else "")
    return f'<span class="sn-pill" title="{title}">{inner}</span>'
