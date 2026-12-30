
import socket
import ipaddress
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


def is_public_url(url):
    """Validate a URL and reject private or local network addresses."""

    try:
        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            return False

        hostname = parsed.hostname

        if not hostname or hostname.lower() == "localhost":
            return False

        addresses = socket.getaddrinfo(
            hostname,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM
        )

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                return False

        return True

    except Exception:
        return False


def scan_website(url):
    """
    Scan one publicly accessible webpage for
    preliminary accessibility issues.
    """

    if not is_public_url(url):
        return {
            "success": False,
            "error": "Invalid URL or private/local address."
        }

    try:
        with sync_playwright() as playwright:

            browser = playwright.chromium.launch(
                headless=True
            )

            page = browser.new_page()

            # Validate every browser request, including redirects
            def check_request(route):
                if is_public_url(route.request.url):
                    route.continue_()
                else:
                    route.abort()

            page.route("**/*", check_request)

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if response is None:
                browser.close()
                return {
                    "success": False,
                    "error": "Website did not return a response."
                }

            page_data = page.evaluate("""
                () => {
                    const issues = [];

                    const title = document.title || "";
                    const language =
                        document.documentElement.lang || "";

                    if (!title.trim()) {
                        issues.push({
                            type: "Missing page title",
                            severity: "High",
                            details:
                                "The webpage does not have a meaningful document title."
                        });
                    }

                    if (!language.trim()) {
                        issues.push({
                            type: "Missing page language",
                            severity: "Moderate",
                            details:
                                "The HTML element does not declare a page language."
                        });
                    }

                    document.querySelectorAll("img").forEach(
                        (img, index) => {
                            if (
                                !img.hasAttribute("alt") &&
                                !img.closest("picture")
                            ) {
                                issues.push({
                                    type: "Image missing alt attribute",
                                    severity: "Moderate",
                                    details:
                                        `Image ${index + 1} has no alt attribute.`
                                });
                            }
                        }
                    );

                    document.querySelectorAll("a").forEach(
                        (link, index) => {
                            const text = (
                                link.innerText ||
                                link.getAttribute("aria-label") ||
                                ""
                            ).trim();

                            if (!text) {
                                issues.push({
                                    type: "Link without accessible name",
                                    severity: "High",
                                    details:
                                        `Link ${index + 1} has no detectable text or aria-label.`
                                });
                            }
                        }
                    );

                    document.querySelectorAll("button").forEach(
                        (button, index) => {
                            const text = (
                                button.innerText ||
                                button.getAttribute("aria-label") ||
                                ""
                            ).trim();

                            if (!text) {
                                issues.push({
                                    type: "Button without accessible name",
                                    severity: "High",
                                    details:
                                        `Button ${index + 1} has no detectable text or aria-label.`
                                });
                            }
                        }
                    );

                    document.querySelectorAll(
                        "input:not([type='hidden']), select, textarea"
                    ).forEach((field, index) => {

                        const hasLabel =
                            field.labels &&
                            field.labels.length > 0;

                        const hasAriaLabel =
                            field.hasAttribute("aria-label") ||
                            field.hasAttribute("aria-labelledby");

                        if (!hasLabel && !hasAriaLabel) {
                            issues.push({
                                type: "Form control without detectable label",
                                severity: "High",
                                details:
                                    `Form control ${index + 1} may not have an accessible label.`
                            });
                        }
                    });

                    const headings = Array.from(
                        document.querySelectorAll("h1")
                    );

                    if (headings.length === 0) {
                        issues.push({
                            type: "Missing main heading",
                            severity: "Moderate",
                            details:
                                "No H1 heading was found on the page."
                        });
                    }

                    return {
                        title,
                        language,
                        page_url: window.location.href,
                        heading_count:
                            document.querySelectorAll(
                                "h1, h2, h3, h4, h5, h6"
                            ).length,
                        image_count:
                            document.querySelectorAll("img").length,
                        link_count:
                            document.querySelectorAll("a").length,
                        button_count:
                            document.querySelectorAll("button").length,
                        issue_count: issues.length,
                        issues
                    };
                }
            """)

            browser.close()

            return {
                "success": True,
                "status_code": response.status,
                "data": page_data
            }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }
