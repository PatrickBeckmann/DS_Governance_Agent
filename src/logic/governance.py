"""Governance logic for the data product marketplace.

Responsibilities:
  * validate ODPS, ODCS and OpenAPI documents with lightweight structural checks
  * check that a document may be published (no silent overwrite of a version)
  * publish a validated document as the active version of a data product,
    moving the previously active version of the same artifact into archive/
  * rebuild catalog.md, which shows the status and version of every artifact

Layout produced under data_products/:

    data_products/<product>/
        ODPS/active/   ODPS/archive/
        ODCS/active/   ODCS/archive/
        OpenAPI/active/ OpenAPI/archive/

Usage:
    python src/logic/governance.py check <product> <file>...
    python src/logic/governance.py publish <product> <file>
    python src/logic/governance.py catalog
"""

import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DATA_PRODUCTS = ROOT / "data_products"
VALID_STATUSES = {"proposed", "draft", "active", "deprecated", "retired"}
ARTIFACT_DIRS = {"ODPS": "ODPS", "ODCS": "ODCS", "OpenAPI": "OpenAPI"}


def load_document(path: Path) -> dict:
    """Load a YAML document, raising ValueError if it is not a mapping."""
    with path.open(encoding="utf-8") as handle:
        document = yaml.safe_load(handle)
    if not isinstance(document, dict):
        raise ValueError(f"{path.name}: expected a YAML mapping at the top level")
    return document


def detect_artifact(document: dict) -> str:
    """Return the artifact type: ODPS, ODCS or OpenAPI."""
    if document.get("kind") == "DataProduct":
        return "ODPS"
    if document.get("kind") == "DataContract":
        return "ODCS"
    if "openapi" in document:
        return "OpenAPI"
    raise ValueError("Unknown artifact type: expected ODPS (kind: DataProduct), ODCS (kind: DataContract) or OpenAPI")


def validate(document: dict, artifact: str) -> list[str]:
    """Return a list of problems. An empty list means the document passes."""
    problems: list[str] = []

    def require(condition: bool, message: str) -> None:
        if not condition:
            problems.append(message)

    if artifact == "ODPS":
        require(str(document.get("apiVersion", "")).startswith("v0."), "apiVersion must be an ODPS version (v0.x)")
        require(document.get("id"), "id is required")
        require(document.get("name"), "name is required")
        require(document.get("version"), "version is required (semantic version recommended)")
        require(document.get("status") in VALID_STATUSES, f"status must be one of {sorted(VALID_STATUSES)}")
        outputs = document.get("outputPorts") or []
        require(len(outputs) > 0, "at least one outputPort is required")
        for port in outputs:
            require(bool(port.get("name")) and bool(port.get("version")), f"outputPort {port!r} needs name and version")
    elif artifact == "ODCS":
        require(str(document.get("apiVersion", "")).startswith("v3."), "apiVersion must be an ODCS v3 version")
        require(document.get("id"), "id is required")
        require(document.get("version"), "version is required")
        require(document.get("status") in VALID_STATUSES, f"status must be one of {sorted(VALID_STATUSES)}")
        schema = document.get("schema") or []
        require(len(schema) > 0, "schema must list at least one object")
        for obj in schema:
            require(bool(obj.get("properties")), f"schema object {obj.get('name')!r} has no properties")
            primary = [p for p in obj.get("properties", []) if p.get("primaryKey")]
            require(len(primary) > 0, f"schema object {obj.get('name')!r} has no primaryKey")
    elif artifact == "OpenAPI":
        require(str(document.get("openapi", "")).startswith("3."), "openapi must be a 3.x version")
        require((document.get("info") or {}).get("version"), "info.version is required")
        require(bool(document.get("paths")), "paths must not be empty")
    return problems


def version_of(document: dict, artifact: str) -> str:
    """Return the version string used in the published filename."""
    if artifact == "OpenAPI":
        return str(document["info"]["version"])
    return str(document["version"])


def status_of(document: dict, artifact: str) -> str:
    """Return the status shown in the catalog."""
    if artifact == "OpenAPI":
        return "active"
    return str(document.get("status", "unknown"))


