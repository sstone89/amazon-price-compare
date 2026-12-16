# amazon-price-compare

**Amazon's first result is usually an ad. This Claude Code skill skips the ads and finds the cheapest product that actually has every feature you need.**

Free. Installs in about 2 minutes.

```bash
git clone https://github.com/sstone89/amazon-price-compare.git ~/.claude/skills/amazon-price-compare
```

Then open Claude Code and type:

```
/amazon-price-compare cordless vacuum
```

> Searched "cordless vacuum". 31 results, 15 of them ads.
> Ads: 2 not relevant, 4 below the quality floor, 7 not cheaper than the pick.
>
> **Pick:** 600W 50Kpa cordless stick vacuum · $79.97 · 4.4 stars (817 ratings)
>
> Clicking the first ad would have cost $179.99.

(A real run from 2026-12-15. Prices change daily. Full write-up in [examples/](examples/).)

## Install (about 2 minutes)

**You need:** [Claude Code](https://claude.com/claude-code) and Python 3. Check with `python3 --version`. No other packages.

1. **Copy the skill into Claude Code** (one command, shown above):
   ```bash
   git clone https://github.com/sstone89/amazon-price-compare.git ~/.claude/skills/amazon-price-compare
   ```
2. **Start a new Claude Code session** and type `/amazon-price-compare` plus anything you want to buy.
3. **First run only, about 1 minute.** Claude opens the sign-up page for [Canopy](https://www.canopyapi.co), the Amazon data service this uses:
   - Sign up. The free plan gives you 100 requests a month.
   - Copy your API key from the Canopy dashboard.
   - Paste it into the box that pops up. It shows dots, and the key is saved on your computer only.

   Then your search runs. You won't see this step again.

Not on a Mac? Claude gives you one command to paste in your own terminal instead. Already have a key? `export CANOPY_API_KEY="your-key"` works too.

## How it works

1. **Search.** One request pulls page 1 of Amazon results, ads included.
2. **Relevance.** Claude reads every title and drops what isn't the product you asked for (a pool robot for "cordless vacuum", refills, accessories).
3. **Shortlist.** It opens the top 4 organic results to learn the category, plus the 4 cheapest of the rest.
4. **Baseline.** It lists the features most of those listings state. Ads never shape this list.
5. **Pick.** The cheapest product with every feature, after coupons, per unit. Minimum 4.0 stars and 50 ratings.
6. **Ad check.** An ad is only opened if it is relevant, passes the quality floor and is cheaper than the pick. It wins only if it also has every feature.

## Cost

One search uses about 9 requests (1 search and up to 8 product pages, plus up to 3 more if a cheaper ad qualifies). The free plan's 100 requests cover about 10 searches a month. Repeat lookups within 24 hours come from a local cache and cost nothing.

## Troubleshooting

- **`/amazon-price-compare` isn't recognized:** start a new Claude Code session after cloning, and check the folder is `~/.claude/skills/amazon-price-compare`.
- **`python3: command not found`:** install Python 3 from [python.org](https://www.python.org/downloads/).
- **Key pasted wrong, or you want to change it:** `python3 ~/.claude/skills/amazon-price-compare/compare.py setup --force`
- **Out of requests:** the free plan resets monthly. Canopy also has paid plans.

## Security and privacy

- Your key is read from `CANOPY_API_KEY`, or from `~/.config/amazon-price-compare/canopy_key` (readable only by you), and sent only to `https://rest.canopyapi.co`. It never goes through the chat and is never printed.
- Cached responses are stored in `~/.cache/amazon-price-compare` on your machine. They hold public product data only.
- No third-party Python packages. The script uses the standard library only.
- If your key is ever exposed (a screenshot, a commit, a screen share), regenerate it from the Canopy dashboard, then run `compare.py setup --force`.

## Notes

- Not affiliated with Amazon or Canopy. Product data comes from Canopy's API under their terms.
- It reads product listings only. It does not log in, add to cart or buy anything.
- Results are a starting point, not a guarantee. Check the listing before you buy.

## License

MIT
