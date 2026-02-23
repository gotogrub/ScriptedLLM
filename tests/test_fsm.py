from scriptedllm.core.fsm import FSM, TransitionResult


SCENARIO = {
    "initial_state": "greeting",
    "states": {
        "greeting": {
            "message": "Hello!",
            "transitions": [
                {"intent": "ask_product", "target": "product"},
                {"intent": "other", "target": "fallback"},
            ],
        },
        "product": {
            "message": "Here are our products.",
            "transitions": [
                {"intent": "back", "target": "greeting"},
            ],
        },
        "fallback": {
            "message": "I can't help with that.",
            "transitions": [
                {"intent": "back", "target": "greeting"},
            ],
        },
    },
}


def test_fsm_creation():
    fsm = FSM.from_dict(SCENARIO)
    assert fsm.initial_state == "greeting"
    assert "greeting" in fsm.states
    assert "product" in fsm.states
    assert "fallback" in fsm.states


def test_transition_ok():
    fsm = FSM.from_dict(SCENARIO)
    target, result = fsm.transition("greeting", "ask_product")
    assert target == "product"
    assert result == TransitionResult.OK


def test_transition_via_other():
    fsm = FSM.from_dict(SCENARIO)
    target, result = fsm.transition("greeting", "unknown_intent")
    assert target == "fallback"
    assert result == TransitionResult.OK


def test_transition_no_match():
    fsm = FSM.from_dict(SCENARIO)
    target, result = fsm.transition("product", "something_random")
    assert target == "product"
    assert result == TransitionResult.NO_MATCH


def test_state_get_target():
    fsm = FSM.from_dict(SCENARIO)
    state = fsm.get_state("greeting")
    assert state.get_target("ask_product") == "product"
    assert state.get_target("other") == "fallback"
    assert state.get_target("nonexistent") == "fallback"
