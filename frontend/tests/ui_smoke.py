"""Browser regression checks against the project's running APIs, without invented records.

Run the backend, public frontend, private frontend and optional empty-history
backend as described in docs/frontend-redesign-verification.md.
"""

import csv
import json
import os
from pathlib import Path

from playwright.sync_api import Error, expect, sync_playwright

PUBLIC = os.getenv("NCA_PUBLIC_URL", "http://127.0.0.1:5173")
PRIVATE = os.getenv("NCA_PRIVATE_URL", "http://127.0.0.1:5174")
EMPTY_API = os.getenv("NCA_EMPTY_API_URL")
CHROMIUM = os.getenv("NCA_CHROMIUM")
SCREENSHOTS = os.getenv("NCA_SCREENSHOTS")
ROUTES = {
    "infrastructure": "Infrastructure as Code",
    "automation": "Configuration Automation",
    "audit": "Validation & Audit",
    "backup": "Backup & Restoration",
    "testing": "Automated Testing",
    "version-control": "Version Control",
}
SUMMARY = "**/api/public/summary*"
EXPERIMENT = "**/api/public/experiments/normal-operation"


def screenshot(page, name):
    if SCREENSHOTS:
        directory = Path(SCREENSHOTS)
        directory.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=directory / f"{name}.png", full_page=True)


def assert_layout(page, width, height=900):
    page.set_viewport_size({"width": width, "height": height})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
        f"Page overflows at {width}px on {page.url}"
    )
    bad_targets = page.evaluate(
        """() => Array.from(document.querySelectorAll('button, a[href], select'))
          .filter(el => el.checkVisibility() && !el.classList.contains('skip-link'))
          .filter(el => {
            const r = el.getBoundingClientRect();
            return r.width < 43.9 || r.height < 43.9 ||
              getComputedStyle(el).cursor !== 'pointer';
          }).map(el => el.outerHTML)"""
    )
    assert not bad_targets, bad_targets


def contrast_checks(page):
    values = page.evaluate(
        """() => {
          const style = getComputedStyle(document.documentElement);
          return Object.fromEntries(
            ['canvas', 'surface', 'text', 'muted', 'accent', 'accent-soft', 'hover',
             'compliant', 'drift', 'invalid', 'control-border', 'track']
              .map(name => [name, style.getPropertyValue('--' + name).trim()]));
        }"""
    )

    def luminance(color):
        rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))

    def ratio(fg, bg):
        a, b = sorted((luminance(values[fg]), luminance(values[bg])))
        return (b + .05) / (a + .05)

    text_pairs = [
        (fg, bg) for fg in ("text", "muted", "accent", "compliant", "drift", "invalid")
        for bg in ("canvas", "surface")
    ] + [("accent", "accent-soft"), ("muted", "accent-soft"), ("accent", "hover"),
         ("text", "hover"), ("text", "track"), ("accent", "track")]
    nontext_pairs = [
        ("control-border", "canvas"), ("control-border", "surface"), ("accent", "surface"),
        ("accent", "canvas"), ("control-border", "track"), ("compliant", "track"),
        ("drift", "track"), ("invalid", "track"),
    ]
    for fg, bg in text_pairs:
        assert ratio(fg, bg) >= 4.5, (fg, bg, ratio(fg, bg))
    for fg, bg in nontext_pairs:
        assert ratio(fg, bg) >= 3, (fg, bg, ratio(fg, bg))
    print(f"Contrast: {len(text_pairs)} text pairs ≥ 4.5:1; {len(nontext_pairs)} non-text pairs ≥ 3:1")


def wait_evidence(page):
    expect(page.get_by_text("Audit runs with configuration drift")).to_be_visible()
    expect(page.get_by_role("heading", name="Mean TCP throughput (Mbps)")).to_be_visible()


