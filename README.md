# DS Governance Agent

Azure Machine Learning project for the DKV AI platform.

## Scope

- Development and experimentation only. Production handover, CI/CD, deployment and monitoring are owned by the DKV AI & Insights team.
- Work happens in the assigned Azure ML development workspace.
- Request additional compute (GPU, larger instances, training clusters) from the DKV AI & Insights team.

## Project structure

```
ds-governance-agent/
├── configs/                  # Conda environments and configurable parameters
│   ├── conda_train.yaml
│   ├── conda_inference.yaml
│   └── config.yaml
├── src/                      # All production-related code
│   ├── pipeline.py           # AML pipeline orchestration only
│   ├── logic/                # Reusable implementation (preprocessing, features, training)
│   │   ├── preprocessing.py
│   │   ├── feature_engineering.py
│   │   └── training.py
│   └── components/           # One AML pipeline step per folder (thin wrappers)
│       ├── preprocess/
│       ├── train/
│       └── feature_engineering/
├── local/                    # Development-only artifacts, not used in pipelines
│   ├── notebooks/
│   ├── test_scripts/
│   ├── debug_runs/
│   ├── logs/
│   └── sample_data/
└── README.md
```

## Development guidelines

- **No hardcoded values.** Credentials, storage paths, environment settings and workspace information go into `configs/`, environment variables, or Azure Key Vault.
- **Keep code clean and documented.** Meaningful names, comments for complex logic, one clear responsibility per function.
- **Write modular code.** Put logic in `src/logic/`; keep `src/components/` and `src/pipeline.py` as lightweight wrappers.
- **Local artifacts stay local.** Do not commit large data files. Commit the scripts that acquire them instead.

## Getting started

1. Create the Conda environment from `configs/conda_train.yaml` (training) or `configs/conda_inference.yaml` (inference).
2. Set parameters in `configs/config.yaml`; provide secrets via environment variables or Key Vault.
3. Develop logic in `src/logic/`, test it locally from `local/test_scripts/`.
4. Wrap logic in a component under `src/components/<step>/` and wire it together in `src/pipeline.py`.

## Handover

When development is complete, the project is handed over to the DKV AI & Insights team for code review, CI/CD integration, testing, and deployment.
