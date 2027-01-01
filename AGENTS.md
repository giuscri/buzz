# Buzz releases
Commit on main and push origin main. From a clean checkout publish with
`source /tmp/buzzenv && PAGES_PROJECT="$PAGES_PROJECT" /tmp/gymenv/bin/python release.py`.
Do not use the old /tmp deploy scripts. Verify live /version.json build equals HEAD and release matches the HTML data-build.
Each publish triggers a fresh release ID. Only pass `--shutdown` on explicit request to close Buzz; normal publish reopens it. Do not reopen an intentionally closed app without approval.
