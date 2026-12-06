# Railway public docs brief (read Thu 2026-12-03)

Method: raw Markdown of docs.railway.com pages fetched with curl (`<page>.md`); quotes are copied from that raw text. The Web fetch tool paraphrases, so none of its output is quoted. Source tags: [docs] = docs.railway.com, [forum] = Railway Central Station (station.railway.com), the help station, used only where docs are silent. `llms.txt` at https://docs.railway.com/llms.txt lists every page.

## Short answer
- A new deployment becomes Active only after its healthcheck returns 2xx (or, with no healthcheck, as soon as the container starts). Only then does the old one get SIGTERM. Both overlap only for RAILWAY_DEPLOYMENT_OVERLAP_SECONDS (default 0).
- Draining default is 0 seconds: a stopping container gets SIGTERM then SIGKILL at once. For "slice" you must set RAILWAY_DEPLOYMENT_DRAINING_SECONDS (config-as-code `drainingSeconds`). The docs state no maximum, so test a several-minute value.
- Two "slice" copies can run together during a deploy unless a volume is attached. With a volume Railway allows only one active deployment, so there is a small downtime and no overlap. A single in-memory process with no volume is therefore at risk. Whether the private name resolves to both copies is not stated.
- Config as Code (railway.json/toml) is marked deprecated, working for legacy services until 2027-01-01. Infrastructure as Code (`railway config ...`) replaces it. The config file path does not follow Root Directory.
- Hobby is $5/month with $5 included. Per-service limit is 48 GB RAM / 48 vCPU, not 8 GB. Resource rates: $10/GB/month RAM, $20/vCPU/month. Hard limit minimum $10, set on Workspace Usage page.
- Tokens: account/workspace token at https://railway.com/account/tokens, read from RAILWAY_API_TOKEN; project token (one environment) from project settings, read from RAILWAY_TOKEN; only one may be set.
- CLI installs on aarch64 Linux by install script, npm, or binary; the script lists `aarch64-unknown-linux-musl`. `railway up` needs no GitHub app.
- Public edge limits: HTTP request up to 15 min if data flows, 5 min idle; websockets unlimited. No request body size limit stated.
- Not stated: both-name resolution during overlap, max draining/overlap, body size limit, SSE, CPU architecture, token expiry, org-approval steps for GitHub app (forum only).

## 1. Deploy sequence, healthcheck, no healthcheck
- Active is decided by the healthcheck, else by container start — https://docs.railway.com/deployments/reference — "If the deployment **has** a healthcheck configured, Railway will mark the deployment as `Active` when the healthcheck succeeds." and "If the deployment **does not** have a healthcheck configured, Railway will mark the deployment as `Active` after starting the container." — stated
- The new container goes live first; the old one is stopped after. — https://docs.railway.com/deployments/deployment-teardown — "if you trigger a new deploy, the previous version will be stopped and removed after the new version deploys." — stated
- Traffic switches only after the healthcheck passes. — https://docs.railway.com/deployments/healthchecks — "Railway will wait for this endpoint to serve a `2xx` status code before switching traffic to your new endpoint." — stated
- Healthcheck mechanics: path set in service settings (or `healthcheckPath`), any 2xx counts, polled until success. — https://docs.railway.com/deployments/healthchecks — "Railway will query the endpoint until it receives a successful response (any `2xx` status code)." — stated
- Timeout default 300 s; raise via settings, `RAILWAY_HEALTHCHECK_TIMEOUT_SEC`, or `healthcheckTimeout`. — https://docs.railway.com/deployments/healthchecks — "The default timeout on healthchecks is 300 seconds (5 minutes)." — stated
- Healthcheck is startup-only, never continuous. — https://docs.railway.com/deployments/healthchecks — "Railway does not monitor the healthcheck endpoint after the deployment has gone live." — stated
- Healthcheck requests come from host `healthcheck.railway.app`; an app that filters hosts must allow it, and it probes on `PORT`. — https://docs.railway.com/deployments/healthchecks — "you'll need to add `healthcheck.railway.app` to your list of allowed hosts." — stated
- Exact moment of traffic switch when no healthcheck is set is not defined beyond "Active after starting the container" (the process may not be listening yet). — https://docs.railway.com/deployments/reference — see quote above — inferred