def verify_real_evidence(page):
    summary = page.request.get(PUBLIC + "/api/public/summary").json()
    experiment = page.request.get(PUBLIC + "/api/public/experiments/normal-operation").json()
    expect(page.locator(".primary-metric .metric-value")).to_have_text(
        f"{summary['status_counts']['drift']:,}"
    )
    expect(page.locator(".primary-metric")).to_contain_text(f"{summary['total_audits']:,} recorded audit runs")
    for count in ("compliant", "drift", "invalid"):
        expect(page.locator(f".distribution-label .text-{count}")).to_have_text(
            f"{summary['status_counts'][count]:,}"
        )
    expect(page.locator(".audit-secondary dd").first).to_have_text(
        f"{summary['average_compliance_score_percent']:.2f}%"
    )
    for index, (protocol, metric) in enumerate(
        [("tcp", "throughput_mbps"), ("udp", "throughput_mbps"),
         ("udp", "jitter_ms"), ("udp", "packet_loss_percent")]
    ):
        section = page.locator(".metric-comparison").nth(index)
        for row, direction in enumerate(("forward", "reverse")):
            mean = experiment["protocols"][protocol][direction][metric]["mean"]
            formatted = f"{mean:,.3f}".rstrip("0").rstrip(".")
            expect(section.locator(".comparison-label strong").nth(row)).to_contain_text(formatted)
    expect(page.get_by_role("list", name="Declared path from host H1 through routers R1, R2, R3 to host H2").locator("li")).to_have_count(5)
    expect(page.get_by_text("Declared, not live.")).to_be_visible()
    expect(page.locator(".performance-panel .metric-scale")).to_have_count(4)
    expect(page.locator(".scenario-panel .metric-scale")).to_have_count(1)
    expect(page.get_by_text("Relative bars compare directions", exact=False)).to_be_visible()
    for direction in ("forward", "reverse"):
        udp = experiment["protocols"]["udp"][direction]
        expect(page.get_by_text(
            f"Lost / reported packets across runs: {udp['lost_packets_total']:,} / {udp['reported_packets_total']:,}"
        )).to_be_visible()
    print("Public API evidence: exact displayed summary and all eight experimental means match real responses")


def test_drawer(page):
    trigger = page.get_by_role("button", name="Open navigation menu")
    trigger.focus()
    page.keyboard.press("Enter")
    drawer = page.get_by_role("dialog")
    expect(drawer).to_be_visible()
    expect(trigger).to_have_attribute("aria-expanded", "true")
    close = drawer.get_by_role("button", name="Close navigation menu")
    expect(close).to_be_focused()
    page.keyboard.press("Tab")
    expect(drawer.get_by_role("link").first).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(close).to_be_focused()
    page.keyboard.press("Escape")
    expect(drawer).not_to_be_visible()
    expect(trigger).to_be_focused()
    trigger.click()
    close.click()
    expect(drawer).not_to_be_visible()
    trigger.click()
    page.mouse.click(page.viewport_size["width"] - 2, 80)
    expect(drawer).not_to_be_visible()


def test_public(browser):
    page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="light")
    errors = []
    private_requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
    page.on("request", lambda request: private_requests.append(request.url) if "/api/v1/" in request.url else None)
    page.goto(PUBLIC)
    wait_evidence(page)
    verify_real_evidence(page)
    expect(page.get_by_role("navigation", name="Main navigation").get_by_role("link")).to_have_count(1)
    expect(page.get_by_role("navigation", name="Overview sections").get_by_role("link")).to_have_count(4)
    expect(page.locator("h1")).to_have_count(1)
    assert page.title() == "Project Overview | NetConfig Auditor"
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
    assert page.locator(".skip-link").evaluate("el => getComputedStyle(el).outlineStyle") == "solid"
    page.keyboard.press("Enter")
    expect(page.locator("main")).to_be_focused()

    for theme in ("light", "dark"):
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        contrast_checks(page)
        for width in (1440, 1280, 1100, 1024, 900, 768, 767, 580, 390, 320):
            assert_layout(page, width)
            if width == 1024 and theme == "light":
                expect(page.get_by_role("button", name="Expand sidebar")).to_be_visible()
                expect(page.locator(".topbar-brand")).to_be_visible()
        screenshot(page, f"public-{theme}-mobile")
        test_drawer(page)
        page.get_by_role("button", name="Open navigation menu").click()
        page.get_by_role("dialog").get_by_role("link", name="Overview").click()
        expect(page.get_by_role("dialog")).not_to_be_visible()
        assert_layout(page, 1440)
        page.get_by_role("button", name="Collapse sidebar").click()
        expect(page.get_by_role("button", name="Expand sidebar")).to_have_attribute("aria-expanded", "false")
        expect(page.get_by_role("link", name="Overview")).to_have_attribute("aria-current", "page")
        page.get_by_role("link", name="Overview").focus()
        expect(page.locator(".rail-tooltip")).to_have_text("Overview")
        page.keyboard.press("Escape")
        expect(page.locator(".rail-tooltip")).not_to_be_visible()
        page.get_by_role("link", name="Overview").hover()
        expect(page.locator(".rail-tooltip")).to_be_visible()
        page.get_by_role("button", name="Expand sidebar").click()
        page.get_by_role("link", name="Overview").click()
        expect(page.get_by_role("heading", name="Project Overview")).to_be_visible()
        screenshot(page, f"public-{theme}-desktop")
        if theme == "light":
            page.get_by_role("button", name="Switch to dark mode").click()
            page.reload()
            wait_evidence(page)

    page.goto(PUBLIC + "/audit")
    expect(page.get_by_role("heading", name="Project Overview")).to_be_visible()
    assert page.url.rstrip("/") == PUBLIC.rstrip("/")
    assert not private_requests, private_requests
    assert not errors, errors
    page.close()
    print("Public: both themes, 10 widths, all controls, private route rejection, no console errors or private requests")


