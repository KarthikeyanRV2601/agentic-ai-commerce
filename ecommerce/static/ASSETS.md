# Storefront image assets

## Product photography — December 2026 redesign

Five separate product photographs were created with the built-in `image_gen` tool for the existing
catalog. They are local illustrative product images, not photographs of physical stock or externally
licensed product listings. No external image CDN or API key is required at runtime.

| Asset | Subject | Web copy |
|---|---|---|
| `products/coffee.jpg` | Unbranded kraft coffee bag, wooden scoop, roasted beans | 800 × 800 JPEG |
| `products/tea.jpg` | Sage-green tea tin, loose leaves, wooden spoon | 800 × 800 JPEG |
| `products/mug.jpg` | Cream speckled ceramic mug | 800 × 800 JPEG |
| `products/filter.jpg` | Unbleached cone paper filters on a ceramic stand | 800 × 800 JPEG |
| `products/kettle.jpg` | Sage-green gooseneck kettle | 800 × 800 JPEG |

Shared generation direction: square premium natural studio product photography, warm ivory seamless
background, soft upper-left daylight, gentle shadows, three-quarter camera angle, tactile materials,
centered fully visible subject, no text, branding, people, watermarks, UI, or collage. Each subject
was generated in its own call. Coffee additionally requested a folded kraft bag and scattered beans;
the other subject descriptions correspond to the table above.

Original generated PNGs remain in Codex's generated-images directory. The workspace copies were
resampled to 800 pixels square and JPEG encoded at quality 82 using macOS `sips`; scene contents
and product geometry were not edited. Total product-image delivery size is approximately 481 KiB.
Explicit allowlisted routes under `/assets/products/` serve the images with JPEG MIME types.

## Earlier storefront hero

- Final asset: `daily-ritual.jpg` (2172 × 724, approximately 360 KB).
- Created with the built-in `image_gen` tool, photorealistic-natural mode; no external stock-image/CDN dependency.
- Original generated PNG retained in Codex's generated-images directory; the project copy is JPEG-encoded
  at quality 85 for web delivery. No product geometry or scene content was edited after generation.
- Consumed by `.hero` in `styles.css` and served as `/assets/daily-ritual.jpg`.
- The image is a decorative lifestyle scene; actual product names, prices, and inventory are in the catalog.
- The previous `warehouse.svg` remains only for the existing favicon and compatibility with its asset route.

## Final generation prompt

Use case: photorealistic-natural. Create a premium editorial lifestyle photograph to be used as a wide website hero banner for The Daily Supply, an ecommerce shop selling coffee beans, green tea, ceramic mugs, coffee filters, and a kettle. Scene: a quiet morning coffee-and-tea ritual on a warm natural oak kitchen counter. On the RIGHT HALF, thoughtfully arrange a matte sage-green gooseneck kettle, a cream ceramic mug with freshly brewed coffee, a simple clear glass cup of green tea, a small unbranded kraft bag of coffee beans, and a ceramic pour-over dripper with a paper filter, on softly folded oatmeal linen. A few loose beans near the bag. Natural diffused side-window morning light, soft realistic shadows, tactile ceramic and linen textures, subtle film grain, neutral cream, oat, warm wood and muted sage palette. Camera: sophisticated authentic interior/product photography, slightly elevated three-quarter view, no people. Composition: very wide horizontal cinematic panorama, around 3:1, with the essential product cluster and kettle fully visible in the central horizontal band so it works cropped to a shallow 4:1 website banner. LEFT 45 PERCENT is uncluttered, softly shadowed muted olive-gray wall and empty counter, deliberately calm dark negative space to support existing white headline overlay. Products and light on right, quiet darker space on left. No text, no letters, no logos, no watermarks, no interface elements, no warehouse, no vehicles. This is the actual photographic background asset, not a website mockup.
