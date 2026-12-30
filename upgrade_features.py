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


def scan_public_website(url):
    """Inspect one public page only; reject unsafe requests and redirects."""
    valid, message = _validate_public_url(url)
    if not valid:
        return {"success": False, "error": message}

    try:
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
                request_url = route.request.url
                # Permit page resources only when they remain publicly routable.
                safe, _ = _validate_public_url(request_url)
                if safe:
                    route.continue_()
                else:
                    route.abort()

            page.route("**/*", route_guard)
            response = page.goto(url, wait_until="domcontentloaded")
            if response is None:
                context.close()
                browser.close()
                return {"success": False, "error": "The page did not return a response."}

            final_url = page.url
            safe_final, final_message = _validate_public_url(final_url)
            if not safe_final:
                context.close()
                browser.close()
                return {"success": False, "error": "Navigation ended at a restricted address: " + final_message}

            data = page.evaluate("""() => {
                const issues = [];
                const add = (type, severity, details) =>
                    issues.push({Type:type, Severity:severity, Details:details});

                if (!(document.title || "").trim())
                    add("Missing page title", "High", "No document title was detected.");

                if (!(document.documentElement.lang || "").trim())
                    add("Missing page language", "Moderate", "The root HTML element has no lang value.");

                document.querySelectorAll("img").forEach((img, i) => {
                    if (!img.hasAttribute("alt"))
                        add("Image missing alt attribute", "Moderate",
                            `Image ${i+1} has no alt attribute; verify whether it is informative or decorative.`);
                });

                document.querySelectorAll("a").forEach((el, i) => {
                    const name = (el.innerText || el.getAttribute("aria-label") || "").trim();
                    if (!name)
                        add("Link may lack accessible name", "High", `Link ${i+1} has no detectable text or aria-label.`);
                });

                document.querySelectorAll("button").forEach((el, i) => {
                    const name = (el.innerText || el.getAttribute("aria-label") || "").trim();
                    if (!name)
                        add("Button may lack accessible name", "High", `Button ${i+1} has no detectable text or aria-label.`);
                });

                document.querySelectorAll("input:not([type='hidden']), select, textarea").forEach((el, i) => {
                    const labelled = !!(el.labels && el.labels.length) ||
                        el.hasAttribute("aria-label") || el.hasAttribute("aria-labelledby");
                    if (!labelled)
                        add("Form control may lack label", "High", `Form control ${i+1} has no detectable label association.`);
                });

                if (!document.querySelector("h1"))
                    add("No H1 heading detected", "Moderate", "No level-one heading was found.");

                return {
                    title: document.title || "(no title)",
                    language: document.documentElement.lang || "(not declared)",
                    final_url: location.href,
                    heading_count: document.querySelectorAll("h1,h2,h3,h4,h5,h6").length,
                    image_count: document.images.length,
                    link_count: document.links.length,
                    button_count: document.querySelectorAll("button").length,
                    issues
                };
            }""")
            context.close()
            browser.close()

        return {
            "success": True,
            "status_code": response.status,
            "data": data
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
    st.header("🌐 Website URL Scanner")
    st.write("Scan one publicly accessible webpage for selected HTML accessibility signals.")
    url = st.text_input("Public website URL", placeholder="https://example.com", key="website_scan_url")
    if st.button("Scan Website", type="primary", key="run_public_scan"):
        with st.spinner("Loading the page and checking selected accessibility signals..."):
            result = scan_public_website(url)
        st.session_state["website_scan_result"] = result

    result = st.session_state.get("website_scan_result")
    if not result:
        st.info("Enter a public webpage URL and select Scan Website.")
        return
    if not result.get("success"):
        st.error(result.get("error", "The scan could not be completed."))
        return

    data = result["data"]
    issues = data["issues"]
    st.success(f"Page responded with HTTP status {result['status_code']}.")
    st.subheader(data["title"])
    st.caption(data["final_url"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Potential issues", len(issues))
    c2.metric("Headings", data["heading_count"])
    c3.metric("Images", data["image_count"])
    c4.metric("Links", data["link_count"])
    st.write(f"**Declared language:** {data['language']}")
    st.write(f"**Buttons detected:** {data['button_count']}")
    if issues:
        df = pd.DataFrame(issues)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            "Download website scan CSV", df.to_csv(index=False),
            "website_accessibility_scan.csv", "text/csv",
            key="download_website_scan_csv"
        )
    else:
        st.success("No issues were detected by these selected checks.")
    st.warning(
        "This is a limited, single-page heuristic scan. It does not test keyboard operation, "
        "screen-reader output, focus order, colour contrast, dynamic states, or full WCAG conformance. "
        "Review each flagged item manually; some may be false positives."
    )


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
                    st.image(diff, caption="Pixel difference preview", use_container_width=True)
                else:
                    st.info("The images have different dimensions; a pixel difference view is not available.")
            except Exception as exc:
                st.error(f"Could not compare screenshots: {exc}")
        else:
            st.info("Upload a revised screenshot to display the comparison.")

    st.info(
        "The URL scanner checks one public page and the screenshot tools analyse supplied images. "
        "All outputs are preliminary indicators and require human verification."
    )
