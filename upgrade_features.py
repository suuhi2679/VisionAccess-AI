import json
"""
VisionAccess AI - integrated upgrade features.

All findings are preliminary indicators. This module does not certify WCAG
conformance and does not modify a live website.
"""

import ipaddress
import socket
from urllib.parse import urlparse
from io import BytesIO

import streamlit as st
import pandas as pd
import numpy as np
from PIL import Image, ImageChops, ImageEnhance
from playwright.sync_api import sync_playwright
from chatbot_agent import ask_accessibility_assistant
from audit_database import save_website_scan, get_website_scan_history


def _validate_public_url(url):
    """Allow only HTTP(S) URLs resolving exclusively to public IP addresses."""
    try:
        parsed = urlparse((url or "").strip())
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False, "Enter a complete http:// or https:// URL."
        if parsed.username or parsed.password:
            return False, "URLs containing embedded credentials are not accepted."
        host = parsed.hostname.rstrip(".").lower()
        if host in {"localhost", "localhost.localdomain"}:
            return False, "Localhost and private network addresses are not allowed."
        records = socket.getaddrinfo(
            host, parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM
        )
        ips = {ipaddress.ip_address(item[4][0]) for item in records}
        if not ips or any(not ip.is_global for ip in ips):
            return False, "The URL resolves to a non-public or restricted network address."
        return True, ""
    except Exception:
        return False, "The URL could not be validated. Check the address and try again."



def _page_accessibility_snapshot(page):
    """Run the project's basic structural checks on the currently loaded page."""
    return page.evaluate("""() => {
        const issues = [];
        const add = (type, severity, details) =>
            issues.push({Type:type, Severity:severity, Details:details});

        if (!(document.title || "").trim())
            add("Missing page title", "High", "No document title was detected.");
        if (!(document.documentElement.lang || "").trim())
            add("Missing page language", "Moderate", "The root HTML element has no lang value.");

        document.querySelectorAll("img").forEach((el, i) => {
            if (!el.hasAttribute("alt"))
                add("Image missing alt attribute", "Moderate",
                    `Image ${i+1} has no alt attribute; verify whether it is informative or decorative.`);
        });
        document.querySelectorAll("a").forEach((el, i) => {
            const name = (el.innerText || el.getAttribute("aria-label") ||
                el.getAttribute("title") || "").trim();
            if (!name)
                add("Link may lack accessible name", "High",
                    `Link ${i+1} has no detectable accessible name.`);
        });
        document.querySelectorAll("button").forEach((el, i) => {
            const name = (el.innerText || el.getAttribute("aria-label") ||
                el.getAttribute("title") || "").trim();
            if (!name)
                add("Button may lack accessible name", "High",
                    `Button ${i+1} has no detectable accessible name.`);
        });
        document.querySelectorAll("input:not([type='hidden']), select, textarea").forEach((el, i) => {
            const labelled = !!(el.labels && el.labels.length) ||
                el.hasAttribute("aria-label") || el.hasAttribute("aria-labelledby");
            if (!labelled)
                add("Form control may lack label", "High",
                    `Form control ${i+1} has no detectable label association.`);
        });
        if (!document.querySelector("h1"))
            add("No H1 heading detected", "Moderate", "No level-one heading was found.");

        const links = Array.from(document.querySelectorAll("a[href]"))
            .map(a => a.href).filter(Boolean);
        return {
            title: document.title || "(no title)",
            language: document.documentElement.lang || "(not declared)",
            final_url: location.href,
            heading_count: document.querySelectorAll("h1,h2,h3,h4,h5,h6").length,
            image_count: document.images.length,
            link_count: document.links.length,
            button_count: document.querySelectorAll("button").length,
            issues,
            links
        };
    }""")


