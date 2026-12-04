"""Azure ML pipeline definition.

Orchestration only: defines steps, connects inputs/outputs and schedules runs.
Business logic lives in src/logic/.
"""


def build_pipeline():
    """Define and return the AML pipeline. Steps are added as components are built."""
    raise NotImplementedError("Pipeline steps not yet defined.")


if __name__ == "__main__":
    build_pipeline()
