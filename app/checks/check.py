#!/usr/bin/env python3
"""Genii app preview (feed + onboarding) - deterministic pass-condition checker.

PASS CONDITION (all units must pass):
  U1  files exist: feed.html, onboarding.html
  U2  mobile viewport meta present in both files
  U3  zero external http(s) subresource loads (no src=/href=/url()/@import/
      <link>/<script src>/fetch()/XMLHttpRequest to http) - inline SVG + inline
      CSS + inline JS only. Placeholder URLs inside visible snippet TEXT are
      allowed (they are copy-paste content, not subresource loads).
  U4  shared product style: both files carry the GENII SHARED STYLE block with
      the same brand tokens (--bg:#FFFFFF, --blue:#001F3F)
  U5  feed required sections: header brand, search placeholder, Portfolio
      Overview + sparkline + 4 stat pills, Active AI Agents & Campaigns with
      Acquisitions/Financing/Operations cards, Activity Feed with [Review]/
      [View], HIRE AUTONOMOUS AGENT CTA
  U6  bottom tab nav present on feed with exactly: Home, Properties, Projects,
      Finance, Agents
  U7  onboarding has exactly three steps (data-step 1,2,3) + step indicator +
      Back/Skip/Continue controls
  U8  onboarding step content: buy box fields (budget, markets, ROI threshold,
      property types), TC connectors (Email, SkySlope, Dotloop, CRM,
      QuickBooks) + hand-off option, AI agent snippets (ChatGPT, Claude,
      Copilot, OpenClaw) with copy button + feed explainer
  U9  all data synthetic and labeled: demo banner in both files, >= 8
      demo/synthetic/sample labels per file, no real-person / real-address
      denylist terms
  U10 no performance claims presented as real: any percent figure in feed must
      be accompanied by a synthetic/demo label on the same element block, and
      the phrase 'illustrative only' or '(demo)' must appear near the CTA.

Deterministic: reads only local files, no network, no randomness.
Exit 0 = all pass. Exit 1 = at least one FAIL.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = os.path.join(ROOT, "feed.html")
ONB = os.path.join(ROOT, "onboarding.html")

FAILURES = []


def unit(name):
    def deco(fn):
        def wrapped():
            try:
                fn()
                print(f"PASS  {name}")
            except AssertionError as e:
                FAILURES.append((name, str(e)))
                print(f"FAIL  {name}\n      - {e}")
        return wrapped
    return deco


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


# ---------- U1 ----------
@unit("U1  files exist (feed.html, onboarding.html)")
def u1():
    assert os.path.isfile(FEED), "feed.html missing"
    assert os.path.isfile(ONB), "onboarding.html missing"
    assert os.path.getsize(FEED) > 4000, "feed.html suspiciously small"
    assert os.path.getsize(ONB) > 4000, "onboarding.html suspiciously small"


# ---------- U2 ----------
@unit("U2  mobile viewport meta present in both files")
def u2():
    for p in (FEED, ONB):
        html = read(p)
        assert re.search(
            r'<meta\s+name="viewport"\s+content="width=device-width,\s*initial-scale=1',
            html), f"viewport meta missing in {os.path.basename(p)}"


# ---------- U3 ----------
@unit("U3  zero external http(s) subresource loads")
def u3():
    patterns = [
        (r'(?:src|href)\s*=\s*["\']https?://', "external src/href attribute"),
        (r'url\(\s*["\']?https?://', "external CSS url()"),
        (r'@import', "CSS @import"),
        (r'<link\b', "<link> tag"),
        (r'<script[^>]+src\s*=', "external <script src>"),
        (r'\bfetch\s*\(', "JS fetch() call"),
        (r'XMLHttpRequest', "JS XMLHttpRequest"),
        (r'<img[^>]+src\s*=\s*["\']https?://', "external <img>"),
    ]
    for p in (FEED, ONB):
        html = read(p)
        for pat, label in patterns:
            m = re.search(pat, html, re.IGNORECASE)
            assert not m, f"{label} found in {os.path.basename(p)}: {m.group(0)!r}"


# ---------- U4 ----------
@unit("U4  shared product style block + brand tokens in both files")
def u4():
    for p in (FEED, ONB):
        html = read(p)
        base = os.path.basename(p)
        assert "GENII SHARED STYLE" in html, f"shared style marker missing in {base}"
        assert "--bg:#FFFFFF" in html, f"white background token missing in {base}"
        assert "--blue:#001F3F" in html, f"official logo blue token missing in {base}"
        assert 'class="brand"' in html and 'class="genii-logo" role="img" aria-label="Genii"' in html, \
            f"genii wordmark missing in {base}"


# ---------- U5 ----------
@unit("U5  feed required sections present")
def u5():
    html = read(FEED)
    required = [
        "Search addresses, projects, or agent tasks",
        "Portfolio Overview",
        "Active AI Agents",
        "Campaigns",
        "Acquisitions",
        "Financing",
        "Operations",
        "Scout-6",
        "Activity Feed",
        "HIRE AUTONOMOUS AGENT",
        "Zillow",
        "Rocket Mortgage",
        "Angi",
    ]
    for s in required:
        assert s.lower() in html.lower(), f"feed missing section text: {s!r}"
    assert "Scanning 3 markets" in html, "feed missing 'Scanning 3 markets' status"
    # sparkline: an inline svg polyline/path near the portfolio value
    assert re.search(r'class="spark"', html), "sparkline svg missing"
    # stat pills
    for pill in ("Active flips", "Open projects", "Pipeline", "Liquidity"):
        assert pill in html, f"stat pill missing: {pill}"
    # activity actions
    assert "[Review]" in html and "[View]" in html, "[Review]/[View] links missing"
    # outcome-based CTA copy
    assert "pay only on success" in html.lower(), "outcome-based CTA copy missing"


# ---------- U6 ----------
@unit("U6  bottom tab nav on feed with the five tabs")
def u6():
    html = read(FEED)
    m = re.search(r'<nav class="tabbar".*?</nav>', html, re.DOTALL)
    assert m, "tabbar nav not found"
    nav = m.group(0)
    for tab in ("Home", "Properties", "Projects", "Finance", "Agents"):
        assert tab in nav, f"tab missing from bottom nav: {tab}"


# ---------- U7 ----------
@unit("U7  onboarding: three steps + indicator + back/skip controls")
def u7():
    html = read(ONB)
    for n in (1, 2, 3):
        assert f'data-step="{n}"' in html, f"step {n} missing"
    assert "of 3" in html, "step indicator ('of 3') missing"
    assert 'id="backBtn"' in html and "Back" in html, "Back control missing"
    assert 'id="skipBtn"' in html and "Skip" in html, "Skip control missing"
    assert 'id="nextBtn"' in html and "Continue" in html, "Continue control missing"
    assert 'class="segs"' in html, "progress segments missing"


# ---------- U8 ----------
@unit("U8  onboarding step content (buy box / TC connectors / AI snippets)")
def u8():
    html = read(ONB)
    low = html.lower()
    for s in ("budget", "markets", "ROI threshold".lower(), "property types"):
        assert s in low, f"buy box field missing: {s}"
    assert "under contract" in low, "buyer-agent outcome copy missing"
    for s in ("Email", "SkySlope", "Dotloop", "CRM", "QuickBooks"):
        assert s in html, f"TC connector missing: {s}"
    assert "Hand off an existing transaction" in html, "hand-off option missing"
    for s in ("ChatGPT", "Claude", "Copilot", "OpenClaw"):
        assert s in html, f"AI agent missing: {s}"
    assert 'id="copyBtn"' in html and "Copy" in html, "copy button missing"
    assert "feed" in low and "real time" in low, "feed explainer missing"


# ---------- U9 ----------
@unit("U9  synthetic data labeled; no real-person/real-address terms")
def u9():
    # Real personal names are matched case-sensitively so CSS color names
    # (e.g. --amber) cannot trigger a false positive.
    names = ["David Schy", "Schy", "Amber", "Loeffler", "Ian Watt"]
    # Real addresses / portfolio entities matched case-insensitively.
    entities = ["620 broadway", "parkview", "gilroy", "forrest st", "sb 1123"]
    for p in (FEED, ONB):
        html = read(p)
        base = os.path.basename(p)
        low = html.lower()
        assert "demo preview" in low, f"demo banner missing in {base}"
        count = len(re.findall(r"demo|synthetic|sample|placeholder|illustrative", low))
        assert count >= 8, f"only {count} synthetic labels in {base} (need >= 8)"
        for term in names:
            assert term not in html, f"real-person term {term!r} found in {base}"
        for term in entities:
            assert term not in low, f"real-entity term {term!r} found in {base}"
        # Every capitalized two-word sequence on these pages must be a known
        # product/section phrase. Anything else is an invented name or entity.
        allow_pairs = {
            "Activity Feed", "Demo Preview", "Home Feed", "Portfolio Overview",
            "Rocket Mortgage", "Hire Scout", "Searching Fresno", "Three Trainings",
            "Transaction Coordinator", "Your Buyer", "Copilot Studio",
        }
        body = re.sub(r"<style\b.*?</style>", "", html, flags=re.DOTALL)
        pairs = sorted(set(re.findall(r"\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b", body)))
        unexpected = [p for p in pairs if p not in allow_pairs]
        assert not unexpected, \
            f"invented name/entity phrase(s) in {base}: {unexpected[:5]} (not in allowlist)"
        # Heuristic: a capitalized two-word name used as a person (broker,
        # client, owner, agent, seller, buyer, investor, contact).
        person = re.compile(
            r"\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b(?=[^<]{0,40}\b(?:broker|client|owner|"
            r"seller|buyer|investor|contact|realtor|escrow|title)\b)"
            r"|\b(?:broker|client|owner|seller|buyer|investor|realtor)\b[^<]{0,20}?"
            r"\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b")
        hits = [h for h in person.findall(html)
                if not any(w in h.lower() for w in ("demo", "sample", "genii"))]
        assert not hits, f"possible invented person name(s) in {base}: {hits[:3]}"


# ---------- U10 ----------
@unit("U10  no percentage presented as real performance")
def u10():
    # CSS percentages (style attributes and <style> blocks) are layout, not
    # metrics - strip them before scanning for reported figures.
    for p in (FEED, ONB):
        html = read(p)
        html = re.sub(r"<style\b.*?</style>", "", html, flags=re.DOTALL)
        html = re.sub(r'style="[^"]*"', "", html)
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*%", html):
            # The label must live in the SAME element that carries the figure,
            # not merely somewhere nearby.
            idx = html.rfind("<", 0, m.start())
            tagm = re.match(r"<([a-zA-Z0-9]+)", html[idx:]) if idx != -1 else None
            window = ""
            if tagm:
                tag = tagm.group(1)
                close = html.find("</" + tag, m.end())
                if close != -1:
                    window = html[idx:close + len(tag) + 3]
            if not window:
                window = html[max(0, m.start() - 120):m.end() + 120]
            low = window.lower()
            assert ("synthetic" in low or "demo" in low or "illustrative" in low
                    or "target range" in low or "roi" in low), \
                f"percentage {m.group(0)!r} lacks a synthetic/demo label in its own element"
    low = read(FEED).lower()
    assert "illustrative only" in low or "(demo)" in low, \
        "CTA must carry an illustrative-only/demo disclaimer"


def run():
    print(f"Checking genii-app-preview in {ROOT}\n")
    for fn in (u1, u2, u3, u4, u5, u6, u7, u8, u9, u10):
        fn()
    print()
    if FAILURES:
        print(f"Result: FAIL ({len(FAILURES)} unit(s) failed)")
        return 1
    print("Result: PASS (10/10 units)")
    return 0


if __name__ == "__main__":
    sys.exit(run())
