# amazon-price-compare

A Claude Code skill that comparison shops Amazon the way a sharp shopper would. Give it one keyword. It finds the cheapest product that has every feature the category expects, priced after coupons and per unit.

Sponsored listings are ignored unless they are the right product **and** cheaper than the best organic pick.

```
/amazon-price-compare cordless vacuum
```

> Searched "cordless vacuum". 31 results, 15 of them ads.
> Ads: 2 not relevant, 4 below the quality floor, 7 not cheaper than the pick.
>
> **Pick:** 600W 50Kpa cordless stick vacuum · $79.97 · 4.4 stars (817 ratings)
>
> Clicking the first ad would have cost $179.99.

(Example from a run on 2026-12-15. Prices change daily. Full write-up in [examples/](examples/).)

## How it works

1. **Search.** One request pulls page 1 of Amazon results, ads included.
2. **Relevance.** Claude reads every title and drops what isn't the product you asked for (a pool robot for "cordless vacuum", refills, accessories).
3. **Shortlist.** It opens the top 4 organic results to learn the category, plus the 4 cheapest of the rest.
4. **Baseline.** It lists the features most of those listings state. Ads never shape this list.
5. **Pick.** Cheapest product with every feature, after coupons, per unit. Minimum 4.0 stars and 50 ratings.
6. **Ad check.** An ad is only opened if it is relevant, passes the quality floor and is cheaper than the pick. It wins only if it also has every feature.

## Setup (about 2 minutes, free)

You need [Claude Code](https://claude.com/claude-code) and Python 3 (no extra packages).

1. **Get a free Canopy API key.** Sign up at [canopyapi.co](https://www.canopyapi.co). The free plan gives 100 requests a month and needs no credit card. Copy your key from the [dashboard](https://www.canopyapi.co/dashboard).

2. **Save the key in your own terminal** (never paste it into a chat or a file in this repo):
   ```bash
   echo 'export CANOPY_API_KEY="paste-key-here"' >> ~/.zshrc && source ~/.zshrc
   ```
   On bash, use `~/.bashrc` instead.

3. **Install the skill:**
   ```bash
   git clone https://github.com/sstone89/amazon-price-compare.git ~/.claude/skills/amazon-price-compare
   ```

4. Open Claude Code and type `/amazon-price-compare <anything>`.

## Cost

One search uses about 9 requests (1 search + up to 8 product pages, up to 3 more if a cheaper ad qualifies). The free plan covers roughly 8 to 11 searches a month. Repeat lookups within 24 hours come from a local cache and cost nothing.

## Security and privacy

- Your key is read from the `CANOPY_API_KEY` environment variable and sent only to `https://rest.canopyapi.co`. It is never written to disk or printed.
- Cached responses are stored in `~/.cache/amazon-price-compare` on your machine. They contain public product data only.
- No third-party Python packages. The script uses the standard library only.
- If your key is ever exposed (a screenshot, a commit, a screen share), regenerate it from the Canopy dashboard.

## Notes

- Not affiliated with Amazon or Canopy. Product data comes from Canopy's API under their terms.
- It reads product listings only. It does not log in, add to cart or buy anything.
- Results are a starting point, not a guarantee. Check the listing before you buy.

## License

MIT