## 2. Overlap and draining settings, signals
- Overlap: the old deployment stays active for a set time after the new one is Active. Settings pane, `overlap-seconds` text on the teardown page, but the Config as Code page names the key `overlapSeconds` (under `deploy`). — https://docs.railway.com/deployments/deployment-teardown — "Once the new deployment is active, the previous deployment remains active for a configurable amount of time." — stated
- Overlap variable and default 0. — https://docs.railway.com/variables/reference — "`RAILWAY_DEPLOYMENT_OVERLAP_SECONDS` | How long the old deploy will overlap with the newest one being deployed, its default value is `0`. Example: `20`" — stated
- Draining variable and default 0. — https://docs.railway.com/variables/reference — "`RAILWAY_DEPLOYMENT_DRAINING_SECONDS` | The SIGTERM to SIGKILL buffer time (in seconds), its default value is 0. Example: `30`" — stated
- Signal sequence: SIGTERM to the old deployment, SIGKILL after the grace time; no other signals. — https://docs.railway.com/deployments/reference — "By default, it is given 0 seconds to gracefully shutdown before being forcefully stopped with a SIGKILL. We do not send any other signals under any circumstances." — stated
- SIGTERM is sent "once the new deployment is online". Whether SIGTERM starts at the end of overlap or at activation is not spelled out. — https://docs.railway.com/deployments/reference — "Once the new deployment is online, the old deployment is sent a SIGTERM signal." — stated (relationship to overlap: not stated)
- Config-as-code keys, values written as strings in the examples. — https://docs.railway.com/config-as-code/reference — "The time in seconds between when the previous deploy is sent a SIGTERM to the time it is sent a SIGKILL." with `"drainingSeconds": "10"` and `"overlapSeconds": "60"` — stated
- Maximum value for overlap or draining: not stated in the docs.
- Node apps and SIGTERM have a troubleshooting page (not read): https://docs.railway.com/deployments/troubleshooting/nodejs-sigterm-handling.md

## 3. Private name during overlap, volumes, zero downtime
- Internal DNS name form and what it resolves to. — https://docs.railway.com/networking/private-networking/how-it-works — "The DNS name follows the pattern: `<service-name>.railway.internal`" — stated
- Whether the name resolves to both old and new containers during overlap: not stated in the docs. The page says the name "resolves to the internal IP addresses of the service" (plural addresses, but no overlap statement). — https://docs.railway.com/networking/private-networking/how-it-works — "Every service in a project and environment gets an internal DNS name under the `railway.internal` domain that resolves to the internal IP addresses of the service." — stated
- With a volume attached, no two deployments are active: downtime instead of overlap, even with a healthcheck. — https://docs.railway.com/deployments/healthchecks — "we prevent multiple deployments from being active and mounted to the same service. This means that there will be a small amount of downtime when re-deploying a service that has a volume attached, even if there is a healthcheck endpoint configured." — stated
- Singleton default: one deployment per service, "slight overlap for zero downtime". — https://docs.railway.com/deployments/reference — "the old version will be stopped and removed with a slight overlap for zero downtime." — stated
- Design consequence for "slice" (my reading): to forbid two copies serving, the docs offer no explicit "stop old first" switch; the only documented no-overlap case is a volume. Overlap defaults to 0 but the new container still reaches Active before the old gets SIGTERM, so both exist for at least the drain time. — https://docs.railway.com/deployments/deployment-teardown — see quotes above — inferred
- Railway can also redeploy a service on its own (host migration, security updates); "These deployments are mandatory and cannot be opted out of." — https://docs.railway.com/deployments/reference — stated
- Pausing: when Railway is busy, Free and rarely Hobby deploys are queued; Pro bypasses. — https://docs.railway.com/deployments/reference — "New deployments will be queued rather than immediately processed" — stated

## 4. Failed start or failed healthcheck
- Failed healthcheck marks the deploy failed. — https://docs.railway.com/deployments/healthchecks — "If your application fails to serve a `2xx` status code during this allotted time, the deploy will be marked as failed." — stated
- The old deployment staying active is implied by the order, not stated in so many words. — https://docs.railway.com/deployments/healthchecks — "Only then will the new deployment be made active and the previous deployment inactive." — inferred
- Without a healthcheck, a container that starts and then crashes becomes Active first, then Crashed; the restart policy applies. — https://docs.railway.com/deployments/reference — "A Deployment will remain in the `Active` state unless it crashes, at which point it will become `Crashed`." — inferred
- Restart policy default On Failure, max 10 restarts; Free/Trial cannot use Always. — https://docs.railway.com/deployments/restart-policy — "The default is `On Failure` with a maximum of 10 restarts." — stated