def test_private(browser):
    page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="dark")
    errors = []
    private_requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
    page.on("request", lambda request: private_requests.append(request.url) if "/api/v1/" in request.url else None)
    page.goto(PRIVATE)
    wait_evidence(page)
    for theme in ("dark", "light"):
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        contrast_checks(page)
        for path, title in ROUTES.items():
            assert_layout(page, 1440)
            page.get_by_role("link", name=title, exact=(path == "testing")).click()
            expect(page.get_by_role("heading", name=title, level=1)).to_be_visible()
            expect(page.locator("main")).to_be_focused()
            assert page.evaluate("scrollY") == 0
            expect(page.get_by_role("link", name=title, exact=(path == "testing"))).to_have_attribute("aria-current", "page")
            expect(page.get_by_text("Not connected to this interface", exact=True)).to_be_visible()
            expect(page.locator(".artifact-list li").first).to_be_visible()
            if path == "testing":
                expect(page.get_by_role("heading", name="Mean TCP throughput (Mbps)")).to_be_visible()
                expect(page.locator("main section").first).to_have_class("panel scenario-panel")
            elif path == "infrastructure":
                expect(page.get_by_label("Private API token")).to_be_visible()
                expect(page.get_by_text("Authenticated read-only inventory")).to_be_visible()
            elif path == "automation":
                expect(page.get_by_label("Operation", exact=True)).to_be_visible()
                expect(page.get_by_text("Local command preparation")).to_be_visible()
            elif path == "audit":
                expect(page.get_by_label("Private API token")).to_be_visible()
                expect(page.get_by_text("Authenticated audit history", exact=True)).to_be_visible()
            elif path == "backup":
                expect(page.get_by_label("Private API token")).to_be_visible()
                expect(page.get_by_text("Authenticated backup metadata", exact=True)).to_be_visible()
            elif path == "version-control":
                expect(page.get_by_text("Checkout revision and repository navigation", exact=True)).to_be_visible()
                expect(page.get_by_test_id("checkout-revision")).to_be_visible()
            for width in (1024, 768, 390, 320):
                assert_layout(page, width)
            screenshot(page, f"private-{theme}-{path}")
            page.get_by_role("link", name="Return to Overview").click()
            wait_evidence(page)

        assert_layout(page, 390)
        test_drawer(page)
        for path, title in ROUTES.items():
            page.get_by_role("button", name="Open navigation menu").click()
            drawer = page.get_by_role("dialog")
            drawer.get_by_role("link", name=title, exact=(path == "testing")).click()
            expect(drawer).not_to_be_visible()
            expect(page.get_by_role("heading", name=title, level=1)).to_be_visible()
            expect(page.locator("main")).to_be_focused()
            assert page.evaluate("scrollY") == 0
            page.get_by_role("link", name="Return to Overview").click()
            wait_evidence(page)
        assert_layout(page, 1440)
        page.get_by_role("button", name="Collapse sidebar").click()
        page.get_by_role("link", name="Infrastructure as Code", exact=False).click()
        expect(page.get_by_role("heading", name="Infrastructure as Code", level=1)).to_be_visible()
        page.get_by_role("button", name="Expand sidebar").click()
        screenshot(page, f"private-{theme}-desktop")
        page.get_by_role("link", name="Return to Overview").click()
        wait_evidence(page)
        if theme == "dark":
            page.get_by_role("button", name="Switch to light mode").click()

    assert not errors, errors
    assert not private_requests, private_requests
    page.close()
    print("Private: six routes in both themes, responsive drawer navigation, compact rail and return links; no private API requests or console errors")


