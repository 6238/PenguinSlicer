# Cloudflare docs brief: R2 access and a proxied service on another host (checked Thu 2026-12-03)

Caveat on quotes: pages were read through a fetch tool that returns a model-made summary of each page, not raw HTML. Text in quotation marks is what that tool returned as quoted from the page; it is short and probably exact, but I did not diff it against the raw page. Where a quote is marked "(paraphrase)" it is not a page quote.

## Short answer
- R2 is enabled in the dashboard at Storage & databases > R2 > Overview by finishing a checkout flow that adds an R2 subscription. Whether a payment method is required for the free tier is not stated in the R2 docs; general billing docs say a payment method is needed to purchase products.
- Free tier (Standard storage): 10 GB-month, 1 M Class A, 10 M Class B per month; egress free. Beyond: $0.015/GB-month, $4.50/M Class A, $0.36/M Class B.
- Dashboard R2 tokens: Admin Read & Write, Admin Read only, Object Read & Write, Object Read only. Only the two Object ones can be scoped to chosen buckets (so one bucket read-only, or exactly two buckets read-write, is possible). Object permissions work only on the S3 API.
- Custom token permission names (dashboard "Edit", API "Write"): "Workers R2 Storage Edit/Read" (Account). `GET /accounts/{id}/r2/buckets` accepts "Workers R2 Storage Write", "Workers R2 Storage Read" or "Workers R2 Storage Metadata Read". An "Authentication error" there fits a token without any of these.
- S3 keys from a token: Access Key ID = token `id`; Secret = SHA-256 of token `value`.
- Whether editing a token keeps its value: not stated in the docs (docs only say "You can also edit a token after creation"). Rolling does change it.
- Conditional writes: PutObject and CompleteMultipartUpload support If-Match / If-None-Match, evaluated atomically; CopyObject only the `x-amz-copy-source-if-*` variants. Strong read-after-write and list consistency.
- Lifecycle: dashboard, Wrangler, API, S3 PutBucketLifecycleConfiguration; deletion "within 24 hours"; default multipart-abort 7 days; minimum age and CopyObject-resets-age not stated.
- Proxy: Free body limit 100 MB; proxy read timeout 125 s (not 100 or 120), write timeout 30 s; Enterprise-only to change. Cache does not store HTML/JSON by default and honours no-store/private.
- Railway's own docs say use Cloudflare Full, not Full (strict). Bot Fight Mode cannot be skipped by WAF custom rules and may challenge API traffic; Free rate limiting: 1 rule, IP counting, 10 s period.

## 1. Enabling R2, free tier and prices
- R2 is enabled via the dashboard path Storage & databases > R2 > Overview, then a checkout flow — https://developers.cloudflare.com/r2/get-started/ — "Finish the checkout flow to add an R2 subscription to your account." (tool summary; paraphrase of the step) — stated
- Payment method for the free tier is not stated on the R2 pages; the page says R2 is "free to get started with included free monthly usage" — https://developers.cloudflare.com/r2/get-started/ — stated (the absence is the finding). Separate billing docs: a primary payment method is required to purchase Cloudflare products (via search summary, https://developers.cloudflare.com/billing/understand/how-billing-works/, paraphrase) — inferred that checkout asks for one; confirm in the dashboard.
- Free tier, Standard storage only: 10 GB-month/month, 1 million Class A, 10 million Class B — https://developers.cloudflare.com/r2/pricing/ — "The free tier only applies to Standard storage, and does not apply to Infrequent Access storage." — stated
- Prices Standard: storage $0.015/GB-month, Class A $4.50/million, Class B $0.36/million. Infrequent Access: $0.01/GB-month, $9.00/M, $0.90/M, retrieval $0.01/GB — https://developers.cloudflare.com/r2/pricing/ — (table) — stated
- Egress is free — https://developers.cloudflare.com/r2/pricing/ — "There are no charges for egress bandwidth for any storage class." — stated
- Free allowance applies regardless of Workers plan — https://developers.cloudflare.com/r2/pricing/ — "applies regardless of your Workers plan" (partial) — stated