def _run_axe_scan(page):
    """Run axe-core in the page; return a clear unavailable state if CDN access fails."""
    try:
        # Pinned public axe-core release. The scanner never submits forms or activates controls.
        page.add_script_tag(
            url="https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.3/axe.min.js"
        )
        raw = page.evaluate("""async () => {
            const result = await window.axe.run(document, {
                runOnly: {
                    type: "tag",
                    values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa",
                             "wcag22aa", "best-practice"]
                }
            });
            return result.violations.map(v => ({
                rule_id: v.id,
                impact: v.impact || "unknown",
                help: v.help,
                help_url: v.helpUrl,
                wcag_tags: (v.tags || []).filter(t => t.startsWith("wcag")),
                nodes: v.nodes.map(n => ({
                    target: (n.target || []).join(", "),
                    summary: n.failureSummary || "",
                    html: n.html || ""
                }))
            }));
        }""")
        return {"available": True, "violations": raw}
    except Exception as exc:
        return {"available": False, "error": str(exc), "violations": []}


def _run_keyboard_check(page, max_tabs=18):
    """Perform a limited Tab-key traversal and record visible focus indicators."""
    try:
        page.evaluate("() => { if (document.activeElement) document.activeElement.blur(); }")
        steps = []
        seen = set()
        for _ in range(max_tabs):
            page.keyboard.press("Tab")
            item = page.evaluate("""() => {
                const el = document.activeElement;
                if (!el || el === document.body || el === document.documentElement)
                    return null;
                const style = getComputedStyle(el);
                const rect = el.getBoundingClientRect();
                const visible = !!(rect.width && rect.height) &&
                    style.visibility !== "hidden" && style.display !== "none";
                const name = (el.innerText || el.getAttribute("aria-label") ||
                    el.getAttribute("title") || el.getAttribute("name") || "").trim();
                const outline = style.outlineStyle !== "none" &&
                    parseFloat(style.outlineWidth || "0") > 0;
                const shadow = style.boxShadow && style.boxShadow !== "none";
                return {
                    tag: el.tagName.toLowerCase(),
                    role: el.getAttribute("role") || "",
                    name: name.slice(0, 120),
                    target: el.id ? "#" + el.id :
                        el.tagName.toLowerCase() + (el.className && typeof el.className === "string"
                            ? "." + el.className.trim().split(/\\s+/).slice(0,2).join(".") : ""),
                    visible,
                    detectable_focus_style: !!(outline || shadow),
                    tab_index: el.tabIndex
                };
            }""")
            if item:
                key = (item["target"], item["name"])
                if key not in seen:
                    seen.add(key)
                    steps.append(item)
        return {"available": True, "steps": steps,
                "note": "Limited Tab-key sampling only; this does not prove complete keyboard accessibility."}
    except Exception as exc:
        return {"available": False, "steps": [], "error": str(exc)}