def target_name(document: dict, artifact: str, source: Path) -> tuple[str, str]:
    """Return (stem, version) used to name the published file."""
    # The stored name comes from the document, not from the source filename.
    if artifact == "ODCS":
        stem = str(document["name"])
    elif artifact == "ODPS":
        stem = "odps"
    else:
        stem = source.stem.split("-v")[0]
    return stem, version_of(document, artifact)


def check(product: str, source: Path) -> list[str]:
    """Return the reasons a file cannot be published. An empty list means it can.

    A document is rejected if it fails validation, or if it reuses an already
    published version with different content (the version must be bumped).
    """
    document = load_document(source)
    artifact = detect_artifact(document)
    problems = validate(document, artifact)
    if problems:
        return problems
    stem, version = target_name(document, artifact, source)
    active_dir = DATA_PRODUCTS / product / ARTIFACT_DIRS[artifact] / "active"
    target = active_dir / f"{stem}-v{version}.yaml"
    if target.exists() and target.read_bytes() != source.read_bytes():
        return [f"{target.name} is already published with different content; bump the version"]
    return []


def publish(product: str, source: Path) -> Path:
    """Validate ``source`` and make it the active version of ``product``.

    The previously active file for the same artifact is moved to archive/,
    so the history stays in the repository and in git.
    """
    document = load_document(source)
    artifact = detect_artifact(document)
    problems = validate(document, artifact)
    if problems:
        raise ValueError(f"{source.name} failed validation: " + "; ".join(problems))
    stem, version = target_name(document, artifact, source)
    base = DATA_PRODUCTS / product / ARTIFACT_DIRS[artifact]
    active_dir, archive_dir = base / "active", base / "archive"
    active_dir.mkdir(parents=True, exist_ok=True)
    archive_dir.mkdir(parents=True, exist_ok=True)

    target = active_dir / f"{stem}-v{version}.yaml"
    for old in active_dir.glob(f"{stem}-v*.yaml"):
        if old != target:  # republishing the same version just overwrites it
            shutil.move(str(old), archive_dir / old.name)

    shutil.copyfile(source, target)
    return target


def catalog_rows() -> list[dict]:
    """Collect one row per published artifact file, active or archived."""
    rows = []
    if not DATA_PRODUCTS.exists():
        return rows
    for product_dir in sorted(p for p in DATA_PRODUCTS.iterdir() if p.is_dir()):
        for artifact, folder in ARTIFACT_DIRS.items():
            for state in ("active", "archive"):
                for file in sorted((product_dir / folder / state).glob("*.yaml")):
                    document = load_document(file)
                    rows.append(
                        {
                            "product": product_dir.name,
                            "artifact": artifact,
                            "version": version_of(document, artifact),
                            "status": status_of(document, artifact) if state == "active" else "archived",
                            "location": file.relative_to(ROOT).as_posix(),
                        }
                    )
    return rows


def build_catalog() -> Path:
    """Write catalog.md with the active and archived versions of every product."""
    rows = catalog_rows()
    lines = [
        "# Data Product Catalog",
        "",
        "Generated by `src/logic/governance.py`. Do not edit by hand.",
        "",
        "| Product | Artifact | Version | Status | Location |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['product']} | {row['artifact']} | {row['version']} | {row['status']} | `{row['location']}` |"
        )
    if not rows:
        lines.append("| - | - | - | - | No data products published yet |")
    output = ROOT / "catalog.md"
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output


def main(argv: list[str]) -> int:
    if len(argv) >= 4 and argv[1] == "publish":
        try:
            target = publish(argv[2], Path(argv[3]))
        except ValueError as error:
            print(f"Rejected: {error}", file=sys.stderr)
            return 2
        print(f"Published {target.relative_to(ROOT).as_posix()}")
    elif len(argv) >= 4 and argv[1] == "check":
        failures = {}
        for file in argv[3:]:
            reasons = check(argv[2], Path(file))
            if reasons:
                failures[file] = reasons
            else:
                print(f"OK   {file}")
        for file, reasons in failures.items():
            print(f"FAIL {file}")
            for reason in reasons:
                print(f"    - {reason}")
        return 2 if failures else 0
    elif len(argv) == 2 and argv[1] == "catalog":
        print(f"Wrote {build_catalog().name}")
    else:
        print(__doc__)
        return 1
    build_catalog()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