## 2. API tokens for R2
- (a) Dashboard path: R2 Overview, then under "Account Details" the Manage option next to API Tokens; final button "Create Account API token" or "Create User API token" — https://developers.cloudflare.com/r2/api/tokens/ — "Under "Account Details," select the Manage option next to API Tokens." (tool summary, paraphrase) — stated. The exact old label "Manage R2 API Tokens" was not seen; docs now say Manage next to API Tokens.
- Four permission choices: Admin Read & Write (create/list/delete buckets, edit config, read/write objects and data catalog), Admin Read only, Object Read & Write ("read, write, and list objects in specific buckets"), Object Read only — https://developers.cloudflare.com/r2/api/tokens/ — stated
- Bucket scoping applies only to Object permissions; Object permissions work only with the S3 API, not the Cloudflare REST API — https://developers.cloudflare.com/r2/api/tokens/ — "you can scope your token to a set of buckets." — stated
- Account token vs user token: account tokens "remain valid until manually revoked or until they reach a preset expiration date"; user tokens "inherit your personal permissions and become inactive if your user is removed from the account" — https://developers.cloudflare.com/r2/api/tokens/ — stated
- TTL: no TTL control on the R2 token page except "a preset expiration date" — https://developers.cloudflare.com/r2/api/tokens/ — inferred
- Shown once: Access Key ID and Secret Access Key — https://developers.cloudflare.com/r2/api/tokens/ — "You will not be able to access your Secret Access Key again after this step." — stated. The page also names the S3 endpoint `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`. Whether the dashboard also shows a token value once: not seen on this page.
- (b) Custom token, user: My Profile > API Tokens; account: Manage Account > API Tokens; Create Token, start from scratch, add policy (Account/User/Zone) with resource scope, choose permissions, optional Token expiration and Client IP Address Filtering, Continue to summary, Create Token — https://developers.cloudflare.com/fundamentals/api/get-started/create-token/ — "only shown once." — stated
- Custom-token permission names: dashboard "Workers R2 Storage Read" / "Workers R2 Storage Edit" (Account scope); API names "Workers R2 Storage Read" / "Workers R2 Storage Write" — https://developers.cloudflare.com/fundamentals/api/reference/permissions/ — stated (table; that page does not list R2 Data Catalog or R2 SQL).
- The R2 tokens page lists API permission groups: Workers R2 Storage Write, Workers R2 Storage Read (Account); Workers R2 Storage Bucket Item Write, Workers R2 Storage Bucket Item Read (Bucket scope); Workers R2 Data Catalog Write, Workers R2 Data Catalog Read (Account) — https://developers.cloudflare.com/r2/api/tokens/ — stated. A "Workers R2 SQL" group: not stated in the docs pages I read.
- Deriving S3 credentials from an API-created token — https://developers.cloudflare.com/r2/api/tokens/ — "The `id` of the API token." / "The SHA-256 hash of the API token `value`." — stated
- Editing an existing token: docs say you can edit after creation, but give no steps for adding permissions and do not say whether the value changes — https://developers.cloudflare.com/fundamentals/api/get-started/create-token/ — "You can also edit a token after creation." — stated. An AI Search page gives an example flow: Manage Account > API Tokens, select the token, add or update a permission policy, save (search summary of https://developers.cloudflare.com/ai-search/api/migration/rest-api/, paraphrase) — inferred to apply generally. Value unchanged: not stated in the docs.
- Rolling a token generates a new secret and invalidates the old one: My Profile > API Tokens, three-dot menu, Roll, confirm — https://developers.cloudflare.com/fundamentals/api/how-to/roll-token/ — "Rolling your API token into a new one will invalidate the previous token," — stated
- Bucket-scoped tokens: made through R2 > Manage API Tokens, with either Account or User type, Object permission — https://developers.cloudflare.com/r2/api/tokens/ — inferred from the scoping text above; no statement that one type is required.
- Temporary scoped credentials exist (Temporary Credentials API, or signing a JWT with the parent token's secret) — https://developers.cloudflare.com/r2/api/s3/tokens/ — "signing a JWT with the parent token's secret access key." — stated

## 3. Permission per operation
- List buckets (`GET /accounts/{id}/r2/buckets`) needs at least one of: Workers R2 Storage Metadata Read, Workers R2 Storage Write, Workers R2 Storage Read (also AI Search Index Engine, Auto Rag Write Run Engine) — https://developers.cloudflare.com/api/resources/r2/subresources/buckets/methods/list/ — "Accepted Permissions (at least one required)" — stated
- Create bucket needs "Workers R2 Storage Write" (or "Auto Rag Write Run Engine") — https://developers.cloudflare.com/api/resources/r2/subresources/buckets/methods/create/ — "At least one is required" (partial) — stated. Delete bucket: not read; presumably Write — inferred.
- Lifecycle rules via REST API: permission not read. Via dashboard token, bucket configuration needs an Admin permission: "Bucket creation or configuration requires an Admin permission." — https://developers.cloudflare.com/r2/api/s3/tokens/ — stated. Whether Object Read & Write can call PutBucketLifecycleConfiguration over S3: not stated in the docs.
- Read/write objects over S3: an Object permission is enough — https://developers.cloudflare.com/r2/api/s3/tokens/ — "For object access through S3 tools, an Object permission is enough." (tool paraphrase) — stated
- Creating further tokens by API: the permission is user-scoped "API Tokens Edit" (API name "API Tokens Write") — https://developers.cloudflare.com/fundamentals/api/reference/permissions/ — "API Tokens Read" / "API Tokens Edit" — stated. No "Account API Tokens" group listed on that page. Whether it is wise: not stated in the docs. (My view, inferred: a token that can mint tokens can grant itself any permission, so it is as powerful as its owner; avoid giving it to an agent.)

## 4. Single-bucket read-only and two-bucket read-write credentials
- Both are possible: create the R2 token with Object Read only scoped to one bucket, or Object Read & Write scoped to two chosen buckets — https://developers.cloudflare.com/r2/api/tokens/ — "you can scope your token to a set of buckets." — stated ("set" supports two; Read only is a separate choice)
- API route: API permission groups "Workers R2 Storage Bucket Item Read/Write" are Bucket scope — https://developers.cloudflare.com/r2/api/tokens/ — listed as "(Bucket)" — stated (that a policy can name a list of buckets is inferred).

## 5. Lifecycle rules
- Set in dashboard (bucket Settings > Object Lifecycle Rules > Add rule), Wrangler (`lifecycle add`/`set`), or S3 PutBucketLifecycleConfiguration — https://developers.cloudflare.com/r2/buckets/object-lifecycles/ — "Send a `PutBucketLifecycleConfigurationCommand`" (tool paraphrase of S3 bullet) — stated
- Smallest age: not stated in the docs. Examples use days ("delete objects after 90 days"); expiration can also be a date. Maximum 1000 rules per bucket.
- Prefix scoping — https://developers.cloudflare.com/r2/buckets/object-lifecycles/ — "you can specify which prefix you would like it to apply to." — stated
- Deletion timing — same page — "Objects will typically be removed from a bucket within 24 hours of the `x-amz-expiration` value." — stated
- Default multipart rule — same page — "Buckets have a default lifecycle rule to expire multipart uploads seven days after initiation." — stated
- Explicit abort-incomplete-multipart rule is supported (example "abort all incomplete multipart uploads after a week") — same page — stated
- Does CopyObject onto the same key reset age: not stated in the docs. The page also does not define which timestamp age counts from.
- Lifecycle S3 operation is listed as implemented; checksum and expected-bucket-owner features marked not implemented — https://developers.cloudflare.com/r2/api/s3/api/ — stated

## 6. Conditional writes and consistency
- PutObject — https://developers.cloudflare.com/r2/api/s3/api/ — "The conditional headers on `PutObject` (such as `If-Match` and `If-None-Match`) are evaluated atomically" — stated
- CompleteMultipartUpload — same page — "To create a multipart object only if its key does not exist, send `If-None-Match: *` on `CompleteMultipartUpload`." — stated. Conditional headers on CreateMultipartUpload "are not retained with the upload".
- CopyObject: supports `x-amz-copy-source-if-match` and `x-amz-copy-source-if-none-match` (not plain If-Match) — same page — stated (table; no direct quote)
- `If-None-Match: *` is create-only; `If-Match: *` fails if key is absent; send current ETag in `If-Match` for compare-and-swap; failure is 412 `PreconditionFailed` — https://developers.cloudflare.com/r2/api/s3/conditional-operations/ — "At least one of the pre-conditions you specified did not hold." — stated
- ETag semantics: quote each ETag; `If-Match` uses strong comparison (weak ETags never match), `If-None-Match` weak; ETag identifies content, identical uploads share one — same page — "Wrap each ETag in double quotes, and separate multiple ETags with commas." — stated
- Bucket lock case returns 409 `ObjectLockedByBucketPolicy` — same page — stated
- Consistency: read-after-write, metadata updates, deletes and listing are strongly consistent — https://developers.cloudflare.com/r2/reference/consistency/ — "readers will immediately see the latest object globally" — stated (list-after-write: "the list operation reflects all objects at that point in time", tool paraphrase)
- Concurrent writes to one key: last writer wins; API key permission changes may take up to a minute — same page — stated (paraphrase)
- A 404 after a timeout does not prove an earlier PutObject failed — conditional-operations page — stated (paraphrase)

## 7. Buckets
- Naming — https://developers.cloudflare.com/r2/buckets/create-buckets/ — "Bucket names can only contain lowercase letters (a-z), numbers (0-9), and hyphens (-)." plus no leading/trailing hyphen, 3-63 characters — stated
- Private by default — https://developers.cloudflare.com/r2/buckets/public-buckets/ — "By default, buckets are never publicly accessible and will always require explicit user permission to enable." — stated. r2.dev being off by default: inferred ("Under Public Development URL, select Enable").
- Location hints: apac, eeur, enam, weur, wnam, oc; jurisdictions: default, eu, us, fedramp, fedramp-high — https://developers.cloudflare.com/api/resources/r2/subresources/buckets/methods/create/ — "Jurisdiction where objects in this bucket are guaranteed to be stored." — stated
- Jurisdiction changes the endpoint — https://developers.cloudflare.com/r2/api/tokens/ — "Jurisdictional buckets need a jurisdiction endpoint: EU (`.eu.`), FedRAMP (`.fedramp.`), or US (`.us.`). Each jurisdiction requires its own client." (tool paraphrase) — stated. Default endpoint has no jurisdiction part.
- Limits — https://developers.cloudflare.com/r2/platform/limits/ — "5 GiB (single-part) / 4.995 TiB (multi-part)" — stated. Multipart max 10,000 parts.
- Rate limits: bucket management ops 50/s per bucket; REST API 1,200 requests per five minutes per account; 1 write per second to the same object key, above which 429; r2.dev throttled and not for production — same page — stated
- Bucket count: default 100,000 per account — same page — stated

## 8. DNS and per-hostname SSL
- Add a CNAME: DNS Records page, add record, type CNAME, fill fields incl. proxy status, save — https://developers.cloudflare.com/dns/manage-dns-records/how-to/create-dns-records/ — "decide whether hostname traffic is proxied through Cloudflare." — stated
- Token permission for DNS records: that page names none. The permissions page lists Zone scope "DNS Read" / "DNS Edit" (API: "DNS Write") — https://developers.cloudflare.com/fundamentals/api/reference/permissions/ — stated. The docs say "Zone > DNS > Edit" is not written in that form on pages I read.
- Zone settings: "Zone Settings Read" / "Zone Settings Edit" (API: "Zone Settings Write") — permissions page — stated. The SSL-modes page names "Zone Settings Write" only for opting out of Automatic SSL/TLS — https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/ — stated. For the general mode change PATCH, the permission is not stated there.
- Per hostname: Configuration Rules have an SSL setting with values off, flexible, full, strict, origin_pull — https://developers.cloudflare.com/rules/configuration-rules/settings/ — "Use this setting to configure the SSL/TLS encryption mode for matching requests." — stated. The SSL-modes page says: "To use this feature on specific hostnames - instead of across your entire zone - use a configuration rule." Free plan has 10 Configuration Rules — https://developers.cloudflare.com/rules/configuration-rules/ — stated. That the SSL setting itself is available on Free: not stated in the docs (inferred yes, since rules are available on all plans).
- Token permission for Configuration Rules: "Config Rules Read/Edit" (API "Config Settings Read/Write") — permissions page — stated

## 9. SSL/TLS modes and Railway
- Flexible: "Traffic from visitors to Cloudflare can be encrypted via HTTPS, but traffic from Cloudflare to the origin server is not." — https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/ — stated
- Full: HTTPS to origin "without validating the origin's certificate." Full (strict): "added validation of the origin server's certificate" (public CA or Cloudflare Origin CA) — same page — stated
- New zones default to Automatic SSL/TLS, which picks the mode and will not go to a less secure one — same page — stated
- Railway: "Do not use Full (Strict) mode with Railway." and "Use Full mode." Strict can fail during certificate renewal windows; Flexible causes redirect loops — https://docs.railway.com/networking/troubleshooting/ssl — stated. This is Railway's doc, not Cloudflare's; Cloudflare's docs say nothing Railway-specific and "strongly recommend" Full or Full (strict).
- Railway setup: set SSL/TLS to Full, enable Universal SSL, look for the "Cloudflare proxy detected" label (search summary of https://docs.railway.com/networking/domains/working-with-domains, paraphrase) — stated by Railway

## 10. Proxy limits on Free
- Max upload 100 MB on Free (Pro 100 MB, Business 200 MB, Enterprise up to 5 GB) — https://developers.cloudflare.com/cache/concepts/default-cache-behavior/ — "Max upload size | 100 MB | 100 MB | 200 MB | Up to 5 GB." — stated
- Proxy Read Timeout is 125 seconds (HTTP 524), configurable only on Enterprise — https://developers.cloudflare.com/fundamentals/reference/connection-limits/ — "Yes, for Enterprise zones." — stated. The 524 page says the origin did not respond "before the default 125 seconds" — https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/ — stated. So "125 seconds" is stated; 100 s and 120 s do not appear.
- Proxy Write Timeout 30 s (not adjustable); Proxy Idle Timeout 900 s (HTTP 520); client-facing HTTP/1.1 keep-alive and HTTP/2 idle 400 s — connection-limits page — stated
- Docs suggest moving requests that regularly exceed 125 s to a DNS-only subdomain — 524 page — stated (paraphrase)
- Buffering / SSE: no Free-plan statement about text/event-stream in the standard proxy found. A Configuration Rules setting "Response Body Buffering" (`standard` or `none`) exists; none streams the body directly, at some cost to WAF inspection — https://developers.cloudflare.com/rules/configuration-rules/settings/ and https://developers.cloudflare.com/rules/configuration-rules/response-body-inspection/ (the latter via search summary; paraphrase). Plan availability of that setting: not stated in the docs. The Response Body inspection page advises not serving streaming APIs as text/html or text/plain (paraphrase). The zone setting `response_buffering` is Enterprise-only and off by default (search summary, paraphrase; page not opened). The Tunnel buffering note (text/event-stream header) applies to Cloudflare Tunnel, not to a Railway origin.
- WebSockets: not researched, per brief.

## 11. Client address and origin authenticity
- `CF-Connecting-IP` — https://developers.cloudflare.com/fundamentals/reference/http-headers/ — "`CF-Connecting-IP` provides the client IP address connecting to Cloudflare to the origin web server." — stated
- `X-Forwarded-For` — same page — "`X-Forwarded-For` maintains proxy server and original visitor IP addresses." If absent Cloudflare sets it to the CF-Connecting-IP value; if present it appends. Cloudflare recommends CF-Connecting-IP or True-Client-IP for logging — stated
- True-Client-IP — same page — "`True-Client-IP` is only available on an Enterprise plan." — stated
- IP ranges: published at https://www.cloudflare.com/ips/; docs advise "allow Cloudflare IP addresses at your origin web server" and drop other traffic to ports 80 and 443 — https://developers.cloudflare.com/fundamentals/concepts/cloudflare-ip-addresses/ — stated. Whether that is practical on Railway (no firewall control): not stated in the docs.
- Authenticated Origin Pulls — https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/ — "Authenticated Origin Pulls (AOP) helps ensure requests to your origin server come from the Cloudflare network." Available on all plans — stated. The origin must check the client certificate; Railway support for that: not stated in the docs.

## 12. Bot protection on Free
- Bot Fight Mode cannot be skipped by custom rules — https://developers.cloudflare.com/bots/get-started/bot-fight-mode/ — "You cannot bypass or skip Bot Fight Mode using WAF custom rules or Page Rules." — stated. Also https://developers.cloudflare.com/waf/custom-rules/skip/ — "you cannot skip Bot Fight Mode (available on the Free plan)." — stated
- Bot Fight Mode may challenge API or mobile traffic — bot-fight-mode page — "may challenge API or mobile app traffic" — stated
- Ways around it: an IP Access rule that matches first; Super Bot Fight Mode (paid) supports Skip; or turn Bot Fight Mode off in Security Settings under Bot traffic — bot-fight-mode page — stated (paraphrase)
- Default on or off: not stated in the docs (pages only give steps to turn it on and off).
- Browser Integrity Check: "Browser Integrity Check is enabled by default." It "challenges visitors without a user agent"; can be skipped with a custom rule using a skip action, or switched per path with a Configuration Rule (`bic`) — https://developers.cloudflare.com/waf/tools/browser-integrity-check/ and settings page — stated. Plan availability of the per-path options: not stated there; custom rules are on Free (5 rules, Skip allowed) — https://developers.cloudflare.com/waf/custom-rules/ — "All except Log" — stated.
- Security Level / Under Attack: default not stated; "Under Attack mode may affect some actions on your domain, such as your API traffic."; enable or disable it for an API or part of a domain with a configuration rule (`security_level`: off, essentially_off, under_attack) — https://developers.cloudflare.com/waf/tools/security-level/ — stated
- Python daemon with bearer token: the docs do not describe this case. Inferred: a request with a normal User-Agent passes Browser Integrity Check; Bot Fight Mode may challenge it and a challenge cannot be solved by a script, so test or exempt by IP Access rule or turn BFM off. Mark: inferred.
- Free rate limiting rules — https://developers.cloudflare.com/waf/rate-limiting-rules/ — Free: number of rules "1"; counting characteristic "IP"; rule match "Path, Verified Bot"; counting period "10 s"; mitigation timeout "10 s" — stated (table)

## 13. Caching defaults
- Cache is by extension — https://developers.cloudflare.com/cache/concepts/default-cache-behavior/ — "Cloudflare only caches based on file extension and not by MIME type." — stated
- HTML and JSON — same page — "The Cloudflare CDN does not cache HTML or JSON by default." — stated
- no-store / private honoured — same page — not cached when "The `Cache-Control` header is set to `private`, `no-store`, `no-cache`, or `max-age=0`." — stated
- R2 detail: public bucket caching does not affect the S3 API or Worker bindings — https://developers.cloudflare.com/r2/reference/consistency/ — stated (paraphrase)

## Conflicts and open questions
- Names differ by surface: the dashboard says "Edit", the permission-groups API says "Write"; the R2 tokens page uses "Workers R2 Storage Write/Read", the fundamentals page's dashboard column "Workers R2 Storage Edit/Read". Use "Edit" in the dashboard, "Write" in API policy JSON.
- The task's "Zone > DNS > Edit" form: docs list "DNS Edit" under Zone scope; same for "Zone Settings Edit".
- Cloudflare recommends Full (strict) where possible; Railway says never use it. Not resolved by the docs; Railway's guidance is specific to its certificates.
- Whether the Authentication error on `/r2/buckets` means R2 is not enabled or the token lacks a Workers R2 Storage permission: not stated in the docs; both fit.

## Not stated in the docs
- Whether a payment method is required to enable R2 within the free tier.
- Whether editing a token's permissions leaves its value unchanged (only that editing is possible).
- Smallest lifecycle age; which timestamp age counts from; whether CopyObject onto the same key resets it.
- Whether Object Read & Write can set lifecycle rules via S3 (the docs say configuration needs Admin).
- A "Workers R2 SQL" permission group name (not seen).
- Bot Fight Mode and Security Level defaults on a new Free zone.
- Free-plan SSE/text/event-stream buffering behaviour in the standard proxy; plan availability of Response Body Buffering.
- Whether Free-plan zones can set SSL mode per hostname (the setting exists in Configuration Rules, which are on Free; no explicit plan statement).
- Whether Railway can enforce Authenticated Origin Pulls or an IP allowlist.
- Delete-bucket and lifecycle REST permission names (pages not read).

## Click-by-click for the owner
Steps as the docs give them today; menu names may differ slightly in the live dashboard.

Enabling R2 (https://developers.cloudflare.com/r2/get-started/):
1. Log in to the Cloudflare dashboard.
2. Go to Storage & databases > R2 > Overview.
3. Finish the checkout flow that adds an R2 subscription to the account. Expect a payment-method prompt (not confirmed by the docs); the free tier is 10 GB-month, 1 M Class A, 10 M Class B per month.

Make a new custom token with R2 edit, Zone DNS edit and Zone Settings edit (https://developers.cloudflare.com/fundamentals/api/get-started/create-token/):
1. Account token: Manage Account > API Tokens. (User token: My Profile > API Tokens.) The docs prefer account tokens for service tokens "if your endpoints are compatible."
2. Select Create Token, name it, start from scratch (no template).
3. Policy 1: type Account, resource = the one account; permission "Workers R2 Storage" = Edit.
4. Policy 2: type Zone, resource = the one specific zone; permissions "DNS" = Edit and "Zone Settings" = Edit. Add "Config Rules" = Edit only if per-hostname SSL mode is wanted.
5. Optional: Token expiration and Client IP Address Filtering.
6. Continue to summary, review, Create Token, copy the value (shown only once).
7. For S3 credentials from this token: Access Key ID = token id (from the verify/list call), Secret = SHA-256 of the token value (https://developers.cloudflare.com/r2/api/tokens/).

Add permissions to the existing token instead: Manage Account > API Tokens (or My Profile > API Tokens), select the token, edit it, add the policies above, save (flow from an AI Search docs example; value-unchanged not stated; Roll, which does change the value, is a separate three-dot menu action).

Make bucket-scoped R2 S3 keys (https://developers.cloudflare.com/r2/api/tokens/): R2 Overview > Account Details > Manage next to API Tokens > choose Account or User API token > permission Object Read only or Object Read & Write > scope to the chosen bucket(s) > Create > copy Access Key ID and Secret Access Key (shown once). Endpoint: `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`.

## Not read
- Pages not opened: R2 API reference for delete bucket and lifecycle endpoints, R2 Data Catalog / R2 SQL token pages, Cloudflare Account API tokens dashboard page, Page Rules, WebSocket docs, the Response Body Buffering page itself (only via search summary), the Cloudflare Origin CA docs, and the Cloudflare tunnel pages (irrelevant to a Railway origin).
- Reason: budget and the question list; each is flagged above as not stated or paraphrase.