## 5. Monorepo, root directory, watch paths, config, Dockerfile
- Two services from one repo: each gets a Root Directory; Railway pulls only that directory. — https://docs.railway.com/deployments/monorepo — "Setting this means that Railway will only pull down files from that directory when creating new deployments." — stated
- CLI form: `railway environment edit --service-config backend source.rootDirectory /backend` — https://docs.railway.com/deployments/monorepo — "Alternatively, set the root directory from the CLI" — stated
- Config file path is absolute from repo root, not relative to Root Directory. — https://docs.railway.com/deployments/monorepo — "The **Railway Config File** does not follow the **Root Directory** path. You have to specify the absolute path for the `railway.json` or `railway.toml` file, for example: `/backend/railway.toml`" — stated
- Watch paths are gitignore-style, and a push matching none skips that service's deployment (so the other service is left alone). — https://docs.railway.com/builds/build-configuration — "any changes that don't match the patterns will skip creating a new deployment." — stated
- Watch paths operate from `/` even with a Root Directory. — https://docs.railway.com/builds/build-configuration — "if a Root Directory is provided, patterns still operate from `/`. For a root directory of `/app`, `/app/**.js` would be used" — stated
- Without watch paths a push redeploys every service connected to the repo and branch (my reading; the page only says watch paths prevent it). — https://docs.railway.com/deployments/monorepo — "To prevent code changes in one service from triggering a rebuild of other services in your monorepo, you should configure watch paths." — inferred
- With watch paths, empty commits do not deploy; use "Deploy Latest Commit". — https://docs.railway.com/deployments/github-autodeploys — "If watch paths are configured, empty commits do not trigger a redeploy." — stated
- Config as Code is deprecated; replaced by Infrastructure as Code. — https://docs.railway.com/config-as-code/reference — "**Config as Code is deprecated.** Prefer Infrastructure as Code. Existing files keep working for legacy services until **2027-01-01**" — stated. New docs at https://docs.railway.com/infrastructure-as-code (CLI: `railway config init|pull|plan|apply`; not read in detail, 27 KB page).
- railway.json supports `build.builder`, `build.watchPatterns`, `build.dockerfilePath`, `deploy.healthcheckPath`, `healthcheckTimeout`, `restartPolicyType`, `overlapSeconds`, `drainingSeconds`; config overrides dashboard. — https://docs.railway.com/config-as-code/reference — "Configuration defined in code will always override values from the dashboard." — stated
- Dockerfile: auto-detected at the root of the source directory, named `Dockerfile` exactly. — https://docs.railway.com/builds/dockerfiles — "Railway will look for and use a `Dockerfile` at the root of the source directory." — stated
- Custom path: variable `RAILWAY_DOCKERFILE_PATH` (e.g. `/build/Dockerfile`) or config `dockerfilePath`. — https://docs.railway.com/builds/dockerfiles — "set a variable named `RAILWAY_DOCKERFILE_PATH` to specify the path to the file." — stated
- Build context for a Dockerfile needing two repo folders: not stated in the docs. Documented facts: Root Directory limits what is pulled down; the default Root Directory is `/`. A service with Root Directory `/` plus a custom Dockerfile path would see the whole repo — my reading, untested. — https://docs.railway.com/builds/build-configuration — "The root directory defaults to `/`" — inferred
- Build args must be declared with `ARG` in the Dockerfile stage that uses them. — https://docs.railway.com/builds/dockerfiles — "you must specify them in the Dockerfile using the `ARG` command." — stated
- Staged changes: creating services/settings in the dashboard are staged and need "Deploy"; domain changes are not staged. — https://docs.railway.com/deployments/monorepo — "Networking changes aren't staged, so the domain is applied immediately." — stated

## 6. Deploy triggers, CLI deploy, images, rollback
- GitHub autodeploy on push to the connected branch; branch chosen in Service Settings. — https://docs.railway.com/deployments/github-autodeploys — "Services linked to a GitHub repository automatically deploy when new commits are pushed to the connected branch." — stated
- Autodeploy can be disabled; "Deploy Latest Commit" in the command palette (CMD+K). — https://docs.railway.com/deployments/github-autodeploys — "Click **Disable** to stop deploying automatically on new commits." — stated
- Autodeploy requirement: a project member with GitHub contributor access. — https://docs.railway.com/deployments/github-autodeploys — "Autodeploy works only when at least one project member has a connected GitHub account with contributor access to the repository." — stated
- Wait for CI: needs a GitHub Actions workflow with an `on: push` trigger; deploy waits in `WAITING`; failed workflow skips the deploy; 2-hour cap. — https://docs.railway.com/deployments/github-autodeploys — "new deployments sit in a `WAITING` state until every GitHub Actions check suite on the commit has finished." and "If the workflows have not all finished after two hours, the deployment is skipped." — stated
- `railway up` uploads local files without GitHub; respects .gitignore and `.railwayignore`. — https://docs.railway.com/cli/up — "Upload and deploy your project from the current directory to Railway." — stated
- `railway up` never exposes a service publicly. — https://docs.railway.com/cli/up — "`up` never exposes a service publicly on its own" — stated
- Non-interactive runs never create a project implicitly; link explicitly. — https://docs.railway.com/cli/up — "Scripts and CI never create projects implicitly." — stated
- Flags for CI: `-d/--detach`, `-c/--ci`, `--json`, `-s service`, `-e environment`, `-p project` (with `--project`, `--environment` is required). Exit code 1 if the deployment failed. — https://docs.railway.com/cli/up — "`1` - Deployment failed or crashed, or the run couldn't proceed" — stated
- Detached: poll `railway deployment list --json` until SUCCESS/FAILED. — https://docs.railway.com/cli/up — "newest first; watch .status until SUCCESS / FAILED" — stated
- Docker image deploy: `railway add --image nginx:latest`; Hobby+ registry detail on the Quick Start page. — https://docs.railway.com/cli/add — "`-i, --image <IMAGE>` | Create a service from a Docker image" — stated. Updating a prebuilt image service on a new tag: not read.
- Project token can run `railway up`, `railway redeploy`, `railway logs`. — https://docs.railway.com/cli/deploying — "Some actions you can perform with a project token: - Deploying code - `railway up`" — stated
- Rollback and Redeploy both reuse the selected deployment's source; rollback only within image retention (Free/Trial 24 h, Hobby 72 h, Pro 120 h, Enterprise 360 h). — https://docs.railway.com/pricing/plans — "Rolling back a removed deployment within the retention policy will restore the previous image, settings, and all variables with a new deployment; no redeployment is required." — stated
- Restart vs redeploy: Restart restarts the process in the container; Redeploy is a new deployment. CLI: `railway redeploy`, `railway restart`, `railway down` (remove latest). — https://docs.railway.com/deployments/reference — "Restarts the process within the deployment's container" — stated

