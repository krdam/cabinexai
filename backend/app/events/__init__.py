from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Awaitable, Callable

from app.domain.models import ProjectEvent

Listener = Callable[[ProjectEvent], Awaitable[None] | None]


class EventBus:
    def __init__(self) -> None:
        self._listeners: dict[str, list[Listener]] = defaultdict(list)

    def subscribe(self, event: str, fn: Listener) -> None:
        self._listeners[event].append(fn)

    def unsubscribe(self, event: str, fn: Listener) -> None:
        self._listeners[event] = [x for x in self._listeners[event] if x is not fn]

    async def publish(self, evt: ProjectEvent) -> None:
        for fn in list(self._listeners.get(evt.event, [])) + list(self._listeners.get("*", [])):
            res = fn(evt)
            if asyncio.iscoroutine(res):
                await res


bus = EventBus()
