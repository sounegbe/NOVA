"""A deterministic engine for NOVA's Research Laboratory experiment cycle.

The engine coordinates an experiment; it does not train a machine-learning
model. Its model is an explicit, inspectable knowledge store updated from
completed observations.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, MutableMapping


STAGES = (
    "QUESTION",
    "HYPOTHESIS",
    "PREDICTION",
    "EXPERIMENT DESIGN",
    "ACTION",
    "OBSERVATION",
    "COMPARISON",
    "CONCLUSION",
    "MODEL UPDATE",
)


@dataclass(frozen=True, slots=True)
class Experiment:
    """A fully specified experiment to be executed by the engine."""

    question: str
    hypothesis: str
    prediction: str
    design: str
    expected_result: Any

    def __post_init__(self) -> None:
        for name in ("question", "hypothesis", "prediction", "design"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class ExperimentResult:
    """Immutable report describing one experiment execution."""

    status: str
    stages_completed: tuple[str, ...]
    observed_result: Any = None
    matched_prediction: bool | None = None
    conclusion: str | None = None
    error: Mapping[str, str] | None = None
    model_updated: bool = False

    @property
    def successful(self) -> bool:
        return self.status == "completed"


class ExperimentEngine:
    """Run experiments and update an inspectable knowledge store."""

    def __init__(
        self,
        model: MutableMapping[str, dict[str, Any]] | None = None,
        comparator: Callable[[Any, Any], bool] | None = None,
    ) -> None:
        self.model = model if model is not None else {}
        self.comparator = comparator or (lambda observed, expected: observed == expected)
        self.history: list[ExperimentResult] = []

    @staticmethod
    def _message_error(error: Exception) -> dict[str, str]:
        """Return the stable message envelope used by NOVA's response layer."""
        return {"type": "message", "message": str(error) or error.__class__.__name__}

    def run(
        self,
        experiment: Experiment,
        action: Callable[[], Any],
    ) -> ExperimentResult:
        """Execute an experiment and record each completed stage.

        Action failures are returned as structured results. System-exiting
        exceptions (for example KeyboardInterrupt and SystemExit) are not
        swallowed because only ``Exception`` is caught.
        """
        if not isinstance(experiment, Experiment):
            raise TypeError("experiment must be an Experiment instance")
        if not callable(action):
            raise TypeError("action must be callable")

        completed: list[str] = list(STAGES[:4])
        try:
            observed = action()
        except Exception as exc:
            completed.append("ACTION")
            result = ExperimentResult(
                status="failed",
                stages_completed=tuple(completed),
                error=self._message_error(exc),
            )
            self.history.append(result)
            return result

        completed.extend(("ACTION", "OBSERVATION"))
        matched = bool(self.comparator(observed, experiment.expected_result))
        completed.append("COMPARISON")
        conclusion = (
            "The observation supports the prediction."
            if matched
            else "The observation does not support the prediction."
        )
        completed.append("CONCLUSION")

        self.model[experiment.question] = {
            "hypothesis": experiment.hypothesis,
            "prediction": experiment.prediction,
            "expected_result": experiment.expected_result,
            "observed_result": observed,
            "matched_prediction": matched,
            "conclusion": conclusion,
        }
        completed.append("MODEL UPDATE")

        result = ExperimentResult(
            status="completed",
            stages_completed=tuple(completed),
            observed_result=observed,
            matched_prediction=matched,
            conclusion=conclusion,
            model_updated=True,
        )
        self.history.append(result)
        return result