def scan_public_website(url, max_pages=5, run_axe=True, run_keyboard=True):
    """
    Scan a bounded number of same-origin public pages.
    Findings are automated indicators, not a WCAG conformance decision.
    """
    valid, message = _validate_public_url(url)
    if not valid:
        return {"success": False, "error": message}

    try:
        max_pages = max(1, min(int(max_pages), 10))
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                ignore_https_errors=False,
                java_script_enabled=True,
                service_workers="block"
            )
            page = context.new_page()
            page.set_default_navigation_timeout(20000)
            page.set_default_timeout(8000)

            def route_guard(route):
                safe, _ = _validate_public_url(route.request.url)
                if safe:
                    route.continue_()
                else:
                    route.abort()
            page.route("**/*", route_guard)

            first_response = page.goto(url, wait_until="domcontentloaded")
            if first_response is None:
                context.close()
                browser.close()
                return {"success": False, "error": "The page did not return a response."}

            origin = urlparse(page.url)
            if not _validate_public_url(page.url)[0]:
                context.close()
                browser.close()
                return {"success": False, "error": "Navigation ended at a restricted address."}

            queue = [page.url]
            visited = set()
            pages = []
            axe_available = bool(run_axe)
            while queue and len(pages) < max_pages:
                target = queue.pop(0)
                parsed_target = urlparse(target)
                if (parsed_target.scheme, parsed_target.netloc) != (origin.scheme, origin.netloc):
                    continue
                if target in visited:
                    continue
                visited.add(target)

                try:
                    response = page.goto(target, wait_until="domcontentloaded", timeout=20000)
                    if response is None or not _validate_public_url(page.url)[0]:
                        continue
                    snapshot = _page_accessibility_snapshot(page)
                    page_result = {
                        "url": page.url,
                        "status_code": response.status,
                        "title": snapshot["title"],
                        "language": snapshot["language"],
                        "heading_count": snapshot["heading_count"],
                        "image_count": snapshot["image_count"],
                        "link_count": snapshot["link_count"],
                        "button_count": snapshot["button_count"],
                        "issues": snapshot["issues"],
                        "axe": {"available": False, "violations": []},
                        "keyboard": {"available": False, "steps": []}
                    }

                    if run_axe:
                        page_result["axe"] = _run_axe_scan(page)
                        axe_available = axe_available and page_result["axe"]["available"]
                    if run_keyboard and len(pages) == 0:
                        page_result["keyboard"] = _run_keyboard_check(page)

                    pages.append(page_result)
                    for href in snapshot["links"]:
                        parsed = urlparse(href)
                        candidate = parsed._replace(fragment="").geturl()
                        if (parsed.scheme, parsed.netloc) == (origin.scheme, origin.netloc):
                            if candidate not in visited and candidate not in queue:
                                queue.append(candidate)
                except Exception:
                    # One unavailable page should not cancel the rest of a bounded crawl.
                    continue

            context.close()
            browser.close()

        if not pages:
            return {"success": False, "error": "No pages could be scanned successfully."}

        total_basic = sum(len(item["issues"]) for item in pages)
        total_axe = sum(len(item["axe"].get("violations", [])) for item in pages)
        return {
            "success": True,
            "status_code": first_response.status,
            "data": {
                "pages": pages,
                "page_count": len(pages),
                "basic_issue_count": total_basic,
                "axe_violation_count": total_axe,
                "axe_available": axe_available if run_axe else False,
                "keyboard_checked": bool(run_keyboard),
                "start_url": url
            }
        }
    except Exception as exc:
        return {"success": False, "error": f"Scan failed: {exc}"}

def _hex_to_rgb(value):
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError("Use a 3- or 6-digit hexadecimal colour.")
    return tuple(int(value[i:i+2], 16) for i in (0, 2, 4))


