# Onshape OAuth app registration and API: documentation brief (read Thu 2026-12-03)

Method note: pages were read through a fetch tool that summarises. Text in double quotes below is quoted in that tool's output as the page's words; anything else is a paraphrase of the page and is marked "(paraphrase)". Quotes were not re-checked against the live HTML. Forum items are marked FORUM.

## Short answer
- Register at https://cad.onshape.com/appstore/dev-portal (My account > Developer > OAuth applications > Create new OAuth application). Fields: Name, Primary format, Summary, Redirect URLs, Type, OAuth URL, "Supports collaboration", Permissions.
- Scope names: OAuth2ReadPII (profile), OAuth2Read (documents), OAuth2Write, OAuth2Delete, OAuth2Purchase, OAuth2Share. For sign-in plus read-only use, tick OAuth2ReadPII and OAuth2Read only.
- Redirect URLs must be https; http is documented only for `http://localhost:<port>` (installed desktop apps). Several URLs per app are documented as "at least one"; PenguinCAM's own guide registers an https and a localhost URL together. Exact-match rule: not stated in the docs.
- Authorize `https://oauth.onshape.com/oauth/authorize`, token `https://oauth.onshape.com/oauth/token`. Access token lasts 60 minutes; each refresh returns a new refresh token; refresh token lasts as long as the user's grant.
- The secret is shown once at creation; the Keys and secret tab has "regenerate". Whether the old secret dies at once: not stated in the docs.
- Which scope each of sessioninfo, /api/companies, /api/teams needs: not stated in the docs. Test it with a read-only app.
- Whether strangers can authorize an unpublished OAuth app: not stated in the docs; only a FORUM reply says it works without App Store registration.
- Limits: Free/Standard/EDU Student 2,500 calls per user per year; EDU Educator 2,500 per company; EDU Enterprise 10,000 per enterprise. A private OAuth app's calls count against the app owner's account (user if created in Developer portal, company if created in Company/Classroom/Enterprise settings). Only 2xx/3xx calls count.
- Panel phase: extensions are registered on the app's Extensions tab; action URL takes `{$documentId}`, `{$workspaceOrVersionId}`, `{$elementId}`, `{$companyId}` (document owner), `{$sessionCompanyId}`; `userId` and `companyId` arrive as default query parameters for the element tab.
- Sister app PenguinCAM uses `https://cad.onshape.com/oauth/authorize` and `/oauth/token` with scopes `OAuth2Read OAuth2ReadPII`; that differs from the host the docs name (see Conflicts).

## 1. Registering an OAuth application
- Portal URL today is https://cad.onshape.com/appstore/dev-portal — https://cad.onshape.com/help/Content/Plans/developer-myaccount.htm — "Click your Account user icon in the top right corner of Onshape... click My account... click Developer." The URL itself is given in the fetch output for that page — stated
- Company, classroom and enterprise admins use Company/Classroom/Enterprise settings instead; Developer settings link is named in https://onshape-public.github.io/docs/auth/oauth/ — "Company/Classroom/Enterprise Settings" or "My Account Settings." — stated
- Path: Developer page, OAuth applications, "Create new OAuth application" — https://cad.onshape.com/help/Content/Plans/my_account_developer.htm — (paraphrase) — stated
- Form fields — https://cad.onshape.com/help/Content/Plans/my_account_developer.htm and https://cad.onshape.com/help/Content/Plans/enterprise_settings_developer.htm — (paraphrase) Name (shown to users); Primary format (unique id such as a reverse-domain string, not shown to users); Summary (shown when users are asked to grant access); Redirect URLs; Type (Integrated Cloud App, Connected Cloud App, Connected Desktop App); OAuth URL (starts the OAuth2 flow; may be blank for local work); Settings "Supports collaboration"; Permissions — stated
- Required: the app "must specify at least one" redirect URL (paraphrase); the pages do not mark other fields as required; OAuth URL may be left blank and added later — https://cad.onshape.com/help/Content/Plans/enterprise_settings_developer.htm — (paraphrase) — stated
- Not changeable after registration: Primary format — https://cad.onshape.com/help/Content/Plans/my_account_developer.htm — "Cannot be changed after the application is registered." — stated. A web search snippet also says Name cannot be changed (search result, not read on the page): treat as unconfirmed.
- Changeable later: Permissions ("on the app's Permissions tab"); OAuth URL ("added later") — enterprise_settings_developer.htm — (paraphrase) — stated. Redirect URL editability: not stated in the docs.
- Secret shown once — https://cad.onshape.com/help/Content/Plans/enterprise_settings_developer.htm — "You will not be able to access this secret key again." — stated
- Redirect URLs need SSL, with two exceptions for installed desktop apps — same page — (paraphrase) "https; exceptions `http://localhost:<port>` and `urn:ietf:wg:oauth:2.0:oob`" — stated. So http://localhost:PORT is allowed; whether a web (non-desktop) type app may register it: not stated in the docs.
- Multiple redirect URLs: docs say "at least one"; no maximum stated. FORUM (non-staff): https://forum.onshape.com/discussion/14339/getting-starting-in-c — adding more allowed URLs in the registration fixed an invalid-redirect error — inferred
- Exact match: the docs do not state a matching rule. FORUM: token request error "Application requested an invalid redirect URL http://localhost:9326" fixed by registering the URL and using it in both places — https://forum.onshape.com/discussion/14339/getting-starting-in-c — inferred. The redirect_uri also goes in the token POST (PenguinCAM code does this, onshape_integration.py:175) — inferred
- App ownership: apps made in the Developer portal count against the user; apps made in Company/Classroom/Enterprise settings count against the company — https://onshape-public.github.io/docs/auth/oauth/ — "User-created apps are owned by the user and count toward user API limits." (paraphrase: company ones count toward company limits) — stated
- "Admin team" field: not stated in the docs (no such field on the two help pages). Admins "can assign internal users, aliases, and teams to apps" in Developer Settings — https://onshape-public.github.io/docs/app-dev/ — (paraphrase) — stated

