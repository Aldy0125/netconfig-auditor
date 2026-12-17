# Browser tools
Create an isolated environment with `python -m venv .venv-browser`.
Install with `.venv-browser/Scripts/python -m pip install playwright==1.66.0`, then `.venv-browser/Scripts/python -m playwright install chromium`.
On Linux replace Scripts/python with bin/python.
For the agent CLI use `npm install --prefix .local-browser-tools @playwright/cli@0.1.26` and run `.local-browser-tools/node_modules/.bin/playwright-cli --version`.
The Python smoke script from the redesign branch is not on main. Prepare tests against the actual main components and API before porting that script. Tool readiness alone does not prove dashboard behavior. Keep tool folders and browser state out of Git.

Verified on Windows on 17 December 2026. Python Playwright 1.66.0 launched Chromium 160.0.8195.19 and passed a local button interaction. CLI version 0.1.26 is installed in the workspace tools directory. This verifies browser tooling readiness, not application regression coverage.
CLI 0.1.26 also opened and closed a separate headless Edge session at about:blank successfully.
