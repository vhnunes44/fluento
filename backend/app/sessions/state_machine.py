"""Máquina de estados explícita da sessão de conversação (requisito 9.3)."""

from __future__ import annotations

from collections.abc import Callable
from enum import StrEnum


class SessionState(StrEnum):
    IDLE = "IDLE"
    INITIALIZING = "INITIALIZING"
    LISTENING = "LISTENING"
    USER_SPEAKING = "USER_SPEAKING"
    TRANSCRIBING = "TRANSCRIBING"
    THINKING = "THINKING"
    ASSISTANT_SPEAKING = "ASSISTANT_SPEAKING"
    INTERRUPTED = "INTERRUPTED"
    PAUSED = "PAUSED"
    ERROR = "ERROR"
    COMPLETED = "COMPLETED"


S = SessionState

# Transições válidas. ERROR, PAUSED e COMPLETED são alcançáveis de (quase) todo o lado.
_TRANSITIONS: dict[SessionState, frozenset[SessionState]] = {
    S.IDLE: frozenset({S.INITIALIZING, S.COMPLETED}),
    S.INITIALIZING: frozenset({S.LISTENING, S.ERROR}),
    S.LISTENING: frozenset({S.USER_SPEAKING, S.THINKING, S.TRANSCRIBING, S.PAUSED, S.COMPLETED, S.ERROR}),
    S.USER_SPEAKING: frozenset({S.TRANSCRIBING, S.LISTENING, S.PAUSED, S.ERROR}),
    S.TRANSCRIBING: frozenset({S.THINKING, S.LISTENING, S.ERROR}),
    S.THINKING: frozenset({S.ASSISTANT_SPEAKING, S.LISTENING, S.INTERRUPTED, S.ERROR}),
    S.ASSISTANT_SPEAKING: frozenset({S.LISTENING, S.INTERRUPTED, S.PAUSED, S.ERROR, S.COMPLETED}),
    S.INTERRUPTED: frozenset({S.LISTENING, S.USER_SPEAKING, S.ERROR}),
    S.PAUSED: frozenset({S.LISTENING, S.COMPLETED}),
    S.ERROR: frozenset({S.LISTENING, S.COMPLETED, S.INITIALIZING}),
    S.COMPLETED: frozenset(),
}


class InvalidTransition(ValueError):
    pass


class SessionStateMachine:
    def __init__(self, on_change: Callable[[SessionState, SessionState], None] | None = None):
        self._state = S.IDLE
        self._on_change = on_change
        self.history: list[SessionState] = [S.IDLE]

    @property
    def state(self) -> SessionState:
        return self._state

    def can(self, target: SessionState) -> bool:
        return target in _TRANSITIONS[self._state]

    def to(self, target: SessionState) -> None:
        if not self.can(target):
            raise InvalidTransition(f"{self._state} -> {target} não é permitido")
        prev, self._state = self._state, target
        self.history.append(target)
        if self._on_change:
            self._on_change(prev, target)

    @staticmethod
    def allowed(state: SessionState) -> frozenset[SessionState]:
        return _TRANSITIONS[state]
