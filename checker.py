"""Проверка ника через поле «Имя пользователя» в Telegram Web.

Аккаунт берётся из локального профиля браузера. Профиль в проект не входит:
его создаёт команда входа на той машине, где запускают проверку.
Поле после проверки возвращается к прежнему нику, кнопка сохранения не нажимается.
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = "https://web.telegram.org/k/"
PROFILE = ROOT / "data" / "web-profile"
# Подпись внизу настроек Telegram WebK. Другая сборка — другие пункты меню.
WEBK_VERSION = "2.3 (687)"
_WEBK = re.compile(r"Telegram WebK\s+([0-9]+(?:\.[0-9]+){1,2} \(\d+\))")

_NAME = re.compile(r"[a-z][a-z0-9_]{3,30}[a-z0-9]\Z")


def load_env(path: Path | None = None) -> None:
    file = ROOT / ".env" if path is None else path
    if not file.is_file():
        return
    for raw in file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def profile_dir() -> Path:
    load_env()
    raw = os.environ.get("TG_WEB_PROFILE", "").strip()
    if raw:
        return Path(raw)
    return PROFILE


def normalize(name: str) -> str:
    return name.strip().lstrip("@").lower()


def local_issue(name: str) -> str | None:
    if not _NAME.fullmatch(name) or "__" in name:
        return "ник не проходит правило символов"
    return None


def webk_label(text: str) -> str | None:
    match = _WEBK.search(text)
    return match.group(1) if match else None


def verdict(label: str) -> str:
    text = label.casefold()
    if "purchase" in text or "for sale" in text or "auction" in text:
        return "sale"
    if "unavail" in text or "недоступ" in text:
        return "taken"
    if "taken" in text or "occupied" in text or "занят" in text:
        return "taken"
    if "invalid" in text or "unacceptable" in text or "некоррект" in text:
        return "reserved"
    if "available" in text or "доступ" in text:
        return "free"
    return "unknown"


def _channel() -> str:
    if sys.platform == "win32":
        local = Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "Application" / "chrome.exe"
        program = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        if local.exists() or program.exists():
            return "chrome"
        return "msedge"
    for path, channel in (
        ("/usr/bin/google-chrome", "chrome"),
        ("/usr/bin/google-chrome-stable", "chrome"),
        ("/usr/bin/chromium", "chromium"),
        ("/usr/bin/chromium-browser", "chromium"),
    ):
        if Path(path).exists():
            return channel
    raise SystemExit("Нужен Google Chrome или Chromium.")


def _launch(playwright, profile: Path):
    profile.mkdir(parents=True, exist_ok=True)
    return playwright.chromium.launch_persistent_context(
        str(profile),
        channel=_channel(),
        headless=False,
        viewport={"width": 1200, "height": 800},
        ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled", "--disable-dev-shm-usage"],
    )


def _logged_in(page) -> bool:
    return page.locator("a.chatlist-chat, .chatlist-chat").count() > 0


def login(profile: Path | None = None, wait_seconds: int = 600) -> None:
    from playwright.sync_api import sync_playwright

    path = profile_dir() if profile is None else profile
    print("Открываю Telegram Web. Войди своим аккаунтом в этом окне.")
    with sync_playwright() as playwright:
        context = _launch(playwright, path)
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(HOME, wait_until="domcontentloaded")
        deadline = time.time() + wait_seconds
        while time.time() < deadline:
            if _logged_in(page):
                print("Вход сохранён в локальном профиле браузера.")
                context.close()
                return
            page.wait_for_timeout(1000)
        context.close()
        raise SystemExit("Список чатов не появился. Вход не сохранён.")


class Checker:
    """Одно окно Telegram Web и несколько ников подряд."""

    def __init__(self, profile: Path | None = None, pause: float = 0.5) -> None:
        self.profile = profile_dir() if profile is None else profile
        self.pause = pause
        self._playwright = None
        self._context = None
        self._page = None
        self._field = None
        self._original = ""

    def __enter__(self) -> "Checker":
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        self._context = _launch(self._playwright, self.profile)
        page = self._context.pages[0] if self._context.pages else self._context.new_page()
        page.goto(HOME, wait_until="domcontentloaded")
        page.locator("a.chatlist-chat, .chatlist-chat").nth(5).wait_for(timeout=30000)
        if not _logged_in(page):
            self.close()
            raise SystemExit("В локальном профиле нет входа. Сначала: python check.py login")
        self._page = page
        try:
            self._open_editor()
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if self._field is not None and self._original:
                self._type(self._original)
        finally:
            self.close()

    def close(self) -> None:
        if self._context is not None:
            self._context.close()
            self._context = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None

    def check(self, name: str) -> str:
        cleaned = normalize(name)
        if local_issue(cleaned):
            return "invalid"
        kind, _label = self._type(cleaned)
        if self.pause:
            self._page.wait_for_timeout(int(self.pause * 1000))
        return kind

    def _open_editor(self) -> None:
        page = self._page
        menu = "button[aria-label='More']:visible, button[aria-label='Ещё']:visible"
        page.locator(menu).first.wait_for(state="visible", timeout=15000)
        last_error: Exception | None = None
        for _ in range(2):
            try:
                page.locator(menu).first.click(timeout=5000)
                page.wait_for_timeout(300)
                page.locator("div.btn-menu-item").filter(
                    has_text=re.compile(r"Settings|Настройки")
                ).last.click(timeout=5000)
                page.locator(".profile-avatars-container").wait_for(timeout=8000)
                break
            except Exception as exc:
                last_error = exc
                page.keyboard.press("Escape")
                page.wait_for_timeout(400)
        else:
            assert last_error is not None
            raise last_error
        self._require_webk()
        page.locator(
            ".sidebar-header button.btn-menu-toggle:not(.sidebar-tools-button)"
        ).click(timeout=5000)
        page.wait_for_timeout(300)
        page.locator("div.btn-menu-item").filter(
            has_text=re.compile(r"Edit Profile|Изменить профиль")
        ).click(timeout=5000)
        field = page.locator("input[name='username']")
        field.wait_for(timeout=8000)
        self._field = field
        self._original = field.input_value()

    def _require_webk(self) -> None:
        seen = self._page.evaluate(
            """() => {
              const match = document.body.innerText.match(
                /Telegram WebK\\s+(\\d+(?:\\.\\d+){1,2} \\(\\d+\\))/
              );
              return match ? match[1] : '';
            }"""
        )
        if seen == WEBK_VERSION:
            return
        found = seen or "нет подписи"
        raise SystemExit(
            f"Сейчас в окне Telegram WebK {found}. Программа написана для {WEBK_VERSION}."
        )

    def _read(self) -> tuple[str, str]:
        data = self._page.evaluate(
            """() => {
              const input = document.querySelector('input[name="username"]');
              const label = input?.closest('.input-field')?.querySelector('label')?.innerText || '';
              return {value: input?.value || '', label: label.replace(/\\s+/g, ' ').trim()};
            }"""
        )
        return data["value"], data["label"]

    def _type(self, name: str) -> tuple[str, str]:
        field = self._field
        field.click()
        field.press("Control+A")
        field.press("Backspace")
        field.press_sequentially(name, delay=20)
        label = ""
        deadline = time.time() + 3.5
        while time.time() < deadline:
            value, label = self._read()
            kind = verdict(label)
            if value == name and kind != "unknown":
                return kind, label
            self._page.wait_for_timeout(150)
        value, label = self._read()
        if value != name:
            return "unknown", label
        return verdict(label), label