def _luminance(rgb):
    channels = []
    for channel in rgb:
        c = channel / 255
        channels.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(foreground, background):
    l1, l2 = sorted((_luminance(_hex_to_rgb(foreground)), _luminance(_hex_to_rgb(background))), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def _contrast_suggestions(foreground, background, target=4.5):
    """Return black/white text alternatives and retain the strongest passing option."""
    candidates = ["#000000", "#FFFFFF"]
    scored = [(c, contrast_ratio(c, background)) for c in candidates]
    passing = [(c, ratio) for c, ratio in scored if ratio >= target]
    return sorted(passing or scored, key=lambda x: x[1], reverse=True)



def render_website_audit():
    st.header("🌐 Website Accessibility Scanner")
    st.write(
        "Scan a public website across a small number of same-site pages. "
        "Includes structural checks, axe-core rules and a limited keyboard focus sample."
    )
    url = st.text_input(
        "Public website URL", placeholder="https://example.com",
        key="website_scan_url"
    )
    c1, c2, c3 = st.columns(3)
    page_limit = c1.selectbox("Maximum pages", [1, 3, 5, 10], index=2, key="website_page_limit")
    use_axe = c2.checkbox("Run axe-core WCAG rules", value=True, key="website_use_axe")
    use_keyboard = c3.checkbox("Sample keyboard navigation", value=True, key="website_use_keyboard")

    if st.button("Scan Website", type="primary", key="run_public_scan"):
        with st.spinner("Scanning same-site pages and running selected checks..."):
            result = scan_public_website(
                url, max_pages=page_limit,
                run_axe=use_axe, run_keyboard=use_keyboard
            )
        st.session_state["website_scan_result"] = result
        if result.get("success"):
            try:
                scan_id = save_website_scan(result["data"])
                st.session_state["website_last_saved_scan_id"] = scan_id
                st.success("Website scan saved to local scan history.")
            except Exception as exc:
                st.warning(f"Scan completed, but its history could not be saved: {exc}")

    result = st.session_state.get("website_scan_result")
    if not result:
        st.info("Enter a public webpage URL and select Scan Website.")
        return
    if not result.get("success"):
        st.error(result.get("error", "The scan could not be completed."))
        return

    data = result["data"]
    pages = data["pages"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Pages scanned", data["page_count"])
    m2.metric("Structural indicators", data["basic_issue_count"])
    m3.metric("axe-core rule violations", data["axe_violation_count"])

    if use_axe and not data.get("axe_available"):
        st.warning(
            "axe-core could not be loaded on at least one scanned page. "
            "Check outbound CDN access and retry. Structural checks remain available."
        )

    basic_rows, axe_rows, keyboard_rows = [], [], []
    for page_data in pages:
        st.subheader(page_data["title"])
        st.caption(f'{page_data["url"]} · HTTP {page_data["status_code"]}')
        a, b, c, d = st.columns(4)
        a.metric("Headings", page_data["heading_count"])
        b.metric("Images", page_data["image_count"])
        c.metric("Links", page_data["link_count"])
        d.metric("Buttons", page_data["button_count"])

        for issue in page_data["issues"]:
            basic_rows.append({
                "Page": page_data["url"],
                "Type": issue.get("Type", ""),
                "Severity": issue.get("Severity", ""),
                "Details": issue.get("Details", "")
            })

        axe_data = page_data.get("axe", {})
        if axe_data.get("available"):
            with st.expander(f"axe-core findings — {len(axe_data.get('violations', []))} rules"):
                if not axe_data.get("violations"):
                    st.success("No axe-core violations were detected on this page.")
                for violation in axe_data.get("violations", []):
                    for node in violation.get("nodes", []):
                        axe_rows.append({
                            "Page": page_data["url"],
                            "Rule": violation.get("rule_id", ""),
                            "Impact": violation.get("impact", ""),
                            "WCAG tags": ", ".join(violation.get("wcag_tags", [])),
                            "Help": violation.get("help", ""),
                            "Target": node.get("target", ""),
                            "Details": node.get("summary", ""),
                            "axe guidance": violation.get("help_url", "")
                        })
                    st.markdown(
                        f"**{violation.get('rule_id')}** · {violation.get('impact')} — "
                        f"{violation.get('help', '')}"
                    )
                    st.caption("WCAG tags: " + (", ".join(violation.get("wcag_tags", [])) or "not supplied"))
                    st.caption(violation.get("help_url", ""))

        keyboard = page_data.get("keyboard", {})
        if keyboard.get("available") and keyboard.get("steps"):
            for step_no, step in enumerate(keyboard["steps"], 1):
                keyboard_rows.append({
                    "Page": page_data["url"],
                    "Tab step": step_no,
                    "Element": step.get("tag", ""),
                    "Accessible name": step.get("name", ""),
                    "Target": step.get("target", ""),
                    "Visible": step.get("visible", False),
                    "Detectable focus style": step.get("detectable_focus_style", False),
                    "Tab index": step.get("tab_index", "")
                })
            with st.expander("Keyboard focus sample (first scanned page)"):
                st.dataframe(pd.DataFrame(keyboard_rows), use_container_width=True, hide_index=True)
                st.caption(keyboard.get("note", ""))

    if basic_rows:
        st.subheader("Structural findings")
        basic_df = pd.DataFrame(basic_rows)
        st.dataframe(basic_df, use_container_width=True, hide_index=True)
        st.download_button(
            "Download structural findings CSV", basic_df.to_csv(index=False),
            "visionaccess_structural_findings.csv", "text/csv",
            key="download_website_basic_csv"
        )
    if axe_rows:
        st.subheader("axe-core findings")
        axe_df = pd.DataFrame(axe_rows)
        st.dataframe(axe_df, use_container_width=True, hide_index=True)
        st.download_button(
            "Download axe-core findings CSV", axe_df.to_csv(index=False),
            "visionaccess_axe_findings.csv", "text/csv",
            key="download_website_axe_csv"
        )
    if keyboard_rows:
        keyboard_df = pd.DataFrame(keyboard_rows)
        st.download_button(
            "Download keyboard focus sample CSV", keyboard_df.to_csv(index=False),
            "visionaccess_keyboard_sample.csv", "text/csv",
            key="download_website_keyboard_csv"
        )

    # Developer handoff export: bundle the findings into a practical Markdown file.
    if basic_rows or axe_rows or keyboard_rows:
        handoff_lines = [
            "# VisionAccess AI — Developer Remediation Handoff",
            "",
            "This report contains automated accessibility indicators for developer review.",
            "It is not a WCAG conformance statement or certification.",
            "",
            f"- Pages scanned: {data.get('page_count', len(pages))}",
            f"- Structural indicators: {len(basic_rows)}",
            f"- axe-core node findings: {len(axe_rows)}",
            f"- Keyboard focus samples: {len(keyboard_rows)}",
            "",
            "## Recommended review order",
            "",
            "1. Review critical and serious axe-core findings first.",
            "2. Confirm each reported issue manually in the browser.",
            "3. Fix the underlying HTML, accessible name, label, contrast, or focus behaviour.",
            "4. Re-run the scan and test with keyboard and assistive technology.",
            "",
            "## Structural indicators",
            ""
        ]
        if basic_rows:
            for item in basic_rows:
                handoff_lines.extend([
                    f"### {item.get('Type', 'Potential issue')} — {item.get('Severity', 'Unspecified')}",
                    f"- Page: {item.get('Page', '')}",
                    f"- Details: {item.get('Details', '')}",
                    ""
                ])
        else:
            handoff_lines.append("No structural indicators were recorded.")
            handoff_lines.append("")

        handoff_lines.extend(["## axe-core findings and WCAG tags", ""])
        if axe_rows:
            for item in axe_rows:
                handoff_lines.extend([
                    f"### {item.get('Rule', 'axe rule')} — {item.get('Impact', 'Unspecified impact')}",
                    f"- Page: {item.get('Page', '')}",
                    f"- WCAG tags: {item.get('WCAG tags', 'Not supplied')}",
                    f"- Help: {item.get('Help', '')}",
                    f"- Target: {item.get('Target', '')}",
                    f"- Details: {item.get('Details', '')}",
                    f"- Guidance: {item.get('axe guidance', '')}",
                    ""
                ])
        else:
            handoff_lines.append("No axe-core node findings were recorded.")
            handoff_lines.append("")

        handoff_lines.extend([
            "## Keyboard focus samples",
            ""
        ])
        if keyboard_rows:
            for item in keyboard_rows:
                handoff_lines.append(
                    f"- {item.get('Page', '')} — Tab {item.get('Tab step', '')}: "
                    f"{item.get('Element', '')}, name: {item.get('Accessible name', '')}, "
                    f"visible: {item.get('Visible', '')}, detectable focus style: "
                    f"{item.get('Detectable focus style', '')}"
                )
        else:
            handoff_lines.append("No keyboard focus samples were recorded.")

        handoff_lines.extend([
            "",
            "## Manual verification still required",
            "",
            "- Check complete keyboard operation, including menus, dialogs, and custom widgets.",
            "- Verify focus order and that focus is always visible and not obscured.",
            "- Test screen-reader names, roles, states, and reading order.",
            "- Review contrast in context, including hover, focus, disabled, and error states.",
            "- Confirm dynamic updates and validation messages are announced appropriately.",
            ""
        ])
        handoff_report = "\\n".join(handoff_lines)
        st.download_button(
            "Download Developer Remediation Handoff (Markdown)",
            data=handoff_report.encode("utf-8"),
            file_name="visionaccess_developer_remediation_handoff.md",
            mime="text/markdown",
            key="download_developer_handoff"
        )

    st.warning(
        "These are automated indicators, not a WCAG certification. axe-core cannot identify every "
        "accessibility barrier. The keyboard check samples Tab focus on the first page only; "
        "it does not verify every interaction, screen-reader experience, focus order correctness, "
        "or all dynamic states. Manually review each finding and test the website with assistive technology."
    )

    st.divider()
    st.subheader("Website Scan History")
    st.caption(
        "Successful scans are saved locally in the project's SQLite database. "
        "Run another scan of the same starting URL to compare results over time."
    )
    try:
        history = get_website_scan_history(limit=50)
        if history:
            history_rows = [{
                "Scan ID": item["id"],
                "Date": item["created_at"],
                "Starting URL": item["start_url"],
                "Pages": item["page_count"],
                "Structural indicators": item["basic_issue_count"],
                "axe-core violations": item["axe_violation_count"]
            } for item in history]
            history_df = pd.DataFrame(history_rows)
            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )

            # Export scan history so teams can retain and review audit evidence.
            csv_bytes = history_df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "Download Website Scan History (CSV)",
                data=csv_bytes,
                file_name="visionaccess_website_scan_history.csv",
                mime="text/csv",
                key="download_website_scan_history_csv"
            )

            # Plot chronological issue trends for the currently scanned website.
            trend_records = get_website_scan_history(
                limit=50, start_url=data.get("start_url", "")
            )
            if trend_records:
                trend_df = pd.DataFrame([{
                    "Date": item["created_at"],
                    "Structural indicators": item["basic_issue_count"],
                    "axe-core violations": item["axe_violation_count"]
                } for item in reversed(trend_records)])
                st.markdown("**Issue trends for this website**")
                st.line_chart(
                    trend_df.set_index("Date")[[
                        "Structural indicators", "axe-core violations"
                    ]],
                    use_container_width=True
                )
                st.caption(
                    "Trend lines show recorded scan counts, not a compliance score. "
                    "A change can reflect page content or scan/tool availability."
                )

            same_site = get_website_scan_history(
                limit=2, start_url=data.get("start_url", "")
            )
            if len(same_site) >= 2:
                current, previous = same_site[0], same_site[1]
                st.markdown("**Latest scan compared with the previous saved scan for this URL**")
                c1, c2, c3 = st.columns(3)
                for col, label, field in [
                    (c1, "Structural indicators", "basic_issue_count"),
                    (c2, "axe-core violations", "axe_violation_count"),
                    (c3, "Pages scanned", "page_count")
                ]:
                    delta = int(current[field]) - int(previous[field])
                    col.metric(
                        label,
                        int(current[field]),
                        delta=delta,
                        delta_color="inverse" if field != "page_count" else "off"
                    )
                st.caption(
                    "A lower issue count can indicate improvement, but differences may also result "
                    "from changed page content, scan coverage, or tool availability."
                )
            else:
                st.info("Run another successful scan of this same URL to see a comparison.")
        else:
            st.info("No website scans have been saved yet.")
    except Exception as exc:
        st.warning(f"Website scan history is currently unavailable: {exc}")