## 7. Networking limits
- Edge limits table: request duration, idle, header size. — https://docs.railway.com/networking/public-networking/specs-and-limits — "HTTP requests can run for up to 15 minutes if data keeps transferring (for example, keep-alive heartbeats), and are otherwise closed after 5 minutes with no data transferred." — stated
- Idle HTTP/1.1 keep-alive: 60 s; max combined header 32 KB. — same page — "Idle HTTP/1.1 connections are closed after 60 seconds between requests. This does not apply to HTTP/2 or websocket connections." — stated
- Upload must finish within 5 minutes; no maximum body size is given. — same page — "Request bodies must finish uploading within 5 minutes." — stated (body size cap: not stated in the docs)
- Websockets are exempt from these limits. — same page — "Websocket connections are exempt from these duration and inactivity limits, and can stay open indefinitely, even while idle." — stated
- Server-sent events: no page says "SSE" explicitly. The 15 minute rule with heartbeats covers long streaming responses by implication; the monorepo example streams quotes from backend over HTTP. — https://docs.railway.com/networking/public-networking/specs-and-limits — "if data keeps transferring (for example, keep-alive heartbeats)" — inferred
- Rate limits: about 11,000 RPS per domain; 10,000 requests per connection. — same page — "11,000~ RPS" — stated
- Client address header: `X-Real-IP`; also `X-Forwarded-Proto` (always https), `X-Forwarded-Host`, `X-Railway-Request-Id`. — same page — "`X-Real-IP` for identifying client's remote IP." — stated. Behind Cloudflare the page does not say what `X-Real-IP` holds, nor mention `CF-Connecting-IP`: not stated in the docs.
- PORT: Railway injects `PORT`; the app should listen on it; a domain's target port is auto-detected, or set by hand. — https://docs.railway.com/deployments/healthchecks — "Railway will inject a `PORT` environment variable that your application should listen on." — stated
- Target ports: — https://docs.railway.com/networking/domains/working-with-domains — "if your application listens on a single port, Railway's magic automatically detects and sets it as the domain's target port." — stated
- Private DNS form `<service>.railway.internal`; use `http://` with the port the service listens on. — https://docs.railway.com/networking/private-networking — "http://api.railway.internal:PORT" — stated
- IPv6 versus IPv4: new environments resolve to both; legacy ones to IPv6 only. — https://docs.railway.com/networking/private-networking/how-it-works — "**New environments** (created after October 16, 2025): DNS names resolve to both internal IPv4 and IPv6 addresses" and "**Legacy environments**: DNS names resolve to IPv6 addresses only" — stated
- Must a service bind `::`: not stated on the pages read. A separate page, https://docs.railway.com/networking/private-networking/library-configuration, covers "dual-stack networking" (not read). A brand-new project's environment is dual-stack, so binding `0.0.0.0` should reach IPv4 — inferred, untested.
- Private network is runtime only, not during build. — how-it-works page — "Private networking is only available at **runtime**, not during the build phase." — stated
- Isolation per project and environment. — same page — "Services in **different environments** (e.g., production vs staging) cannot communicate over the private network" — stated
- Service without a public domain is unreachable from the internet: docs describe public exposure as opt-in via "Generate Domain" or a custom domain, and private networking as "No Public Exposure". No sentence says "unreachable". — https://docs.railway.com/networking/public-networking — "To expose a service to the internet: ... Click **Generate Domain**" — inferred
- Custom domain: dashboard gives a CNAME (e.g. `g05ns7.up.railway.app`) and a TXT record; both required. — https://docs.railway.com/networking/domains/working-with-domains — "Both records are required - the domain will not verify with only the `CNAME` in place." — stated
- Missing TXT gives 404. — same page — "If the `TXT` record is missing, requests to your custom domain will return a `404` error even after the `CNAME` resolves." — stated
- Cloudflare proxied (orange cloud) works; SSL/TLS mode must be Full, not Full (Strict). — same page — "you MUST set your SSL/TLS settings to **Full** -- Full (Strict) **will not work as intended**." — stated
- Proxied depth: only first-level subdomains without Cloudflare Advanced Certificate Manager. — same page — "if proxying is enabled, you can NOT use a domain deeper than a first level subdomain without Cloudflare's Advanced Certificate Manager." — stated
- Railway shows "Cloudflare proxy detected" when it sees the proxy; Universal SSL must be on. — same page (root+www walkthrough) — "you should see `Cloudflare proxy detected` on your Custom Domain in Railway with a green cloud." — stated
- Proxied cert behaviour: — https://docs.railway.com/networking/public-networking/specs-and-limits — "For proxied domains (Cloudflare orange cloud), we may not always be able to issue a certificate for the domain, but Cloudflare to Railway traffic will be encrypted with TLS using the default Railway `*.up.railway.app` certificate." — stated
- Custom domains are not available on the Free plan (Trial and Hobby yes). — https://docs.railway.com/pricing/free-plan — "Custom domains, cron jobs, region choice | No | Yes" (Free vs Trial) and Hobby "to use custom domains... upgrade to Hobby" — stated
- Certificates: Let's Encrypt, issuance expected within an hour, attempted for up to 72 hours. — specs page — "Railway attempts to issue a certificate for **up to 72 hours** after domain creation before failing." — stated