def test_states(browser):
    page = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme="light")
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    held = []
    page.route(SUMMARY, lambda route: held.append(route))
    page.route(EXPERIMENT, lambda route: held.append(route))
    page.goto(PUBLIC, wait_until="domcontentloaded")
    expect(page.get_by_text("Loading audit history")).to_be_visible()
    expect(page.get_by_text("Loading experiment results")).to_be_visible()
    loading_heights = [page.locator(section).bounding_box()["height"] for section in (".audit-overview", ".performance-panel")]
    for route in held:
        route.continue_()
    page.unroute(SUMMARY)
    page.unroute(EXPERIMENT)
    wait_evidence(page)
    resolved_heights = [page.locator(section).bounding_box()["height"] for section in (".audit-overview", ".performance-panel")]
    print(f"Mobile loading panel heights: {loading_heights}; resolved: {resolved_heights}")
    assert all(abs(a - b) < 400 for a, b in zip(loading_heights, resolved_heights))
    print("Loading: both real requests held and released; both panels resolve")

    for theme in ("light", "dark"):
        if theme == "dark":
            page.get_by_role("button", name="Switch to dark mode").click()
        for pattern, message, section, other in (
            (SUMMARY, "Audit summary could not be loaded", ".audit-overview", "Network performance evidence"),
            (EXPERIMENT, "Experiment results could not be loaded", ".performance-panel", "Configuration audit history"),
        ):
            page.route(pattern, lambda route: route.abort())
            page.reload()
            expect(page.get_by_text(message)).to_be_visible()
            expect(page.get_by_role("heading", name=other)).to_be_visible()
            if pattern == SUMMARY:
                expect(page.get_by_role("heading", name="Mean TCP throughput (Mbps)")).to_be_visible()
            else:
                expect(page.get_by_text("Audit runs with configuration drift")).to_be_visible()
            assert_layout(page, 390)
            page.unroute(pattern)
            page.locator(section).get_by_role("button", name="Retry").click()
            wait_evidence(page)
            expect(page.locator(section)).to_be_focused()
        if EMPTY_API:
            page.route(SUMMARY, lambda route: route.fulfill(
                response=route.fetch(url=EMPTY_API + "/api/public/summary")
            ))
            page.reload()
            expect(page.get_by_text("No audit reports recorded")).to_be_visible()
            expect(page.get_by_role("heading", name="Mean TCP throughput (Mbps)")).to_be_visible()
            screenshot(page, f"empty-{theme}")
            page.unroute(SUMMARY)
            page.locator(".audit-overview").get_by_role("button", name="Retry").click()
            wait_evidence(page)
        page.add_style_tag(content="html { font-size: 32px !important; }")
        assert_layout(page, 390)
        page.reload()
        wait_evidence(page)

    assert not page_errors, page_errors
    page.close()
    print("Loading, isolated API aborts, retry, real empty history (if configured), 200% text size in both themes")


def test_invalid_responses(browser):
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    incomplete = page.request.get(PUBLIC + "/api/public/experiments/normal-operation").json()
    del incomplete["protocols"]["udp"]["forward"]["jitter_ms"]
    cases = [
        (SUMMARY, "<html>Not JSON</html>", "text/html", ".audit-overview"),
        (SUMMARY, "{}", "application/json", ".audit-overview"),
        (EXPERIMENT, "{}", "application/json", ".performance-panel"),
        (EXPERIMENT, json.dumps(incomplete), "application/json", ".performance-panel"),
    ]
    for pattern, body, content_type, section in cases:
        page.route(pattern, lambda route: route.fulfill(status=200, body=body, content_type=content_type))
        page.goto(PUBLIC, wait_until="domcontentloaded")
        expect(page.locator(section).get_by_role("alert")).to_be_visible()
        page.unroute(pattern)
        page.locator(section).get_by_role("button", name="Retry").click()
        wait_evidence(page)

    # Hold the real response until the public client aborts after ten seconds.
    held = []
    page.route(SUMMARY, lambda route: held.append(route))
    page.goto(PUBLIC, wait_until="domcontentloaded")
    expect(page.get_by_text("Loading audit history")).to_be_visible()
    expect(page.locator(".audit-overview").get_by_role("alert")).to_be_visible(timeout=13000)
    expect(page.get_by_role("heading", name="Mean TCP throughput (Mbps)")).to_be_visible()
    for route in held:
        try:
            route.abort()
        except Error:
            # The client timeout may already have canceled the intercepted request.
            pass
    page.unroute(SUMMARY)
    page.locator(".audit-overview").get_by_role("button", name="Retry").click()
    wait_evidence(page)
    assert not errors, errors
    page.close()
    print("Invalid HTTP-200 HTML/JSON, incomplete response and ten-second timeout: isolated errors, retry succeeds")


def test_accessibility_modes(browser):
    page = browser.new_page(viewport={"width": 1024, "height": 768}, has_touch=True, is_mobile=True)
    page.goto(PRIVATE)
    wait_evidence(page)
    expect(page.get_by_role("button", name="Open navigation menu")).to_be_visible()
    page.get_by_role("button", name="Open navigation menu").tap()
    expect(page.get_by_role("dialog").get_by_role("link", name="Infrastructure as Code", exact=False)).to_be_visible()
    page.close()

    page = browser.new_page(viewport={"width": 1280, "height": 900}, forced_colors="active")
    page.goto(PUBLIC)
    wait_evidence(page)
    colors = page.locator(".bar-track").first.evaluate(
        "el => [getComputedStyle(el).backgroundColor, getComputedStyle(el.firstElementChild).backgroundColor]"
    )
    assert colors[0] != colors[1], colors
    screenshot(page, "forced-colors")
    page.close()
    print("Touch navigation and forced-colors track/fill contrast verified")


