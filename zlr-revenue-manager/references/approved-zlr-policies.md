# Approved ZLR policies

Only rules Benji has stated, with a date, belong here.

## POL-001 Wet-season minimum price: long-term-rent equivalent (Benji, 12 Dec 2026)
Use this when there is no owner-agreed minimum.
1. Find the furnished long-term weekly rent for comparable properties: same street or area, same or similar bed/bath, similar floor size.
2. Add electricity at $25–$30 per person per week (use the guest count).
3. Add internet at $100 per month (= $23.08 per week).
4. Divide the weekly total by 7. That is the nightly floor.
Calculator: `zri_core.rent_equivalent_floor()`.

Kayak and 21Cullen: comparable rent is about $1,400/week (3-bed + pool, marina area, furnished), which gives **$217.58–$229.01 per night** for 4–6 guests.

Open question for Benji: is this the floor the *owner nets*, or the *published* price? Airbnb commission and the ZLR management fee come off the published price. If the owner must net the long-let equivalent, gross up with `gross_up_for_fees()`. For example, at 15% commission and a 20% fee, $229.01 becomes $336.78. Those two rates are examples only, not verified terms.

Needed from Benji/Nikki:
1. Owner-approved minimum rates per property, where they exist (otherwise POL-001 applies).
2. Management fee / lease terms per property (managed vs leased vs partner).
3. Cleaning cost per turnover by property size.
4. Minimum acceptable 1-night stay (or "never").
5. Corporate rate card and approval limits for Taha.
6. Who can approve a floor change (Benji only, or Nikki within a band?).