## 2. Scopes and endpoints
- Permission names and strings — https://cad.onshape.com/help/Content/Plans/enterprise_settings_developer.htm — (paraphrase) Read profile information (OAuth2ReadPII); Read documents (OAuth2Read); Write to documents (OAuth2Write); Delete documents and workspaces (OAuth2Delete); Request purchases (OAuth2Purchase); Share and unshare documents (OAuth2Share) — stated
- The OAuth guide gives no scope list — https://onshape-public.github.io/docs/auth/oauth/ — "permissions scope (such as users' documents or profile information)" — stated
- (a) Identity: sessioninfo is the documented identity call — https://onshape-public.github.io/docs/auth/oauth/ — "https://cad.onshape.com/api/users/sessioninfo" — stated. Which scope returns id, name or email: not stated in the docs. OAuth2ReadPII is described only as "read profile information" — inferred that it covers name/email.
- (b) Companies and teams endpoints (/api/companies, /api/teams): scope needed not stated in the docs; the 403 page says "Check that your API key or OAuth authentication has sufficient scope" — https://onshape-public.github.io/docs/api-adv/errors/ — paraphrase of 403 text — stated. The OAuth page names a Company/findCompany call for enterprise ids.
- (c) Documents: OAuth2Read "Read documents" — enterprise_settings_developer.htm — stated.
- Versioned paths: docs page does not list a current version; PenguinCAM code uses `https://cad.onshape.com/api/v13` (onshape_integration.py:50). sessioninfo documented without a version in the OAuth guide. Current latest version: not stated in the docs pages read.

