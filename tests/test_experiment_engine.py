from research.experiment_engine import Experiment, ExperimentEngine, STAGES


def make_experiment(expected_result=5):
    return Experiment(
        question="Does the action add two numbers?",
        hypothesis="The action adds both inputs.",
        prediction="The result will be 5.",
        design="Call the action with fixed inputs 2 and 3.",
        expected_result=expected_result,
    )


def test_runs_all_nine_research_stages_and_updates_model():
    engine = ExperimentEngine()
    result = engine.run(make_experiment(), lambda: 2 + 3)

    assert result.successful is True
    assert result.stages_completed == STAGES
    assert result.observed_result == 5
    assert result.matched_prediction is True
    assert result.model_updated is True
    assert engine.model["Does the action add two numbers?"]["observed_result"] == 5
    assert engine.history == [result]


def test_unexpected_observation_is_recorded_without_claiming_support():
    engine = ExperimentEngine()
    result = engine.run(make_experiment(expected_result=6), lambda: 5)

    assert result.successful is True
    assert result.matched_prediction is False
    assert "does not support" in result.conclusion
    assert engine.model["Does the action add two numbers?"]["matched_prediction"] is False


def test_permission_error_uses_stable_message_envelope_and_skips_model_update():
    engine = ExperimentEngine()

    def denied_action():
        raise PermissionError("Access denied")

    result = engine.run(make_experiment(), denied_action)

    assert result.successful is False
    assert result.error == {"type": "message", "message": "Access denied"}
    assert result.stages_completed == STAGES[:5]
    assert result.model_updated is False
    assert engine.model == {}
    assert engine.history == [result]


def test_empty_experiment_fields_are_rejected():
    try:
        make_experiment().__class__(" ", "hypothesis", "prediction", "design", 1)
    except ValueError as error:
        assert "question" in str(error)
    else:
        raise AssertionError("Expected ValueError for an empty question")


def test_invalid_action_is_rejected_before_execution():
    engine = ExperimentEngine()
    try:
        engine.run(make_experiment(), None)
    except TypeError as error:
        assert "callable" in str(error)
    else:
        raise AssertionError("Expected TypeError for a non-callable action")


def test_custom_comparator_is_supported():
    engine = ExperimentEngine(comparator=lambda observed, expected: observed >= expected)
    result = engine.run(make_experiment(expected_result=4), lambda: 5)

    assert result.matched_prediction is True