def render_upgrade_studio(workflow_result, uploaded_image):
    st.header("🚀 VisionAccess AI — Upgrade Studio")
    st.caption("Five integrated tools for contrast, health metrics, fix guidance and visual comparison.")

    # 1. Smart Contrast Fixer
    with st.expander("1. Smart Contrast Fixer", expanded=True):
        st.write("Calculate WCAG contrast ratio for two supplied solid colours and suggest a text alternative.")
        c1, c2 = st.columns(2)
        fg = c1.text_input("Text colour (HEX)", "#777777", key="smart_fg")
        bg = c2.text_input("Background colour (HEX)", "#FFFFFF", key="smart_bg")
        try:
            ratio = contrast_ratio(fg, bg)
            st.metric("Contrast ratio", f"{ratio:.2f}:1")
            normal_pass = ratio >= 4.5
            large_pass = ratio >= 3.0
            st.write(f"Normal text (4.5:1): **{'Pass' if normal_pass else 'Needs improvement'}**")
            st.write(f"Large text (3:1): **{'Pass' if large_pass else 'Needs improvement'}**")
            suggestions = _contrast_suggestions(fg, bg)
            st.write("Suggested text colour(s) for this background:")
            for colour, value in suggestions:
                st.code(f"{colour}  —  {value:.2f}:1")
        except Exception as exc:
            st.error(f"Colour input error: {exc}")
        st.caption("Assumes opaque, flat colours. Gradients, transparency, images and layered backgrounds need separate testing.")

    # 2. Website Health Dashboard
    with st.expander("2. Website Health Dashboard", expanded=True):
        if workflow_result:
            contrast_n = len(workflow_result.get("contrast_findings", []))
            layout_n = len(workflow_result.get("layout_findings", []))
            ocr_n = len(workflow_result.get("ocr_results", []))
            high_n = sum(1 for item in workflow_result.get("severity_findings", [])
                         if str(item.get("Severity", item.get("severity", ""))).lower() == "high")
            total = contrast_n + layout_n
            # A transparent indicator, not a compliance score.
            indicator = max(0, min(100, 100 - (contrast_n * 5 + layout_n * 4 + high_n * 6)))
            a, b, c, d = st.columns(4)
            a.metric("Heuristic health indicator", f"{indicator}/100")
            b.metric("Potential findings", total)
            c.metric("Text regions", ocr_n)
            d.metric("High severity labels", high_n)
            st.progress(indicator / 100)
            st.caption("This simple indicator is derived from existing screenshot findings; it is not a WCAG score or certification.")
        else:
            st.info("Run Screenshot Audit first to populate the dashboard metrics.")

    # 3. AI Fix Assistant
    with st.expander("3. AI Fix Assistant", expanded=True):
        st.write("Describe an accessibility issue and receive practical HTML/CSS examples to review.")
        issue = st.text_area(
            "Describe the issue",
            placeholder="Example: The primary button has low contrast and no visible focus style.",
            key="upgrade_fix_issue"
        )
        if st.button("Generate AI Fix Guidance", key="generate_fix_guidance"):
            if not issue.strip():
                st.warning("Describe an issue first.")
            else:
                with st.spinner("Gemini is preparing accessibility fix guidance..."):
                    try:
                        answer = ask_accessibility_assistant(
                            "Act as an accessibility remediation assistant. For the issue below, "
                            "provide: (1) likely cause, (2) practical fix, (3) example HTML/CSS "
                            "when relevant, and (4) manual verification steps. Do not claim "
                            "WCAG compliance without testing.\\n\\nIssue: " + issue.strip(),
                            {"source": "Upgrade Studio", "note": "User-described issue; no live page DOM supplied."},
                            []
                        )
                        st.session_state["upgrade_fix_guidance"] = answer
                        st.session_state["upgrade_fix_error"] = None
                    except Exception as exc:
                        st.session_state["upgrade_fix_error"] = str(exc)
        if st.session_state.get("upgrade_fix_error"):
            st.error("AI guidance could not be generated: " + st.session_state["upgrade_fix_error"])
        if st.session_state.get("upgrade_fix_guidance"):
            st.markdown(st.session_state["upgrade_fix_guidance"])
            st.caption("AI-generated suggestions require developer review and manual testing. They do not modify a live website.")

    # 4. Before-and-After Preview
    with st.expander("4. Before-and-After Preview", expanded=True):
        st.write("Compare the uploaded screenshot with a revised screenshot you provide.")
        revised_file = st.file_uploader(
            "Upload revised screenshot",
            type=["png", "jpg", "jpeg"],
            key="before_after_upload"
        )
        if revised_file is not None:
            try:
                before = uploaded_image.convert("RGB")
                after = Image.open(revised_file).convert("RGB")
                left, right = st.columns(2)
                left.image(before, caption="Before", use_container_width=True)
                right.image(after, caption="After", use_container_width=True)
                if before.size == after.size:
                    diff = ImageChops.difference(before, after)
                    if diff.getbbox() is None:
                        st.success(
                            "No pixel differences detected: the two screenshots appear identical."
                        )
                    else:
                        # Amplify subtle pixel changes so the difference preview
                        # is not nearly black when changes are small.
                        amplified = diff.point(lambda value: min(255, value * 5))
                        amplified = ImageEnhance.Contrast(amplified).enhance(1.5)
                        st.image(
                            amplified,
                            caption="Pixel difference preview (changes amplified)",
                            use_container_width=True
                        )
                else:
                    st.info(
                        "The images have different dimensions. Resize or crop them "
                        "to the same dimensions to view a pixel difference preview."
                    )
            except Exception as exc:
                st.error(f"Could not compare screenshots: {exc}")
        else:
            st.info("Upload a revised screenshot to display the comparison.")

    st.info(
        "The URL scanner can check multiple same-site pages (within the selected page limit), "
        "while screenshot tools analyse supplied images. All outputs are preliminary indicators "
        "and require human verification."
    )
