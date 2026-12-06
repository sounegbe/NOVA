# NOVA Research Laboratory

## Experiment lifecycle

The engine coordinates a nine-stage, evidence-led cycle:

1. **Question** — define what needs to be investigated.
2. **Hypothesis** — state a testable explanation.
3. **Prediction** — describe the expected observable result.
4. **Experiment design** — specify how the hypothesis will be tested.
5. **Action** — execute a supplied callable.
6. **Observation** — capture the action's returned value.
7. **Comparison** — compare the observation with the expected result.
8. **Conclusion** — state whether the observation supports the prediction.
9. **Model update** — store the experiment evidence in an inspectable mapping.

## Important boundary

The current `model` is a Python mapping that stores experiment evidence. It is
not a trained machine-learning model, does not infer new parameters, and does
not call an external AI provider. The engine is deterministic unless the
provided action or comparator is not.

## Failure behavior

If the action raises an `Exception`, the engine returns a failed
`ExperimentResult` with an error envelope shaped as `{"type": "message",
"message": "..."}`. The model is not updated for that failed run. Exceptions
that inherit directly from `BaseException`, such as `KeyboardInterrupt` and
`SystemExit`, are allowed to propagate.
