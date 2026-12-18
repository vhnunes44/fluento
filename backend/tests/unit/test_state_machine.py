import pytest

from app.sessions.state_machine import InvalidTransition, SessionStateMachine
from app.sessions.state_machine import SessionState as S


def test_happy_path_voice_turn():
    sm = SessionStateMachine()
    for st in (
        S.INITIALIZING,
        S.LISTENING,
        S.USER_SPEAKING,
        S.TRANSCRIBING,
        S.THINKING,
        S.ASSISTANT_SPEAKING,
        S.LISTENING,
        S.COMPLETED,
    ):
        sm.to(st)
    assert sm.state is S.COMPLETED


def test_interrupt_during_speech():
    sm = SessionStateMachine()
    for st in (S.INITIALIZING, S.LISTENING, S.THINKING, S.ASSISTANT_SPEAKING, S.INTERRUPTED, S.USER_SPEAKING):
        sm.to(st)
    assert sm.state is S.USER_SPEAKING


def test_invalid_transition_rejected():
    sm = SessionStateMachine()
    with pytest.raises(InvalidTransition):
        sm.to(S.THINKING)


def test_completed_is_terminal():
    sm = SessionStateMachine()
    sm.to(S.COMPLETED)
    assert not SessionStateMachine.allowed(S.COMPLETED)


def test_every_state_has_transition_entry():
    for st in S:
        SessionStateMachine.allowed(st)


def test_on_change_callback():
    seen = []
    sm = SessionStateMachine(on_change=lambda a, b: seen.append((a, b)))
    sm.to(S.INITIALIZING)
    assert seen == [(S.IDLE, S.INITIALIZING)]