## 3. Flow endpoints and tokens
- Authorize: GET `https://oauth.onshape.com/oauth/authorize`; token: POST `https://oauth.onshape.com/oauth/token`, URL-encoded form body — https://onshape-public.github.io/docs/auth/oauth/ — stated (parameter list itself not given in the fetch; standard `response_type=code`, `client_id`, `redirect_uri`, `scope`, `state` appear in PenguinCAM code, see below)
- API calls: header `Authorization: Bearer <accessToken>`; a 401 means invalid or expired token — same page — stated
- Access token life — same page — "a new access_token value that can be used for the next 60 minutes." — stated
- Refresh: POST with `grant_type`, `refresh_token`, `client_id`, `client_secret` — same page — stated. Rotation: "Each refresh also returns a new refresh token. Store both tokens and update them on every refresh." (paraphrase) — stated
- Refresh token life: "valid for the lifetime of the user's grant" (paraphrase, same page) — stated; no fixed day count
- Revocation: "If a user who previously granted access to your application decides to revoke the grant, the refresh token is invalidated." — same page — stated. Users revoke from their account's Applications tab (search-result snippet of the help center; page not read).
- `company_id`: for Enterprise users, either select the enterprise name/URL on sign-in instead of cad.onshape.com, or call Company/findCompany and append the id as a query parameter on /authorize — same page — (paraphrase) — stated
- Token lengths: not stated in the docs. Authorization code lifetime: not read (FORUM thread exists: https://forum.onshape.com/discussion/12268/what-is-the-oauth-authorization-code-lifetime).
- A programmatic token-revocation endpoint: not stated in the docs.

## 4. Who can use an unpublished app; publishing
- New App Store entry is private to the owner and chosen teams — https://cad.onshape.com/help/Content/Plans/developer-myaccount.htm — (paraphrase) "Only you and any internal teams you select under Team Visibility can see it, and individual users subscribe to it" — stated. This is about the store entry and extensions, not about who may run the OAuth consent.
- Internal testing: admins add internal users who then see the app's extensions — search snippet of enterprise_settings_developer.htm — "Users added here automatically see the associated app extensions in their Onshape UI" — stated (snippet). Light users cannot be added.
- Can any Onshape account authorize an unpublished OAuth app: not stated in the docs. https://onshape-public.github.io/docs/auth/ says only "Automation scripts (or applications not meant for the Onshape App Store) may use either OAuth2 or API Keys for authentication." FORUM (not staff-verified in my read): https://forum.onshape.com/discussion/5450/api-oauth-support — "it'll work without registering with the app store" — inferred. A 2016 FORUM reply says OAuth2 was then "not meant for end-user accounts", dated.
- Consent screen text the first time: not stated in the docs. The Summary field is "shown when users are asked to grant access" (paraphrase), so the user sees Name, Summary and the permission list — inferred.
- Publishing requirements — https://onshape-public.github.io/docs/app-store/checklist — (paraphrase) 17-step checklist including OAuth2, store entry, beta with "at least 5 active testers", developer agreement signed and returned, final testing about a week, email Developer Relations with publish date — stated. Outcomes: "Approved for release," "Approved for release with feedback," "Changes required before another round of testing." — stated
- Visibility options: checklist "does not describe a private visibility setting" (my reading); Team visibility used for beta — "first create a team and then ensure your app is shared with that team" — stated. An "unlisted" option: not stated in the docs.
- Publishing lifts limits — https://onshape-public.github.io/docs/auth/limits — "Calls from publicly available App Store OAuth2 apps" do not count (paraphrase) — stated
- "All applications must authenticate with OAuth2 to be approved in the Onshape App Store" — https://onshape-public.github.io/docs/auth/ — stated
- Developer license/agreement to get API access: https://cad.onshape.com/help/Content/Home/app_store_faqs.htm — (paraphrase) developers must sign a developer agreement in the developer portal — stated. Whether an Education account needs a separate licence: not stated in the docs.

## 5. API limits
- Annual calls — https://onshape-public.github.io/docs/auth/limits — table: Enterprise and Enterprise GOV "10,000 per Full User in Company"; Professional "5,000 per User in Company"; EDU Student, Free, Standard "2,500 per User"; EDU Enterprise "10,000 per Enterprise"; EDU Educator and Pro Discovery "2,500 per Company" — stated
- What counts: API keys, private OAuth2 apps, and API Explorer via keys/OAuth2, "only counted if they return 2xx or 3xx Response Codes" — same page — stated. 4xx and 5xx not counted.
- What does not count: calls by publicly available App Store OAuth2 apps, Onshape web and mobile clients, Explorer under an Onshape session, webhook notifications — same page — (paraphrase) — stated
- Counted against whom: the app's owner — https://onshape-public.github.io/docs/auth/oauth/ — "User-created apps are owned by the user and count toward user API limits." Company-created apps count toward company limits — stated. So users who sign in do not spend their own allowance (inferred from ownership rule; not worded that way).
- Token endpoint or refresh counting: not stated in the docs. OAuth traffic to oauth.onshape.com is a different host; FORUM staff Jason_S: "the OAuth domain is only used for getting a token" (paraphrase, https://forum.onshape.com/discussion/6757/oauth-401-error-when-attempting-to-get-a-token) — inferred only.
- Over the cap: "once the annual API call limit is reached, subsequent API requests are rejected" (search-result summary of the limits page) — stated, error code not stated.
- Rate limit — limits page — (paraphrase) varies by endpoint, exceeding returns 429. No per-minute figure: not stated in the docs.
- 429 and Retry-After — https://onshape-public.github.io/docs/api-adv/errors/ — "This is the number of seconds before the counter for this endpoint resets." — stated (the limits page itself does not mention Retry-After).
- Usage view — https://cad.onshape.com/help/Content/Plans/my_account_developer.htm — (paraphrase) the Developer page has an API usage view with an "Annual API limits for" dropdown; admins get emails at 25%, 50%, 75%, 100% — stated

## 6. Rotating the client secret
- Control exists — https://cad.onshape.com/help/Content/Plans/enterprise_settings_developer.htm — (paraphrase) "The Keys and secret tab lets you copy the OAuth client identifier and regenerate the client secret. The page gives no further detail on regeneration." — stated
- Old secret stops at once: not stated in the docs. Grace period: not stated in the docs.

## 7. Extensions (panel phase)
- Registered on the app's Extensions tab: name, optional description, location, context, action URL, action type (GET, POST, Open in new window), optional POST body, "Show response", icon; only one element tab extension per app — enterprise_settings_developer.htm — (paraphrase) — stated
- Element right panel exists as a location (contexts Part, Document, Part Studio, Assembly, Sub assembly, Feature, Mate, Mate feature) and does not support action types; the Hello World example uses `http://localhost:8000?documentId={$documentId}&workspaceId={$workspaceOrVersionId}&elementId={$elementId}` — https://onshape-public.github.io/docs/app-dev/extensions/ and https://onshape-public.github.io/docs/app-dev/helloworld/ — (paraphrase) — stated
- Template syntax: "The action URL replaces attributes in the format {$attribute} with the appropriate value." — extensions page — stated
- Attributes (paraphrase except as quoted): `{$documentId}` "The Onshape ID for the current or selected document."; `{$workspaceOrVersionId}`; `{$workspaceOrVersion}` (w or v); `{$elementId}`; `{$tabElementId}`; `{$partId}`; `{$companyId}` "The ID for the company that owns the document."; `{$sessionCompanyId}` "The company ID for the signed-in user's session." (Enterprise only, defaults to `cad`) — extensions page — stated. `{$workspaceId}` and `{$versionId}` are marked DEPRECATED; there is no `{$userId}` template attribute.
- Element tab default query parameters: `documentId`, `workspaceId`, `versionId`, `elementId`, `server`, `companyId`, `userId`, `locale`, `clientId` — extensions page — stated. So the tab iframe is told the user id and the document's company id; the right panel's iframe gets only the template attributes you put in the URL (so no user id there) — inferred.
- Iframe security: validate the `server` query parameter against message origin; no redirects to another base URL — extensions page — (paraphrase) — stated
- GET/POST action URLs time out after 180 seconds — same page — stated

## 8. Enterprise accounts
- Enterprise users sign in at a company URL; the OAuth guide says to select "the enterprise name and URL instead of cad.onshape.com" during authorization, or pass `company_id` on /authorize — https://onshape-public.github.io/docs/auth/oauth/ — (paraphrase) — stated
- API base URL for Enterprise (company.onshape.com): not stated in the docs pages read. `{$sessionCompanyId}` "defaults to `cad` otherwise" suggests the host prefix is the company id — inferred.
- Whether a token from oauth.onshape.com works against company.onshape.com: not stated in the docs.

## Conflicts and open questions
- Authorize/token host: the docs say `https://oauth.onshape.com/oauth/authorize` and `/oauth/token`; PenguinCAM uses `https://cad.onshape.com/oauth/authorize` and `/oauth/token` and it has worked (verified by the owner 2026-09-13 per workspace notes). Both appear to work; the docs host is the documented one.
- The OAuth guide says the Developer settings page is "My Account Settings", the help page says My account > Developer, and the dev-portal URL is a separate page. All likely the same screen.
- Name versus Primary format immutability: help pages state Primary format cannot change; a search snippet says Name cannot. Check the form.
- Limits page says refresh/OAuth token calls are not mentioned; the 4xx-not-counted rule means failed sign-ins cost nothing, but successful sessioninfo and companies calls cost one each against the app owner.

## Not stated in the docs
- Exact-match rule for redirect_uri; whether redirect URLs can be edited later; a maximum number of URLs; whether http://localhost is allowed for a "Connected Cloud App" type.
- Which scope sessioninfo, /api/companies, /api/teams require; whether sessioninfo returns email under OAuth2ReadPII.
- Whether the old client secret stops at once after regenerate; any grace period.
- Whether any Onshape account (outside the owner's team) can authorize an unpublished app; the consent screen's exact wording.
- Whether the token endpoint or refresh counts against the annual allowance; per-minute rate figures.
- Token and code lengths; a revocation endpoint; the current latest /api/vN number; Enterprise API host mapping.
- An "Admin team" field and an "unlisted" visibility option (neither appears in the pages read).

## Click-by-click for the owner
1. Sign in at https://cad.onshape.com with the account that should own the app (apps made here count against that user's annual calls; for a company/classroom allowance use Company/Classroom/Enterprise settings instead).
2. Open https://cad.onshape.com/appstore/dev-portal, or click the account icon top right > My account > Developer.
3. Open the OAuth applications tab; click Create new OAuth application.
4. Fill in Name (shown to users), Primary format (a unique reverse-domain string you cannot change), Summary (shown on the consent screen), Type (Integrated Cloud App or Connected Cloud App for a web service; pick by trial, the docs do not say which), OAuth URL (may be blank; fill it with the service's sign-in start page later if wanted).
5. Redirect URLs: add `https://<host>/signin/callback`. For development also add `http://localhost:<port>/signin/callback` (documented only as a desktop-app exception; PenguinCAM registers one this way).
6. Permissions: tick only "Read profile information" (OAuth2ReadPII) and "Read documents" (OAuth2Read). Leave Write, Delete, Purchase, Share unticked. They can be changed later on the Permissions tab.
7. Create the application. Copy the secret key at once: it is shown only now ("You will not be able to access this secret key again"). Put it in a secret store, not in code.
8. The client identifier is on the app's Keys and secret tab, where the secret can also be regenerated. Request scope in /authorize as `OAuth2ReadPII OAuth2Read` (space-separated, as PenguinCAM does).
9. Test: sign in with a second Onshape account to learn whether outside accounts can authorize (not stated in the docs).

## Sister app: PenguinCAM (local files)
- Authorize URL: `https://cad.onshape.com/oauth/authorize` — /repos/popcornpenguins/PenguinCAM/onshape_integration.py:147 — `auth_url = f"{self.BASE_URL}/oauth/authorize"` with BASE_URL at line 49 — stated
- Token URL: `https://cad.onshape.com/oauth/token` — onshape_integration.py:180 — `f"{self.BASE_URL}/oauth/token"` (also refresh at line 225, `grant_type` `refresh_token` at 219) — stated
- Scopes requested: `OAuth2Read OAuth2ReadPII` — onshape_integration.py:118 — `config['scopes'] = 'OAuth2Read OAuth2ReadPII'` — stated
- Redirect: default `{base_url}/onshape/oauth/callback` — onshape_integration.py:115 — stated. Default expiry 3600 seconds if absent (line 193) — stated. API base `https://cad.onshape.com/api/v13` (line 50).
- Credentials are read from environment variables ONSHAPE_CLIENT_ID and ONSHAPE_CLIENT_SECRET (values not printed); the file has a built-in fallback id belonging to the production app (per workspace instructions).
- Registration steps documented — /repos/popcornpenguins/PenguinCAM/docs/INTEGRATIONS_GUIDE.md:31-73 — Profile picture > Preferences > "API & Developer Settings" > "OAuth applications" > "Create new OAuth application"; Name, Primary Format JSON, two Redirect URLs (https production and `http://localhost:6238/...`), tick "Read documents" and "Read user info", "Create application", copy Client ID and Secret ("The secret won't be shown again") — stated. Caution: that guide's menu path and "Primary Format: JSON" differ from Onshape's current help pages (Primary format is a unique identifier such as reverse-domain); treat as older.
- Extension notes: INTEGRATIONS_GUIDE.md:104-124 — Extensions tab, Location "Element tab", Context "Inside document", Action URL, Action Type GET, icon SVG up to 100KB; status "blocked pending Onshape support resolution" — stated
- Other docs: DEPLOYMENT_GUIDE.md:26 and INTEGRATIONS_GUIDE.md:292-294 say to keep redirect URLs matching exactly — stated.

## Not read
- Direct HTML of the dev-portal itself (login required); the live consent screen.
- Pages in the Onshape API Explorer/OpenAPI definition (scopes per endpoint), the authorization-code-lifetime and OAuth forum threads in full, https://onshape-public.github.io/docs/app-store/testingguidelines and /quality, and Enterprise settings pages beyond the Developer page.