def test_authenticated_inventory(browser):
    token = os.getenv("NCA_INVENTORY_TEST_TOKEN")
    if not token:
        raise AssertionError("NCA_INVENTORY_TEST_TOKEN must be supplied for isolated authentication tests")
    page = browser.new_page(viewport={"width": 390, "height": 900})
    requests = []
    page.on("request", lambda r: requests.append(r.method) if "/api/v1/devices" in r.url else None)
    page.goto(PRIVATE + "/infrastructure")
    field = page.get_by_label("Private API token")
    expect(field).to_be_visible()
    assert not requests
    field.fill("invalid-test-token")
    page.get_by_role("button", name="Load inventory").click()
    expect(page.get_by_role("alert")).to_contain_text("Authentication failed")
    expect(field).to_have_value("")
    field.fill(token)
    page.get_by_role("button", name="Load inventory").click()
    data = page.request.get(PRIVATE + "/api/v1/devices", headers={"Authorization": "Bearer " + token})
    assert data.ok
    inventory = data.json()
    expect(page.locator(".inventory-panel").get_by_role("status")).to_have_text(f"{inventory['total']} declared devices")
    for device in inventory["items"]:
        page.get_by_label("Select device").select_option(device["name"])
        metadata = page.locator(".inventory-metadata")
        expect(metadata).to_contain_text(device["management_ip"])
        expect(metadata).to_contain_text(device["router_id"] or "Not declared")
        expect(metadata).to_contain_text("Unknown (not measured)")
        for iface in device["interfaces"]:
            expect(page.locator(".inventory-rows").first).to_contain_text(iface["name"])
            expect(page.locator(".inventory-rows").first).to_contain_text(iface["ipv4_address"] or "Not declared")
        for network in device["ospf"]["networks"]:
            expect(page.locator(".inventory-rows").last).to_contain_text(network["prefix"])
    for theme in ("light", "dark"):
        for width in (1440, 768, 390, 320):
            assert_layout(page, width)
        screenshot(page, "inventory-" + theme)
        if theme == "light":
            page.get_by_role("button", name="Switch to dark mode").click()
    assert page.evaluate("token => !JSON.stringify(localStorage).includes(token) && !JSON.stringify(sessionStorage).includes(token)", token)
    page.get_by_role("button", name="Clear inventory").click()
    expect(field).to_be_visible()
    expect(page.locator(".inventory-metadata")).to_have_count(0)
    page.route("**/api/v1/devices", lambda route: route.fulfill(status=200, content_type="application/json", body="{}"))
    field.fill(token)
    page.get_by_role("button", name="Load inventory").click()
    expect(page.get_by_role("alert")).to_contain_text("Inventory unavailable")
    page.unroute("**/api/v1/devices")
    field.fill(token)
    page.get_by_role("button", name="Load inventory").click()
    expect(page.get_by_label("Select device")).to_be_visible()
    page.get_by_role("link", name="Return to Overview").click()
    page.get_by_role("button", name="Open navigation menu").click()
    page.get_by_role("dialog").get_by_role("link", name="Infrastructure as Code").click()
    expect(field).to_be_visible()
    expect(page.locator(".inventory-metadata")).to_have_count(0)
    assert requests and all(method == "GET" for method in requests), requests
    page.close()
    print("Private inventory: real API authentication, manifest detail, invalid response, clear/navigation, two themes and four widths; GET only")


def test_automation_plan(browser):
    page = browser.new_page(viewport={"width": 390, "height": 900}, color_scheme="light", accept_downloads=True)
    requests = []
    page.on("request", lambda r: requests.append(r.url) if "/api/" in r.url else None)
    page.goto(PRIVATE + "/automation")
    base = "ansible-playbook -i ansible/inventory/three-node.yml ansible/playbooks/configure_three_node.yml"
    operations = {"targets": "--list-hosts", "audit": "--check", "preview": "-e nca_mode=apply --check"}
    selector = page.get_by_label("Operation", exact=True)
    for value, args in operations.items():
        selector.select_option(value)
        expect(page.get_by_label("Prepared command")).to_have_value(base + " " + args)
        with page.expect_download() as info:
            page.get_by_role("button", name="Download command plan (.txt)").click()
        download = info.value
        assert download.suggested_filename == "netconfig-ansible-" + value + ".txt"
        content = Path(download.path()).read_text(encoding="utf-8")
        assert base + " " + args in content.splitlines()
        assert "Prepared command only; not executed." in content
    for theme in ("light", "dark"):
        for width in (1440, 768, 390, 320):
            assert_layout(page, width)
        screenshot(page, "automation-plan-" + theme)
        if theme == "light":
            page.get_by_role("button", name="Switch to dark mode").click()
    assert not requests, requests
    page.close()
    print("Automation plan: three allowlisted read-only command options, actual text downloads, no API requests, responsive themes")


