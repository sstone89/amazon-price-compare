---
name: amazon-price-compare
description: Comparison shop Amazon for one keyword like a sharp human shopper who ignores the ads. Searches through the user's own Canopy API key, judges which results are actually the product asked for, reads the bullets and specs of the best organic results, works out which features the category expects, and returns the cheapest product that has them all, priced after coupons and per unit. Sponsored listings are ignored unless they are relevant AND cheaper than the best organic pick. Use when the user says "/amazon-price-compare <keyword>", "price compare <thing> on Amazon", "comparison shop <thing>", "find the cheapest good <thing> on Amazon", or "which <thing> should I buy on Amazon, skip the ads".
---

# Amazon comparison shopping (ads only if cheaper and relevant)

One keyword in. Out: the cheapest product that has every feature the category expects, plus what the shopper would have paid by clicking the first ad.

Runs on the user's own Canopy account (canopyapi.co). Free plan: 100 requests a month (about 10 searches).

## Setup (first run only)

The first time, `compare.py` answers `{"error": "no_key", ...}`. Walk the user through setup, then carry on with their search in the same turn:

1. Tell them, in one short message: "First run. Canopy is the free data service this uses (the free plan covers about 10 searches a month). I'm opening their sign-up page now. Sign up, copy your API key from the dashboard, and paste it into the box that pops up. It shows as dots, and it stays on your computer."
2. Run `python3 "<skill-dir>/compare.py" setup`. It opens the sign-up page and shows a hidden paste box (macOS), then saves the key to `~/.config/amazon-price-compare/canopy_key` (only the user can read it).
3. If it answers `needs_terminal` (not a Mac, no window), give the user the exact command from its message to run in their own terminal, and wait.
4. On `saved`, run the search they asked for.

If a browser tool is available, you may open the sign-up page in it and walk them to the API key on the dashboard. Leave signing up, any password or verification code, and copying the key to the user.

Never ask for the key in chat, never read it off a page, and never type it anywhere yourself. If the user pastes a key into the chat anyway, don't repeat it. Run setup so it's saved properly, and suggest they regenerate the key in the Canopy dashboard later, since chats are stored.

If the session has Canopy MCP tools (`search_amazon_products`, `get_amazon_product`) and no key is saved, you can use those instead with the same rules.

A 401 later means the key was replaced or revoked: run `compare.py setup --force`.

## Request budget

1 search + up to 8 organic details + up to 3 ad details = 12 requests at most. Usually 9 or 10. The free plan covers about 8 to 11 runs a month. Repeats within 24 hours are cached and free. If the user asks for more products or pages, say the extra request count first.

## Step 1. Search (1 request)

```bash
python3 "<skill-dir>/compare.py" search "<keyword>"
```

You get every result on page 1 as `candidates`, each with `pos`, `sponsored`, `title`, `price`, `coupon`, `effective_price` (after coupon), `units_guess`, `price_per_unit`, `rating`, `ratings`, `quality_ok`. An ASIN that shows up both as an ad and organically is listed once, as organic. You also get `first_result` and `first_ad`.

## Step 2. Relevance pass (free, your judgment)

Read every candidate title, ads included, and mark each one **relevant** or **not relevant** to what the shopper typed.

Relevant = the same kind of product a person searching that keyword wants. Not relevant:
- A different product type that shares words ("cordless pool vacuum" or "steam mop" for "cordless vacuum").
- Accessories, refills, replacement parts, cases, chargers, unless the keyword asks for them.
- A clearly different size class or use (a car handheld for "stick vacuum"), a bundle with unrelated items, used or renewed when new is the norm.

If the keyword is ambiguous, go with the most common meaning and say which one you used.

## Step 3. Organic shortlist and details (up to 8 requests)

From candidates that are **organic, relevant, quality_ok, and priced**:
- Take the top 4 by position. They define what the category looks like.
- Add the 4 cheapest of the rest by `price_per_unit`. The cheap winner usually hides here.

```bash
python3 "<skill-dir>/compare.py" details ASIN1 ASIN2 ...
```

Anything in `failed_lookups` (timeouts) is skipped. Say so in one line. Drop products with `in_stock: false`.

## Step 4. Category baseline (organic only)

Read the bullets and specs of the organic products. List the concrete features that at least half of them state (for example: converts to handheld, HEPA filter, 40+ min runtime, self-standing). Skip marketing words ("premium", "upgraded", "powerful"). Add any must-haves the user named. **Ads never shape the baseline.**

## Step 5. Score and pick the organic winner

- A feature counts only if the bullets or specs say it. Don't infer.
- Compare on **effective price per unit** (after coupon). Check `units_guess` against the title and fix it if it's wrong (a "2 batteries" vacuum is still 1 unit). Show the math when pack sizes differ.
- Winner: cheapest with every baseline feature. If none has all, cheapest missing only one, and name it.
- Note Subscribe & Save price if there is one, but rank on the one-time price.

## Step 6. Ad check: only cheaper AND relevant ads get a look

From candidates that are **sponsored, relevant, quality_ok, and priced**, keep only those whose effective price per unit is **lower than the organic winner's**. Open the 3 cheapest with `details`. If none qualify, open nothing and spend nothing.

An ad replaces the organic winner only if it has every baseline feature and is still cheaper after its own coupon. Label it **"Sponsored, but cheaper and relevant"**. Otherwise ignore it.

Count what happened to the ads: not relevant, below the quality floor, not cheaper, opened and lost, opened and won.

## Step 7. Answer

> Searched "<keyword>". <N> results, <S> of them ads.
> Ads: <a> not relevant, <b> below the quality floor, <c> not cheaper than the pick, <d> checked.
>
> **Pick: <title>** · $<effective price> (<coupon if any>) · <rating> stars (<count> ratings) · https://www.amazon.com/dp/<ASIN>
>
> Clicking the first ad would have cost $<first_ad price> for <short title>. You save $<difference>.
>
> Features the category expects: <list>

Then a table: Product | Ad? | Price after coupon | Per unit | Rating | Ratings | All features? | Missing

Then one line on the runner-up and why it lost. Then "Prices as of this run." If the first ad was itself the pick, say so plainly.

## Rules

- Never recommend an ad unless step 6 says it won.
- Never invent features, prices or ratings. Empty field = "n/a".
- Plain language. No em dashes.
