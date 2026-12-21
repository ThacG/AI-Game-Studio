# DoubleG website bridge

Optional. Leave STUDIO_BRIDGE_SECRET unset to keep the Discord-only deployment. The web server runs inside Yuki. Other workers receive neither the bridge secret nor the port through launch.py.

1. Back up the existing volume. Keep DB_PATH and the Discord IDs, tokens and role IDs. Keep one replica.
2. Set STUDIO_BRIDGE_SECRET to a new random 64-character hex value in Railway. Never use a bot token. Add a public HTTPS domain targeting PORT (8080 if unset). Redeploy.
3. Check /health for ready=true once Yuki connects to the configured server. POST /studio uses a bearer secret with authority to assert the member ID. Keep this secret exclusively in Railway and the Netlify server environment. Rotate both together if exposed.
4. Follow [DoubleG-Website](https://github.com/ThacG/DoubleG-Website#readme) to enable sign-in. Test /access and /rank, then verify those results on My pass. Run /setup_v7 to refresh Discord ticket panel text after settings changes.

The bridge re-fetches membership on every call. Role checks and settings use V7 IDs and SQLite. It never accepts a role from the browser. Votes require a published poll. Web changes are recorded in web_audit, pruned on writes after 30 days. No transcripts, evidence files or bot secrets are served. Keep the DB and backups private. If a request times out, reload before retrying. Remove the secret and redeploy to turn off the bridge without removing Discord data.

Run python -m unittest discover with requirements.txt installed. Tests use fake Discord accounts, temporary databases and a loopback port.
