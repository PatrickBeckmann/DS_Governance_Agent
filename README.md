# DS Governance Agent

Governance repository for the DKV data product marketplace. It holds the official documentation for every data product and its outputs, and shows which versions are active and supported.

## What lives here

Each data product gets one folder under `data_products/`, with its three artifact types. Every artifact has an `active/` folder (current versions) and an `archive/` folder (superseded versions):

```
data_products/
└── DP_Template/                  # one folder per data product
    ├── ODPS/                     # Open Data Product Standard v0.9.0 (the product itself)
    │   ├── active/     odps-v1.0.0.yaml
    │   └── archive/
    ├── ODCS/                     # Open Data Contract Standard v3.0.1 (the output datasets)
    │   ├── active/     customers-v1.0.1.yaml
    │   └── archive/
    └── OpenAPI/                  # OpenAPI 3.x (the output APIs)
        ├── active/     customers-api-v1.0.0.yaml
        └── archive/
```

`catalog.md` lists every published file with its artifact, version, status and location. It is generated, not edited by hand.

## How a document gets published

Product teams develop their contracts in the product repository, for example [DS_DP_Template](https://github.com/PatrickBeckmann/DS_DP_Template). The flow is:

1. **Pull request.** The product repository's *Validate contracts* workflow checks each contract against its standard (JSON Schema for ODPS and ODCS, the OpenAPI specification for APIs). It then runs `check`, which rejects a changed document that reuses an already published version.
2. **Merge to main.** The *Publish to governance* workflow runs `publish` for each contract. It validates the document, copies it to `active/` as `<artifact>-v<version>.yaml`, and moves the previously active version of the same artifact to `archive/`.
3. **Catalog.** `catalog.md` is rebuilt and committed with the change.

Nothing is deleted. Archived versions stay in `archive/`, and git keeps the full history.

The scripts can also be run by hand from the repository root:

```
python src/logic/governance.py check DP_Template path/to/contract.yaml
python src/logic/governance.py publish DP_Template path/to/contract.yaml
python src/logic/governance.py catalog
```

## Status meanings

The `status` field in each document decides what the catalog reports as supported:

| Status | Meaning |
| --- | --- |
| proposed, draft | Not yet supported for consumers |
| active | Supported and current |
| deprecated | Still works, but consumers should migrate |
| retired | No longer supported |

## Automation status

- **Done:** contract validation against the ODPS and ODCS JSON Schemas and the OpenAPI specification, version checks on every pull request, and publishing on merge to main (product repository workflows).
- **Open:** the `GOVERNANCE_TOKEN` secret must be created in the product repository. Branch protection should make the *Validate contracts* check required before merge.
- **Open:** reporting results as comments on pull requests, and checking for a contract in every product that exposes an output.

## Repository layout

```
DS_Governance_Agent/
├── data_products/    # published documentation (active and archived)
├── catalog.md        # generated overview of active and archived versions
├── configs/          # environment and configuration files
├── src/
│   ├── logic/governance.py   # check, publish, catalog
│   ├── pipeline.py
│   └── components/
├── local/            # development-only artifacts
└── README.md
```
