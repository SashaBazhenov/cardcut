# Why Cardmaster 0.3.3 did not look like the reference

Reference: [Buy Apple Watch](https://www.apple.com/shop/buy-watch). The examples identify a question by the composition, not by a label: Business uses a photographic setting; Government uses one dominant object crop; Health App shows the relation between two devices; watchOS groups multiple real views. The surrounding page owns shopping UI, not the image itself.

## Reproducible findings in Forma

| Issue | Evidence in 0.3.3 | Change in 0.4.0 |
|---|---|---|
| The series repeats one view. | Four of five cards use the same complete speaker view. There were only two source images for the whole pack. | Select a layout by the buyer question. Ask for missing proof or ship fewer cards. Review flags repeated headlines and views. |
| Pictures feel like they start below a banner. | Three recipes start their main image around 41% of the height regardless of the drawn text. | Start the image area from measured text. Keep different image structures for a scenario, crop, demonstration, pair and comparison. |
| The object appears small. | An alpha value of 1 almost doubles the apparent transparent bounding width of the speaker. The original mask bounds are 1211 px wide; at alpha 16 they are 715 px. | Ignore very faint outlying alpha when sizing a Store product. Preserve the pixels of the edge; do not redraw the product. Full-product covers reject crop fields. |
| Decoration competes with proof. | Six repeats of the dial crop overpower the product on the final card. | Limit repeat textures to a side strip and give the SKU a quiet field. Use a repeated pattern only if it carries meaning. |
| No outdoor or indoor context; styles are interchangeable. | The same brown/peach setup is reused as a visual shortcut. | Separate the product cutout from the stage; use a distinct environment or plain layout by purpose. For editorial overlay, a soft scrim protects legibility without a hard divider. |
| The copy uses inconsistent perceptual weight. | Marketing labels and headlines competed; a fixed box hid useful visual space. | Use a bundled Inter family and small, optional context labels. Text roles and contrast checks do not rely on the operating system. A caption remains 28 px from the visible headline on a 1600 px canvas. |

The new demo has four cards because only four visual questions are supported: whole object, interior context, top detail, and visible materials. Do not infer electrical specifications or dimensions. The lifestyle background was generated separately; the speaker is composited from the existing source. Marketplace compliance, product truth and actual contrast over photography still need manual review.