## 8. Machines
- CPU architecture: not stated in the docs. Railway Metal page not searched for it.
- Per-service limits by plan table (includes replica multiplication). — https://docs.railway.com/pricing/plans — "Hobby | 6 | 48 GB | 48 vCPU | 100 GB | 5 GB | 100 GB" (Replicas | RAM | CPU | Ephemeral | Volume | Image size) — stated. So 8 GB is not the Hobby limit; Free is 0.5 GB / 1 vCPU, Trial 1 GB / 2 vCPU, Pro 1 TB / 1,000 vCPU.
- The table's note — same page — "Note that these are maximum values and include replica multiplication." — stated
- Default vertical autoscaling to plan limits. — https://docs.railway.com/deployments/scaling — "By default Railway will scale your service up to the specified vCPU and Memory limits of your plan." — stated
- Optional per-replica caps (service Settings > Deploy > Replica Limits). — https://docs.railway.com/pricing/cost-control — "Replica limits allow you to limit the maximum amount of CPU and memory available to each replica." — stated
- Ephemeral disk: 1 GB Free, 100 GB paid. — https://docs.railway.com/deployments/reference — "Every service deployment has access to 1GB of ephemeral storage on the Free plan and 100GB on a paid plan." — stated
- Volumes: mounted at container start, not at build or pre-deploy; default size Free/Trial 0.5 GB, Hobby 5 GB. — https://docs.railway.com/volumes — "Volumes are mounted to your service's container when it is started, not during build time." — stated
- Regions: four, with ids `us-west2`, `us-east4-eqdc4a`, `europe-west4-drams3a`, `asia-southeast1-eqsg3a`. — https://docs.railway.com/deployments/regions — "By default, Railway deploys to your preferred region, which you can change in your Account Settings." — stated
- Region change has no downtime, except with a volume (migration, downtime). — same page — "There will be no downtime when changing the region of a service, except if it has a volume attached to it" — stated
- Replicas: plan maxima are Free 1, Trial 2, Hobby 6, Pro 42. Docs say replicas are created by manually raising the count in settings, which implies the default is one, but no sentence names a default. — https://docs.railway.com/deployments/scaling — "Scale horizontally by manually increasing the number of replicas for a service in the service settings." — inferred
- No sticky sessions. — same page — "For now Railway does not support sticky sessions" — stated
- Serverless (formerly App Sleeping): it is a toggle (Settings > Deploy > Serverless) applied at container creation; the cost-control page says "To enable Serverless, toggle the feature on". — https://docs.railway.com/pricing/cost-control — stated. For paid plans, off unless enabled: inferred from "toggle the feature on".
- Exception: the Free plan runs serverless. — https://docs.railway.com/pricing/free-plan — "Services on the Free plan run serverless." — stated. A Free plan "slice" would sleep after 5 to 10 minutes of no outbound traffic, losing in-memory work.
- Sleep detection: outbound traffic; private-network traffic counts and wakes. — https://docs.railway.com/deployments/serverless — "Once a service stops sending packets it is considered inactive after 5 minutes." — stated

