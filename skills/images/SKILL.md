---
name: images
description: Audits the images on a page for alt text, file size and format, width and height attributes, lazy-loading of above-the-fold images, descriptive filenames and image sitemap fit, using the raw HTML and a HEAD request per image, and writes the fixes. Use when the user asks to check or optimize images, write alt text, reduce image weight, fix image SEO or LCP caused by images, or asks why images do not appear in Google Images.
license: MIT
metadata:
  version: "1.0"
---

# Images

Lists every image a page ships in its raw HTML, asks the server for each image's real type and size, and returns fixes: alt text written from the page context, files to compress or convert, attributes to add, and whether an image sitemap is worth it.

## Inputs

- One or more page URLs; for a site-wide pass, the top pages by traffic from a Search Console export or the money pages in `.seo/context.md`.
- Whether images matter for discovery on this site (shops, recipes, travel, design) or only for page speed. Ask once.
- The image CDN host if it differs from the site host.

## Data

- Image list with status, content type and bytes: `python3 scripts/image_audit.py <url>` (`--above-fold 2` sets how many leading images count as above the fold; `--limit 40` caps HEAD requests). It reads `<img>` tags from the raw HTML and sends a HEAD request, falling back to a one-byte ranged GET.
- Page facts: `python3 scripts/seo_fetch.py page <url> --text` for headings and the text around the images, and `images_missing_alt`.
- Optional: PageSpeed Insights API (free, low volume without a key) to see which image is the LCP element: `https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=<url>&strategy=mobile`.

All free.

## Steps

1. Run `image_audit.py` on the page. Any image with `fetch_failed_*` is a broken image: a `high` finding on a page that matters.
2. **Alt text.** Flags `alt_attribute_missing` and `alt_empty`. Empty alt is correct for purely decorative images and wrong for content images. Alt text is the most important image attribute for Google ([image best practices](https://developers.google.com/search/docs/appearance/google-images)). For each content image write a short literal description that fits the page context, with no keyword list: "Blue ceramic mug on a wooden table", not "mug cup ceramic buy mug". Say which images you judged decorative.
3. **Format and weight.** `bytes` and `content_type` come from the server, not from the file name. Google supports BMP, GIF, JPEG, PNG, WebP, SVG and AVIF. The flags `over_200KB` and `over_500KB`, and `modern_format_candidate` for large JPEG and PNG files, are conventions of this skill, not Google limits. Propose WebP or AVIF with a JPEG fallback through `<picture>`, or resizing to the displayed size. Estimate the saving only after the owner converts one file.
4. **Dimensions.** `width_height_missing` means the browser cannot reserve space and the layout can shift while loading. Add the intrinsic `width` and `height` attributes, or CSS `aspect-ratio`.
5. **Lazy-loading.** `lazy_loaded_above_the_fold` is a `medium` finding: lazy-loading the first visible image delays LCP ([web.dev](https://web.dev/articles/lcp-lazy-loading)). Remove `loading="lazy"` from it. Images far below the fold should have `loading="lazy"`. `src_only_in_data_attribute` means the image URL sits in `data-src`; Google reads image URLs from the `src` of `<img>` in the rendered HTML ([lazy-loading guide](https://developers.google.com/search/docs/crawling-indexing/javascript/lazy-loading)), so put the real URL in `src`.
6. **Filenames.** Flag `generic_filename` (IMG_0012, image1, a hash). Propose short hyphenated descriptive names, `blue-ceramic-mug.jpg`. Renaming changes the image URL: list the redirects or template changes needed, and skip renames on images that already rank in Google Images.
7. **Responsive images.** Large images served to small screens: propose `srcset` with `sizes`, keeping an `<img src>` fallback.
8. **Image sitemap.** Recommend one only when images are a discovery channel and Google does not already find them from `<img>` tags, for example images loaded by script or hosted on a CDN. Use `<image:image>` entries in the existing sitemap ([docs](https://developers.google.com/search/docs/crawling-indexing/sitemaps/image-sitemaps)). Otherwise say it is not needed.
9. **Preferred image.** For pages shared or shown with a thumbnail, check that `og:image` from `seo_fetch.py page` is a real, large, representative image.
10. State what was not measured: CSS background images, images injected by script, and images beyond `--limit`.
11. Repeat for each page; group findings that come from one template ("every product page lacks width and height") into one finding with a count.

## Output

The report from [report-format.md](https://github.com/agentfirsthq/agentic-seo-skills/blob/main/docs/report-format.md), titled `Images: <url or site>, <date>`. Add a table the owner can apply: `image URL | issue | new alt text or attribute | new filename or format`. Save to `.seo/reports/images-<YYYY-MM-DD>.md`.

## Checks before reporting

- Every size comes from a `Content-Length` or `Content-Range` header the script read; images with no size header are listed as not measured.
- Images flagged broken were fetched again and still failed.
- Alt text describes what the page shows; the page text was read before writing it.
- CSS background images are named as out of scope: Google does not index them as images.
- The above-the-fold rule used (first N images in document order) is stated in the report.

## Do not

- Do not stuff keywords into alt text or filenames.
- Do not set an empty alt on an image that carries information.
- Do not recommend an image sitemap by default.
- Do not claim a speed gain in milliseconds; report bytes and let a speed tool measure the effect.
- Do not rename image files that are already indexed without a redirect plan.
- Do not judge images from a rendered screenshot; the script reads the HTML that crawlers fetch first.