def test_audit_browser(browser):
    token = os.environ["NCA_INVENTORY_TEST_TOKEN"]
    page = browser.new_page(viewport={"width": 390, "height": 900}, color_scheme="light")
    requests = []
    page.on("request", lambda r: requests.append(r.method) if "/api/v1/audits" in r.url else None)
    page.goto(PRIVATE + "/audit")
    field = page.get_by_label("Private API token")
    assert not requests
    field.fill("invalid-test-token")
    page.get_by_role("button", name="Load audit history").click()
    expect(page.get_by_role("alert")).to_contain_text("Authentication failed")
    field.fill(token)
    page.get_by_role("button", name="Load audit history").click()
    headers = {"Authorization": "Bearer " + token}
    response = page.request.get(PRIVATE + "/api/v1/audits?limit=10&offset=0", headers=headers)
    assert response.ok
    data = response.json()
    expect(page.locator(".inventory-toolbar").get_by_role("status")).to_have_text(f"{data['total']} matching audit runs")
    expect(page.locator(".audit-record")).to_have_count(len(data["items"]))
    assert data["items"], "CI needs recorded audit evidence"
    for index, item in enumerate(data["items"]):
        card = page.locator(".audit-record").nth(index)
        expect(card).to_contain_text(item["device"])
        expect(card).to_contain_text(item["run_id"])
        expect(card).to_contain_text(f"{item['compliance_score_percent']:.2f}%")
    if data["total"] > 10:
        page.get_by_role("button", name="Next page").click()
        next_data = page.request.get(PRIVATE + "/api/v1/audits?limit=10&offset=10", headers=headers).json()
        expect(page.locator(".audit-record")).to_have_count(len(next_data["items"]))
        expect(page.locator(".audit-pagination")).to_contain_text("11–")
        page.get_by_role("button", name="Previous page").click()
        expect(page.locator(".audit-record")).to_have_count(len(data["items"]))
    page.get_by_label("Audit status").select_option("drift")
    page.get_by_role("button", name="Apply filters").click()
    filtered = page.request.get(PRIVATE + "/api/v1/audits?limit=10&offset=0&status=drift", headers=headers).json()
    expect(page.locator(".inventory-toolbar").get_by_role("status")).to_have_text(f"{filtered['total']} matching audit runs")
    assert filtered["items"], "CI needs a recorded drift report"
    item = filtered["items"][0]
    page.locator(".audit-record").first.get_by_role("button").click()
    expect(page.get_by_role("heading", name="Recorded configuration differences")).to_be_visible()
    from urllib.parse import quote
    detail = page.request.get(PRIVATE + "/api/v1/audits/" + quote(item["device"], safe="") + "/" + quote(item["run_id"], safe=""), headers=headers).json()
    expect(page.locator(".audit-change")).to_have_count(len(detail["changes"]))
    # Never upload authenticated audit screenshots or print command values.
    for index, change in enumerate(detail["changes"]):
        actual = page.locator(".audit-change").nth(index).locator("pre").last.text_content()
        assert actual == change["command"], "Recorded command differs from authenticated response"
    for theme in ("light", "dark"):
        for width in (1440, 768, 390, 320):
            assert_layout(page, width)
        if theme == "light":
            page.get_by_role("button", name="Switch to dark mode").click()
    assert page.evaluate("token => !JSON.stringify(localStorage).includes(token) && !JSON.stringify(sessionStorage).includes(token)", token)
    page.get_by_role("button", name="Lock audit history").click()
    expect(field).to_be_visible()
    expect(page.locator(".audit-record")).to_have_count(0)
    expect(page.locator(".audit-change")).to_have_count(0)
    page.route("**/api/v1/audits?*", lambda route: route.fulfill(status=200, content_type="application/json", body="{}"))
    field.fill(token)
    page.get_by_role("button", name="Load audit history").click()
    expect(page.get_by_role("alert")).to_contain_text("Audit evidence unavailable")
    page.unroute("**/api/v1/audits?*")
    field.fill(token)
    page.get_by_role("button", name="Load audit history").click()
    expect(page.locator(".audit-record").first).to_be_visible()
    page.get_by_role("link", name="Return to Overview").click()
    page.get_by_role("button", name="Open navigation menu").click()
    page.get_by_role("dialog").get_by_role("link", name="Validation & Audit").click()
    expect(field).to_be_visible()
    assert requests and all(method == "GET" for method in requests)
    page.close()
    print("Audit browser: actual authenticated history, status filter, detail differences, pagination when available, lock/exit, malformed response, responsive themes; GET only")