## 9. Logs
- Retention: Free 3 days, Trial 7, Hobby 7, Pro 30, Enterprise up to 90. — https://docs.railway.com/observability/logs — "| Hobby | 7 days |" (table "Log retention") — stated
- Rate limit: 500 lines per second per replica, all plans; extra lines dropped. — https://docs.railway.com/observability/logs — "Railway enforces a logging rate limit of **500 log lines per second per replica** across all plans." — stated
- No log drain setting; forward stdout with Vector or Fluent Bit. — same page — "Railway does not have a log drain setting" — stated
- CLI: `railway logs` streams deploy logs by default; `--build`, `--http`, `--network`, `--dns`; `-n/--lines`, `--since`, `--until`, `--filter`, `--json`; fetch mode when `--lines/--since/--until` given. — https://docs.railway.com/cli/logs — "`railway logs` streams logs in real time by default, or fetches historical logs when you pass `--lines`, `--since`, or `--until`." — stated
- Filter syntax example `@httpStatus:500`. — https://docs.railway.com/observability/logs — "@path:/api/v1/users AND @httpStatus:500" — stated
- API log reading: the deployments API page (https://docs.railway.com/integrations/api/manage-deployments) is said to cover "view logs"; not read in detail.

## 10. Environments
- Each project starts with `production`; environments are isolated copies. — https://docs.railway.com/environments — "giving you isolated instances of all services in a project." — stated
- Duplicate Environment copies services, variables, config; staged changes need approval before deploy. — same page — "**Duplicate Environment** creates a copy of the selected environment, including services, variables, and configuration." — stated
- Persistent staging environment can auto-deploy from a `staging` branch. — same page — "a `staging` environment that is configured to auto-deploy from a `staging` branch" — stated
- PR environments are temporary, enabled in Project Settings > Environments, deleted on merge or close; "Focused PR Environments" deploy only services whose watch paths/root directory changed. — same page — "They are created when a Pull Request is opened on a branch and are deleted as soon as the PR is merged or closed." — stated
- Environments cannot talk to each other privately. — https://docs.railway.com/networking/private-networking/how-it-works — "Each environment has its own isolated network namespace" — stated
- Second environment versus second project for trying deploys: the docs recommend environments for iterating before production; they say nothing comparing it with a second project. A second environment shares the project's billing and, for a volume service, volume count limits ("Volumes created for the same service in another environment do not count towards this limit"). — https://docs.railway.com/environments — "Environments are generally used for isolating changes from the production environment, to iterate and test before pushing to production." — stated (comparison: not stated)
- Free plan allows 1 project, 3 services; Trial 5 services per project; Hobby up to 50 services per project. — https://docs.railway.com/pricing/free-plan — "1 project with up to 3 services" and "up to 50 services per project" — stated

## 11. Plans and pricing
- Fees: Free $0, Hobby $5, Pro $20, Enterprise custom, per month; fee counts toward usage. — https://docs.railway.com/pricing/plans — "| **Hobby** | $5 / month |" — stated
- Included usage: Hobby $5, Pro $20, resets each cycle, no carry-over. — same page — "Included resource usage is reset at the end of every billing cycle and does not accumulate over time." — stated
- Rates: RAM $10/GB/month, CPU $20/vCPU/month, egress $0.05/GB, volume $0.15/GB/month; builds free. — same page — "| **RAM** | $10 / GB / month ($0.000231 / GB / minute) |" and "| **CPU** | $20 / vCPU / month ($0.000463 / vCPU / minute) |" — stated
- Free plan: $0, $5 usage per month, no card, serverless, 1 project, 3 services, 0.5 GB RAM; services stop when $5 is used. — https://docs.railway.com/pricing/free-plan — "When the $5 runs out, your services stop until the next billing cycle or until you upgrade." — stated
- Trial: 30 days, one-time $5, 1 GB RAM, 5 services per project; services stop after 30 days or when credit is spent; "Limited Trial" (no verified GitHub account) has restricted outbound network and ports. — https://docs.railway.com/pricing/free-plan — "After 30 days pass or the $5 is spent, the trial ends and your services stop." — stated
- Hobby is not free; the $5 fee is charged even with no usage. — https://docs.railway.com/pricing/plans — "Even if you do not use the $5 in usage (CPU, Memory, egress), you always pay the $5 subscription fee." — stated
- Payment: card required for post-paid. — same page — "Railway requires the use of a post-paid card." — stated
- Hard limit and email alert, menu path: open https://railway.com/workspace/usage (Workspace Usage page), click "Set Usage Limits", then set "Custom email alert" and "Hard limit" separately for Compute Usage and Agent Usage. For a workspace other than personal, switch with the account switcher in the top left; admin required. — https://docs.railway.com/pricing/cost-control — "Once you click the <kbd>Set Usage Limits</kbd> button, you will see a modal where you can set a <kbd>Custom email alert</kbd> and a <kbd>Hard limit</kbd> separately for **Compute Usage** and **Agent Usage**." — stated
- Hard limit takes workloads offline; minimum $10; reminders at 75%, 90%, 100%; services redeploy automatically when the limit is raised. — same page — "The minimum amount you can specify as the hard limit is $10." — stated
- CLI equivalent: `railway usage limit set --target workspace --soft 75 --hard 125`. — same page — stated
- Agent usage default hard limit $5 on Hobby (cannot be removed). — same page — "unlike the Compute limit, the Agent limit cannot be removed." — stated
- Egress, private networking costs: private traffic has no egress charge. — https://docs.railway.com/networking/private-networking/how-it-works — "No egress costs: Internal traffic doesn't count toward egress billing" — stated

## 12. Workspaces
- A default workspace is created with the account; more workspaces need Pro or Enterprise. — https://docs.railway.com/projects/workspaces — "A default workspaces is made with your account, and new ones can be created via the Pro or Enterprise plans." — stated
- Workspace is how organizations are represented; roles Admin, Member, Deployer; settings under the gear icon next to the workspace name. — same page — "Workspaces are how organizations are represented within Railway." — stated
- Personal account's workspace is where projects and billing live; "railway init --workspace" picks it. — https://docs.railway.com/cli/init — "`-w, --workspace <ID|NAME>` | Workspace to create the project in" — stated
- Account switcher: the personal account usage page is the default; a workspace's page is reached via the account switcher. — https://docs.railway.com/pricing/cost-control — stated

## 13. Tokens
- Four kinds: account, workspace, project, OAuth. — https://docs.railway.com/integrations/api — "| Account token | All your resources and workspaces | Personal scripts, local development |" — stated
- Where: account and workspace tokens at https://railway.com/account/tokens ("tokens page in your account settings"). "No workspace" in the dropdown gives an account token; choosing a workspace gives a workspace token. — https://docs.railway.com/integrations/api — "If you select \"No workspace\", the token will be tied to your Railway account." — stated
- Workspace token scope. — same page — "A workspace token has access to all the workspace's resources, and cannot be used to access your personal resources or other workspaces on Railway." — stated. So yes, a token can be limited to one workspace.
- Account token scope. — same page — "The token can perform any API action you're authorized to do across all your resources and workspaces." — stated
- Project token: created on the tokens page in project settings; limited to one environment; uses header `Project-Access-Token`, not `Authorization: Bearer`. — same page — "Project tokens are scoped to a specific environment within a project and can only be used to authenticate requests to that environment." — stated. Exact dashboard menu path inside project settings: not stated beyond "the tokens page in your project settings".
- Can account/workspace tokens create and delete projects, services, variables, domains? The API pages document `projectCreate`, `projectDelete`, `serviceCreate`, `serviceDelete`, `customDomainCreate` and variable mutations. The token-type table does not list per-action permissions; workspace-token deletes depend on workspace role (Deleting projects and services is Admin-only for members). — https://docs.railway.com/integrations/api/manage-projects — "mutation projectDelete($id: String!) {" — stated (mutations exist), permission by token type: inferred
- CLI variables: `RAILWAY_API_TOKEN` for account/workspace tokens, `RAILWAY_TOKEN` for project tokens; only one at a time. — https://docs.railway.com/cli/login — "Only one may be set at a time — setting both will result in an error." — stated
- Project token limitation: `railway up`, `redeploy`, logs are allowed; account-level actions (creating environments, managing multiple projects) need RAILWAY_API_TOKEN. — https://docs.railway.com/cli/login — "Account-level operations like creating environments, managing multiple projects" — stated
- Token expiry: not stated in the docs. Token revocation (deleting a token on the tokens page): not stated in the docs. Only sessions can be revoked: https://docs.railway.com/access/accounts — "Revoking a session will immediately log that device out." — stated (sessions only)
- GraphQL auth headers: `Authorization: Bearer <token>`; project token `Project-Access-Token`. — https://docs.railway.com/integrations/api — "Project tokens use the `Project-Access-Token` header" — stated
- API rate limits: 100 requests per hour Free, 1,000 Hobby, 10,000 Pro; 10 RPS Hobby, 50 RPS Pro. — same page — "**Requests per hour**: 100 RPH for Free customers, 1000 RPH for Hobby customers" — stated

## 14. The CLI and the API
- Install without browser: any of — https://docs.railway.com/cli — "`bash <(curl -fsSL railway.com/install.sh)`" (no agent setup); `curl -fsSL agents.railway.com | sh` (installs to `~/.railway/bin` and runs `railway setup agent`); `npm i -g @railway/cli` (Node 16+); pre-built binaries at https://github.com/railwayapp/cli/releases/latest — stated
- aarch64 Linux: the docs page does not name architectures. The install script at https://railway.com/install.sh lists targets — "SUPPORTED_TARGETS=\"x86_64-unknown-linux-gnu x86_64-unknown-linux-musl i686-unknown-linux-musl aarch64-unknown-linux-musl ..." (install.sh:63-65) — stated (script, not docs). Latest release seen via GitHub API on 2026-12-03: v5.77.1.
- Auth without a browser: set `RAILWAY_API_TOKEN` (or `RAILWAY_TOKEN`); or `railway login --browserless` (pairing code). — https://docs.railway.com/cli/login — "When either variable is set, the CLI skips interactive login and authenticates automatically." — stated
- Create project: `railway init --name my-api --workspace <id> --json` (also links the directory). — https://docs.railway.com/cli/init — "Create a new Railway project and link it to the current directory." — stated
- Add services: `railway add --service my-api`, `--repo user/repo`, `--image nginx:latest`, `--variables "PORT=3000"` (repeatable). — https://docs.railway.com/cli/add — "`railway add --service api --variables \"PORT=3000\" --variables \"NODE_ENV=production\"`" — stated
- Delete a service: `railway service delete` exists ("Delete a service from an environment"). — https://docs.railway.com/cli/service — "| `delete` | `remove`, `rm` | Delete a service from an environment |" — stated
- Set variables: `railway variable set KEY=value --service slice --environment production`, `--stdin` for secrets, `--skip-deploys`. — https://docs.railway.com/cli/variable — "`--skip-deploys` | Skip triggering deploys" — stated
- Link: `railway link --project <id|name> --environment <..> --service <..> --workspace <..>`. — https://docs.railway.com/cli/link — stated
- Deploy: `railway up --service front --ci` or `--detach`. See section 6.
- Logs: `railway logs --service slice --lines 100`. See section 9.
- Domain: `railway domain` (generates `*.up.railway.app`), `railway domain example.com --port 8080 --service api` returns DNS records, `railway domain status example.com`, `railway domain certificate retry`. — https://docs.railway.com/cli/domain — "Returns the required DNS records to configure." — stated
- Delete project: `railway delete --project <id|name> --yes` (add `--2fa-code` if 2FA). — https://docs.railway.com/cli/delete — "Skip confirmation dialog" for `-y, --yes`; "This action is **permanent** and cannot be undone." — stated
- Global flags: `-s`, `-e`, `--json`, `-y`. — https://docs.railway.com/cli — stated
- Rare but useful: `railway api 'query { me { id } }'` runs raw GraphQL; `railway api schema` prints schema. — https://docs.railway.com/cli — "railway api 'query { me { id } }'   # Execute a GraphQL query" — stated
- GraphQL endpoint: `https://backboard.railway.com/graphql/v2`. — https://docs.railway.com/integrations/api — "https://backboard.railway.com/graphql/v2" — stated
- Everything the CLI does is in the API: not stated in the docs as a guarantee. The API page says "the same API that powers the Railway dashboard", and the CLI has an `api` command. — https://docs.railway.com/integrations/api — "The Railway public API is built with GraphQL and is the same API that powers the Railway dashboard." — stated (dashboard); CLI parity: inferred
- API cookbook pages cover: projects, services, deployments (deploy, rollback, logs), variables, environments, domains, volumes. — https://docs.railway.com/integrations/api — "Manage Deployments - Deploy, rollback, view logs" — stated
- Telemetry opt-out page exists: https://docs.railway.com/cli/telemetry (not read).

## 15. GitHub
- Deploy from GitHub needs a linked GitHub account. — https://docs.railway.com/quick-start — "_Railway requires a valid GitHub account to be linked. If your Railway account isn't associated with one, you will be prompted to link it._" — stated
- Autodeploy needs the Railway GitHub App to have repo access and no pending permission updates. — https://docs.railway.com/deployments/github-autodeploys — "The Railway GitHub App has access to the repository in GitHub installation settings." — stated
- Wait for CI needs updated permissions accepted at https://github.com/settings/installations. — same page — "Please make sure you have accepted the updated GitHub permissions required for this feature to work." — stated
- Organization-owned repos: who must approve and per-repo selection are not stated in the docs. Forum (help station, user and staff-adjacent answers, not official docs): an org owner installs the app on the org with access to the repo; each Railway user has their own installation; the repo must be granted explicitly ("All repositories" or selected); SSO orgs need the OAuth app authorized. — https://station.railway.com/questions/git-hub-org-connection-not-working-when-w-a80f48e8 and https://station.railway.com/questions/github-org-repositories-don-t-show-up-4e054f4d (listed in search results; page text not opened) — inferred from search summaries [forum]
- Does `railway up` avoid the GitHub app: yes for deployment, since it uploads local files and needs only a Railway token. — https://docs.railway.com/cli/up — "Upload and deploy your project from the current directory to Railway." — inferred (no page says "no GitHub app needed"). A service deployed this way has no autodeploy.
- Connecting a repo through the CLI later: `railway service source connect --repo owner/repo --branch main --service web`. — https://docs.railway.com/cli/service — stated (command listing)

## Conflicts and open questions
- Config-as-code is labelled deprecated (sunset 2027-01-01 for legacy services) while the monorepo and healthcheck pages still describe railway.json/toml. Which format an agent should write for a new service is open; read https://docs.railway.com/infrastructure-as-code first.
- The teardown page says Settings panes and variables; the Config as Code page names keys `overlapSeconds` / `drainingSeconds` (the teardown page text says `overlap-seconds` / `draining-seconds` in prose link anchors only). Use the camelCase keys shown in the JSON examples.
- Plan table says Hobby per service 48 GB RAM / 48 vCPU "including replica multiplication"; the scaling page says each replica gets the plan's full resources. The brief's earlier hunch of 8 GB per service is not in the current docs.
- Volume per-project defaults: plans page lists Pro volume 1 TB self-serve; the volumes reference lists default Pro 50 GB. Different measures (maximum versus default).
- "slice" safety: the docs promise overlap (zero downtime) and give no switch for "stop old before starting new" other than attaching a volume. Whether a tiny volume on "slice" is acceptable (downtime instead of overlap) is a design choice for the owner.
- Log retention and image retention are plan-based; Free plan runs serverless, so "slice" on Free would sleep.

## Not stated in the docs
- Whether `service.railway.internal` resolves to both old and new containers during overlap.
- Maximum for RAILWAY_DEPLOYMENT_OVERLAP_SECONDS and RAILWAY_DEPLOYMENT_DRAINING_SECONDS; when SIGTERM starts relative to overlap; whether draining counts against the healthcheck.
- Explicit statement that a failed new deployment leaves the old one serving (implied only).
- Maximum request body size.
- Explicit server-sent events support (only generic streaming/heartbeat language).
- Whether a service must bind `::` (the library-configuration page was not read).
- Explicit statement that a service with no public domain is unreachable from the internet.
- CPU architecture of containers.
- Explicit default replica count of 1 (only plan maxima and "manually increasing").
- Token expiry and token revocation steps; exact project-settings menu path for project tokens; per-action permission list by token type.
- Header carrying the real client address when Cloudflare is in front (CF-Connecting-IP not mentioned).
- Build context rules for a Dockerfile needing files from two repo folders.
- Whether every CLI action exists in the GraphQL API.
- Which GitHub role approves the Railway GitHub App for an organization (forum only).
- Official comparison of a second environment versus a second project for trial deploys.

## Not read
- https://docs.railway.com/infrastructure-as-code (fetched, only grepped for overlap/draining: no hits), library-configuration, optimize-performance, pre-deploy-command, deployments/troubleshooting/*, SIGTERM-handling guide, manage-deployments API page, Railway Metal page, github integration pages (404 on guessed URLs), forum threads (only search summaries).
