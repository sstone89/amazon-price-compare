# Test run: "cordless vacuum" on the free Canopy Hobby plan (2026-12-15)

Run on the free Canopy plan, same calls compare.py makes.

- 31 results on page 1. **15 marked sponsored and skipped** (incl. a pool vacuum and a $680 steam mop).
- 1 organic listing skipped before opening (no ratings). Dyson V9 lookup timed out, skipped.
- 7 organic products compared. 9 requests used (dashboard showed 7/100 a few minutes later, it lags).
- Free plan = Hobby, "Free Forever", 100 requests/month. About 11 runs a month.

Features the category expects (at least 4 of 7 listings state them): converts to handheld, HEPA filter, 40+ min runtime, anti-tangle brush, self-standing, LED floor light, removable battery, wall mount.

| Product | Price | Rating | Ratings | All features? | Missing (not stated) |
|---|---|---|---|---|---|
| **HFFLH 600W 50Kpa (B0GVRVCKZH)** | **$79.97** | 4.4 | 817 | **Yes** | none |
| KQAHA V08 (B0GH2MC5W5) | $85.49 | 4.6 | 483 | No | LED floor light, removable battery, wall mount |
| KARDV 500W/40Kpa (B0F2B29SPC) | $89.99 | 4.3 | 7,243 | No | self-standing |
| BLACK+DECKER BSV2020G (B07WFBKG6C) | $154.99 | 4.1 | 2,077 | No | HEPA, LED floor light |
| JELLYPIG X100 (B0F1N21NKM) | $169.98 ($37 coupon) | 4.6 | 9,200 | No | handheld, LED floor light, removable battery |
| BISSELL FurGuard (B0DQLLPYGM) | $169.99 | 4.2 | 2,971 | Yes | none |
| Shark Pet IX141 (B07S652B12) | $179.99 | 4.1 | 21,450 | No | anti-tangle, removable battery, wall mount |

**Pick: HFFLH at $79.97.** Cheapest product with every expected feature. The only other full-feature product (BISSELL) costs $90 more.
Shark bought the #1 ad slot for its IZ362H. The AI never looked at it.

## Re-scored with the v2 rules (ads allowed only if cheaper AND relevant), offline on the same data

- 15 ads on the page. 1 of them (Shark IZ362H, the #1 slot) also ranks organically at #23, so it's judged as organic.
- Of the remaining 14 ads: 4 below the quality floor (under 50 ratings), 2 not relevant (Wybot pool robot, DREAME steam mop), 7 relevant but not cheaper than $79.97, 0 opened.
- 6 of the ads carry clip coupons ($10 to $50 off). Ranked after coupons, the cheapest decent ad was $99.99. Still $20 more than the pick.
- Pick unchanged: HFFLH B0GVRVCKZH at $79.97. Clicking the first ad (Shark, $179.99) costs $100.02 more.
- Simulated check: with one relevant ad dropped to $69.99, the skill flags it to open. Logic works both ways.