def test_backup_browser(browser):
    token = os.environ["NCA_INVENTORY_TEST_TOKEN"]
    page = browser.new_page(viewport={"width": 390, "height": 900}, color_scheme="light")
    methods = []
    page.on("request", lambda r: methods.append(r.method) if "/api/v1/backups" in r.url else None)
    page.goto(PRIVATE + "/backup")
    field = page.get_by_label("Private API token")
    assert not methods
    field.fill("invalid-test-token")
    page.get_by_role("button", name="Load backups").click()
    expect(page.get_by_role("alert")).to_contain_text("Authentication failed")
    field.fill(token)
    page.get_by_role("button", name="Load backups").click()
    response = page.request.get(PRIVATE + "/api/v1/backups?limit=10&offset=0", headers={"Authorization": "Bearer " + token})
    assert response.ok
    data = response.json()
    expect(page.locator(".inventory-toolbar").get_by_role("status")).to_have_text(f"{data['total']} matching backup records")
    assert {item["integrity_status"] for item in data["items"]} == {"verified", "failed"}, "CI backup fixtures missing"
    expect(page.locator(".backup-record")).to_have_count(len(data["items"]))
    for i, item in enumerate(data["items"]):
        card = page.locator(".backup-record").nth(i)
        assert item["backup_id"] in card.text_content()
        expect(card).to_contain_text("Integrity verified" if item["integrity_status"] == "verified" else "Integrity check failed")
        if item["verified_files"] is not None:
            expect(card).to_contain_text(f"{item['verified_files']} / {item['file_count']}")
    page.get_by_label("Device (exact name)").fill("NO-SUCH-CI-DEVICE")
    page.get_by_role("button", name="Apply device filter").click()
    expect(page.get_by_text("No backup records match", exact=False)).to_be_visible()
    page.get_by_label("Device (exact name)").fill("")
    page.get_by_role("button", name="Apply device filter").click()
    expect(page.locator(".backup-record")).to_have_count(len(data["items"]))
    for theme in ("light", "dark"):
        for width in (1440, 768, 390, 320):
            assert_layout(page, width)
        if theme == "light":
            page.get_by_role("button", name="Switch to dark mode").click()
    assert page.evaluate("token => !JSON.stringify(localStorage).includes(token) && !JSON.stringify(sessionStorage).includes(token)", token)
    page.get_by_role("button", name="Lock backups").click()
    expect(field).to_be_visible()
    expect(page.locator(".backup-record")).to_have_count(0)
    assert methods and all(method == "GET" for method in methods)
    page.close()
    print("Backup browser: real API against isolated test fixtures, verified/failed metadata, empty filter, lock, responsive themes; GET only")


def test_release_navigation(browser):
    import subprocess
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(PRIVATE + "/version-control")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    expect(page.get_by_test_id("checkout-revision")).to_have_text(revision)
    for label, suffix in (("Repository", ""), ("Main branch commits", "/commits/main/"), ("Branches", "/branches"), ("Pull requests", "/pulls"), ("Workflow runs", "/actions")):
        expect(page.get_by_role("link", name=label + " (opens in new tab)")).to_have_attribute("href", "https://github.com/Aldy0125/netconfig-auditor" + suffix)
    page.goto(PRIVATE + "/testing")
    index = page.get_by_role("region", name="Experiment evidence index")
    expect(index.get_by_role("link")).to_have_count(4)
    for link in index.get_by_role("link").all():
        path = link.get_attribute("href").split("/70962ffa1dc33614d2f2587da5a13eae08d8b31d/")[1]
        assert (Path(__file__).resolve().parents[2] / path).is_file()
    expect(index.get_by_text("Outstanding experiment:", exact=True)).to_be_visible()
    for width in (1440, 390, 320):
        assert_layout(page, width)
    page.close()
    print("Version control: actual checkout SHA and GitHub destinations; testing: four real report paths and explicit missing experiment")


