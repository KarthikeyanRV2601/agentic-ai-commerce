# Laptop and mobile presentation mockups

[Main README](../../README.md#laptop-and-mobile-previews) · [Unframed feature captures](../FEATURE_GALLERY.md)

Four 1400 × 1040 presentation boards place exact browser screenshots inside HTML/CSS laptop and
phone frames. The frames, background, and editorial captions are presentation elements. The screens
are actual application renders, not AI-redrawn interfaces. Different boards/devices show separate
sample states; a laptop and phone need not show the same bag.

| Export | Source | Content |
|---|---|---|
| [responsive.jpg](responsive.jpg) | [responsive.html](responsive.html) | Catalog on a laptop and phone |
| [laptop.jpg](laptop.jpg) | [laptop.html](laptop.html) | Laptop catalog |
| [mobile.jpg](mobile.jpg) | [mobile.html](mobile.html) | Phone catalog and shopping bag |
| [checkout.jpg](checkout.jpg) | [checkout.html](checkout.html) | Shopping bag on laptop and phone |

[Shared CSS](mockups.css) and four `*-source.jpg` images are committed beside the boards. Source
viewports are 1366 × 854 for laptops and 390 × 844 for phones. Screens may be scaled within the frames.
This presentation does not imply testing on physical hardware or an accessibility certification.

## Reproduce

From the repository root:

```sh
python3 -m http.server 8775 --bind 127.0.0.1 --directory docs
```

Open `http://127.0.0.1:8775/mockups/responsive.html` (or another source page), use a 1400 × 1040 browser
viewport, and export a full-page screenshot as JPEG. The pages are static and use only committed
local images and CSS; the application/API server is not needed to render them. The exports were
visually inspected for loaded images, readable captions, and device-frame alignment.
