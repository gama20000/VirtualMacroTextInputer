"""Plataforma de substituição (desenvolvimento e testes noutros sistemas).

Não interceta teclas nem envia texto: regista as ações em memória. Permite
abrir a interface em Linux/macOS para desenvolvimento."""
from __future__ import annotations

import os
from typing import Callable, Optional

from ..core.engine import KeyEvent, WindowInfo
from ..i18n import tr


class DummyPlatform:
    name = "dummy"

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
        self.fg: Optional[WindowInfo] = WindowInfo(1, 999_999, "C:\\Windows\\notepad.exe")
        self.mods: frozenset[str] = frozenset()
        self._autostart = False
        self.sounds: list[str] = []

    def own_pid(self) -> int:
        return os.getpid()

    def foreground(self) -> Optional[WindowInfo]:
        return self.fg

    def send_text(self, text: str, mode: str, still_ok=None) -> None:
        if mode == "colar" and still_ok is not None and not still_ok():
            return
        self.sent.append(("text", text))

    def send_key(self, key: str) -> None:
        self.sent.append(("key", key))

    def modifiers_down(self) -> frozenset[str]:
        return self.mods

    def start_hook(self, handler: Callable[[KeyEvent], bool]) -> Optional[str]:
        return tr("dummy.no_hook")

    def stop_hook(self) -> None:
        pass

    def make_window_noactivate(self, win_id: int) -> None:
        pass

    def native_event_noactivate(self, event_type, message) -> Optional[int]:
        return None

    def style_title_bar(self, win_id: int, dark: bool, caption=None, text=None,
                        border=None) -> None:
        self.title_bars = getattr(self, "title_bars", {})
        self.title_bars[win_id] = (dark, caption, text)

    def system_prefers_dark(self):
        return getattr(self, "prefers_dark", None)

    fail_autostart = False

    def get_autostart(self) -> bool:
        return self._autostart

    autostart_command_stored: Optional[str] = None

    def autostart_entry(self) -> Optional[str]:
        return self.autostart_command_stored

    def set_autostart(self, enabled: bool, extra_args: str = "",
                      approve: bool = True) -> None:
        if self.fail_autostart:
            raise OSError("acesso negado (simulado)")
        self.autostart_calls = getattr(self, "autostart_calls", [])
        self.autostart_calls.append((enabled, extra_args, approve))
        self.autostart_command_stored = f"macropad {extra_args}".strip() if enabled else None
        self._autostart = enabled
        self.autostart_args = extra_args

    def acquire_single_instance(self, name: str) -> bool:
        return True

    def play_sound(self, kind: str) -> None:
        """Som do sistema (ver ``RESET_SOUNDS``); aqui só fica registado."""
        self.sounds.append(kind)