def test_section_index(browser):
    for width in (1440, 390, 320):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.goto(PUBLIC)
        nav = page.get_by_role("navigation", name="Overview sections")
        for label, target in (("Audit history", "audit-history"), ("Network topology", "network-topology"),
                              ("Controlled experiments", "controlled-experiments"), ("Baseline experiment", "baseline-experiment")):
            link = nav.get_by_role("link", name=label)
            link.focus()
            page.keyboard.press("Enter")
            expect(page.locator("#" + target)).to_be_visible()
            assert page.url.endswith("#" + target)
            expect(page.locator("#" + target)).to_be_focused()
        assert_layout(page, width)
        page.close()
    print("Overview section index: all four real destinations and keyboard focus at desktop and mobile widths")


def test_scenario_comparison(browser):
    root = Path(__file__).resolve().parents[2]
    source = root / "reports/experiments/three-scenarios/20261215/summary.csv"
    metrics = {
        "TCP throughput (Mbps)": ("tcp_mbps", "Mbps"),
        "Round-trip latency (ms)": ("rtt_ms", "ms"),
        "UDP throughput (Mbps)": ("udp_mbps", "Mbps"),
        "UDP jitter (ms)": ("udp_jitter_ms", "ms"),
        "UDP packet loss (%)": ("udp_loss_pct", "%"),
        "ICMP packet loss (%)": ("ping_loss_pct", "%"),
    }
    with source.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    expected = {(r["scenario"], r["direction"], r["metric"]): r for r in rows}
    def fmt(value):
        return f"{float(value):,.3f}"
    for url in (PUBLIC, PRIVATE + "/testing"):
        page = browser.new_page(viewport={"width": 390, "height": 900}, color_scheme="light")
        page.goto(url)
        section = page.get_by_role("region", name="Controlled network experiments")
        expect(section.get_by_text("80.6%")).to_be_visible()
        selector = section.get_by_label("Compare metric")
        for label, (key, unit) in metrics.items():
            selector.select_option(label=label)
            expect(selector).to_have_value(str(list(metrics).index(label)))
            for index, scenario in enumerate(("normal", "high", "fault")):
                group = section.locator(".scenario-row").nth(index)
                for j, direction in enumerate(("forward", "reverse")):
                    row = expected[scenario, direction, key]
                    item = group.locator(".scenario-direction").nth(j)
                    expect(item.locator(".comparison-label strong")).to_have_text(f"{fmt(row['mean'])} {unit}")
                    expect(item.locator(".comparison-stats")).to_have_text(
                        f"SD {fmt(row['sample_sd'])} · Min {fmt(row['minimum'])} · Max {fmt(row['maximum'])}"
                    )
        for index, key in enumerate(("detection_s", "ansible_s", "recovery_s")):
            row = expected["fault", "both", key]
            expect(section.locator(".scenario-recovery dd").nth(index)).to_contain_text(f"{fmt(row['mean'])} s")
        selector.focus()
        page.keyboard.press("Home")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        expect(selector).to_have_value("1")
        for theme in ("light", "dark"):
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            for width in (1440, 768, 390, 320):
                assert_layout(page, width)
            screenshot(page, "scenario-" + theme + "-" + ("private" if url != PUBLIC else "public"))
            if theme == "light":
                page.get_by_role("button", name="Switch to dark mode").click()
        page.close()
    print("Controlled evidence: all six metrics, directional statistics, recovery timing, keyboard selection and both themes checked against source CSV")


def test_loading_reservation(browser):
    for width in (1440, 390):
        page = browser.new_page(viewport={"width": width, "height": 900})
        held = []
        page.route(SUMMARY, lambda route: held.append(route))
        page.route(EXPERIMENT, lambda route: held.append(route))
        page.goto(PUBLIC, wait_until="domcontentloaded")
        expect(page.get_by_text("Loading audit history")).to_be_visible()
        expect(page.get_by_text("Loading experiment results")).to_be_visible()
        panels = [page.locator(selector) for selector in (".audit-overview", ".performance-panel")]
        loading = [panel.bounding_box()["height"] for panel in panels]
        for route in held:
            route.continue_()
        wait_evidence(page)
        resolved = [panel.bounding_box()["height"] for panel in panels]
        print(f"Reservation at {width}px: loading {loading}; resolved {resolved}")
        assert all(abs(a - b) <= 160 for a, b in zip(loading, resolved))
        page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=CHROMIUM or None, headless=True,
        )
        try:
            test_public(browser)
            test_private(browser)
            test_states(browser)
            test_invalid_responses(browser)
            test_accessibility_modes(browser)
            test_loading_reservation(browser)
            test_scenario_comparison(browser)
            test_section_index(browser)
            test_authenticated_inventory(browser)
            test_automation_plan(browser)
            test_audit_browser(browser)
            test_backup_browser(browser)
            test_release_navigation(browser)
        finally:
            browser.close()
