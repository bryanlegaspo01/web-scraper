# County Discovery: [State] - [County]

## Metadata
- **Status:** [Discovery / Verified / Implemented]
- **Entry URL:** [Stable entry point]
- **Seed URL:** [Direct search results link if possible]
- **Last Updated:** [Date]
- **Implementation Priority:** [1-5]

## Site Archetype
Please select the archetype that best describes this site:

- [ ] **Static (Request-based)**
  - *Description:* Fast. Data is present in the initial HTML source. No JavaScript execution or complex interaction required.
  - *Tooling:* `requests` + `BeautifulSoup`.
- [ ] **Dynamic (Browser-based)**
  - *Description:* Data loads via JavaScript (XHR/Fetch) or requires user interaction (clicks, waits).
  - *Tooling:* `Playwright` + `BeautifulSoup`.
- [ ] **Document-Centric (PDF/File-based)**
  - *Description:* The "list" is not on the web page but inside a downloadable file (PDF, Excel).
  - *Tooling:* `Playwright` (for download) + `pdfplumber`/`pandas`.

## Navigation Flow
Describe the step-by-step actions required to reach the data. Use Playwright-compatible terminology (click, fill, wait, etc.).

1. **Step 1:** [e.g., Navigate to Entry URL]
2. **Step 2:** [e.g., Click "Public Search" button]
3. **Step 3:** [e.g., Click "Search" with empty fields to see all results]
4. **Step 4:** [e.g., Wait for selector `table.results-table`]

### Pagination Strategy
- [ ] No pagination (All results on one page)
- [ ] "Next" button (Selector: `button.next`)
- [ ] Page numbers (Selector pattern: `a.page-link`)
- [ ] Infinite scroll

## Selector Map
Identify the key HTML elements for extraction.

| Element | Selector (CSS/XPath) | Description |
|---------|-----------------------|-------------|
| **Result Row** | `tr.row` | The repeating element for each record |
| **Name** | `td.name` | Column containing the owner/entity name |
| **Amount** | `td.amount` | Column containing the surplus fund amount |
| **Property ID** | `td.id` | Unique identifier (Parcel ID, Case #) |
| **Location** | `td.address` | Address or property location |

## Data Model
Final expected fields to be returned by the parser.

- `property_id`: Unique ID from the county.
- `name`: Name of the entity/individual.
- `amount`: Surplus fund amount (float/decimal).
- `location`: Physical address or description.
- `county`: [County Name]
- `state`: [State Name]
- `source_url`: URL of the specific record or the results page.

## Anti-Bot Analysis
Check for potential blocking mechanisms.

- **Cloudflare/WAF:** [Yes/No] (Does it show a "Verify you are human" challenge?)
- **Captcha:** [None / hCaptcha / reCAPTCHA]
- **Required Headers:** [e.g., User-Agent, Referer, Cookies]
- **Rate Limiting:** [High / Medium / Low] (How many requests before it blocks?)

## Common Government Site Gotchas
Check for these frequent blockers specific to county portals.

- [ ] **Iframes:** Is the content inside a `<frame>` or `<iframe>`? (ID: [id])
- [ ] **ASP.NET ViewState:** Check for hidden `__VIEWSTATE` and `__EVENTVALIDATION` fields.
- [ ] **Session-Locked URLs:** Does the URL include a session ID (e.g., `(S(xyz))`)? (If so, use a stable Entry URL).
- [ ] **Disclaimer/Agree Gate:** Must the user click "I Agree" before seeing data?
- [ ] **Search Barriers:** Does the search page require at least one character or a date range?
- [ ] **PDF Column Layout:** For PDF sites, are there multiple columns? (Requires special parsing).

## Notes & Observations
[Any additional details found during discovery]
