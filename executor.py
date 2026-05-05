"""
Tool execution layer.

ToolExecutor encapsulates every action the agent can perform on the environment:
  retrieve_page    — fetch structured website data for cloning
  capture_screenshot — take a real browser screenshot
  save_file        — write content to disk
  run_shell        — execute an allowlisted shell command

All methods return a plain string result (or the IMAGE_BASE64:<data> sentinel
for screenshots) that the agent loop injects back into the conversation.
"""

import base64
import json
import os
import platform
import re
import shlex
import subprocess
from typing import Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


_OS = platform.system()

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

_SAFE_COMMANDS = {"mkdir", "open", "xdg-open", "start"}

_COLOR_RE = re.compile(
    r'(?:color|background(?:-color)?|border(?:-color)?|fill|stroke)\s*:\s*'
    r'(#[0-9a-fA-F]{3,8}|rgba?\([^)]+\)|hsla?\([^)]+\)|[a-zA-Z]{3,30})',
    re.IGNORECASE,
)

_GENERIC_COLORS = {"white", "black", "transparent", "inherit", "none", "initial"}


class ToolExecutor:
    """Executes agent tool calls and returns string observations."""

    def __init__(self) -> None:
        self._registry: dict[str, Callable[..., str]] = {
            "screenshot_website": self.capture_screenshot,
            "fetch_website": self.retrieve_page,
            "write_file": self.save_file,
            "execute_command": self.run_shell,
        }

    # ------------------------------------------------------------------
    # Public dispatch entry point
    # ------------------------------------------------------------------

    def dispatch(self, tool_name: str, params: dict) -> str:
        """Route a tool call to the appropriate method."""
        handler = self._registry.get(tool_name)
        if handler is None:
            return f"Error: unknown tool '{tool_name}'."
        return handler(**params)

    @property
    def available_tools(self) -> list[str]:
        return list(self._registry.keys())

    # ------------------------------------------------------------------
    # Tool implementations
    # ------------------------------------------------------------------

    def capture_screenshot(self, url: str) -> str:
        """Take a viewport-sized browser screenshot and return IMAGE_BASE64:<data>."""
        try:
            from playwright.sync_api import sync_playwright  # type: ignore
        except ImportError:
            return (
                "Screenshot unavailable: playwright not installed. "
                "Run: pip install playwright && playwright install chromium"
            )

        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(url, timeout=30_000, wait_until="domcontentloaded")
                page.wait_for_timeout(2_000)
                raw_png = page.screenshot(full_page=False, type="png")
                browser.close()

            encoded = base64.b64encode(raw_png).decode("utf-8")
            return f"IMAGE_BASE64:{encoded}"
        except Exception as exc:
            return f"Screenshot failed: {exc}"

    def retrieve_page(self, url: str) -> str:
        """Fetch comprehensive homepage data — colors, fonts, structure, and copy."""
        try:
            resp = requests.get(url, headers=_BROWSER_HEADERS, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            # Google Fonts
            font_links = [
                tag.get("href", "")
                for tag in soup.find_all("link", rel="stylesheet")
                if "fonts.googleapis.com" in tag.get("href", "")
            ]

            # Colors from <style> and inline style=""
            colors: set[str] = set()
            for style_tag in soup.find_all("style"):
                for m in _COLOR_RE.finditer(style_tag.string or ""):
                    colors.add(m.group(1).lower())
            for tag in soup.find_all(style=True):
                for m in _COLOR_RE.finditer(tag["style"]):
                    colors.add(m.group(1).lower())
            colors -= _GENERIC_COLORS

            # Meta theme-color
            theme_color = ""
            meta_theme = soup.find("meta", {"name": "theme-color"})
            if meta_theme:
                theme_color = meta_theme.get("content", "")  # type: ignore

            # Strip noise
            for el in soup(["script", "style", "noscript", "svg", "iframe"]):
                el.extract()

            page_title = soup.title.get_text(" ", strip=True)[:180] if soup.title else ""

            # Navigation links
            nav_items: list[dict] = []
            for nav in soup.find_all("nav"):
                for a in nav.find_all("a"):
                    text = a.get_text(" ", strip=True)
                    href = a.get("href", "")
                    if text and len(text) < 60:
                        entry = {"text": text, "href": href}
                        if entry not in nav_items:
                            nav_items.append(entry)
                    if len(nav_items) >= 25:
                        break
                if len(nav_items) >= 25:
                    break

            # Headings
            headings: list[dict] = []
            for tag in soup.find_all(["h1", "h2", "h3", "h4"]):
                text = tag.get_text(" ", strip=True)
                if text:
                    headings.append({"tag": tag.name, "text": text[:250]})
                if len(headings) >= 25:
                    break

            # Paragraphs
            paragraphs: list[str] = []
            for tag in soup.find_all("p"):
                text = tag.get_text(" ", strip=True)
                if text and len(text) > 20:
                    paragraphs.append(text[:300])
                if len(paragraphs) >= 10:
                    break

            # CTAs
            cta_texts: list[str] = []
            for tag in soup.find_all(["a", "button"]):
                text = tag.get_text(" ", strip=True)
                if text and len(text) < 80 and text not in cta_texts:
                    cta_texts.append(text)
                if len(cta_texts) >= 20:
                    break

            # Images (verified)
            image_urls: list[dict] = []
            for img in soup.find_all("img", src=True):
                full_url = urljoin(url, img["src"])  # type: ignore
                alt = img.get("alt", "")
                try:
                    r = requests.head(full_url, headers=_BROWSER_HEADERS, timeout=5, allow_redirects=True)
                    ct = r.headers.get("Content-Type", "").lower()
                    if r.status_code < 400 and ct.startswith("image/"):
                        entry = {"url": full_url, "alt": alt}
                        if entry not in image_urls:
                            image_urls.append(entry)
                except Exception:
                    continue
                if len(image_urls) >= 10:
                    break

            # Major sections
            sections: list[dict] = []
            for section in soup.find_all(["section", "main", "article", "header", "footer"]):
                classes = " ".join(section.get("class", []))
                text = section.get_text(" ", strip=True)[:400]
                if text:
                    sections.append({"tag": section.name, "classes": classes[:120], "preview": text})
                if len(sections) >= 10:
                    break

            # Simplified HTML skeleton
            body = soup.find("body")
            html_skeleton = str(body)[:15_000] if body else ""

            payload = {
                "source_url": url,
                "page_title": page_title,
                "font_links": font_links,
                "brand_colors": sorted(colors)[:25],
                "theme_color": theme_color,
                "nav_items": nav_items,
                "headings": headings,
                "paragraphs": paragraphs,
                "cta_texts": cta_texts,
                "image_urls": image_urls,
                "sections": sections,
                "html_skeleton": html_skeleton,
                "note": (
                    "Use html_skeleton to understand the real page structure. "
                    "Use brand_colors + font_links for accurate styling. "
                    "Omit images with broken URLs — use CSS gradient placeholders instead."
                ),
            }
            return json.dumps(payload, ensure_ascii=True)

        except Exception as exc:
            return f"retrieve_page failed: {exc}"

    def save_file(self, filename: str, content: str) -> str:
        """Write content to a file, creating parent directories as needed."""
        try:
            os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
            with open(filename, "w", encoding="utf-8") as fh:
                fh.write(content)
            return f"Saved: {filename}"
        except Exception as exc:
            return f"save_file failed: {exc}"

    def run_shell(self, cmd: str) -> str:
        """Execute an allowlisted shell command."""
        try:
            parts = shlex.split(cmd)
        except ValueError as exc:
            return f"Invalid command syntax: {exc}"

        if not parts:
            return "Error: empty command."

        if parts[0] not in _SAFE_COMMANDS:
            return f"Error: '{parts[0]}' is not an allowed command."

        if parts[0] == "mkdir" and len(parts) >= 2 and parts[1] != "-p":
            parts.insert(1, "-p")

        try:
            proc = subprocess.run(parts, capture_output=True, text=True, check=False)
            if proc.returncode == 0:
                out = proc.stdout.strip() or proc.stderr.strip() or "Done."
                return f"OK: {out}"
            err = proc.stderr.strip() or proc.stdout.strip() or "Command failed."
            return f"Error: {err}"
        except Exception as exc:
            return f"run_shell exception: {exc}"


# Expose the platform for use in prompt building
PLATFORM_NAME = _OS
