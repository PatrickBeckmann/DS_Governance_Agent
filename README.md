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
    │   ├── active/     customers-v1.0.0.yaml
    │   └── archive/
    └── OpenAPI/                  # OpenAPI 3.x (the output APIs)
        ├── active/     customers-api-v1.0.0.yaml
        └── archive/
```

`catalog.md` lists every published file with its artifact, version, status and location. It is generated, not edited by hand.

## How a document gets published

Product teams develop their contracts in the product repository, for example [DS_DP_Template](https://github.com/PatrickBeckmann/DS_DP_Template). The governance step then:

1. **Validates** the document: correct standard and version, required identifiers, a valid status, and at least one output or schema object.
2. **Publishes** it to `active/` under the name `<artifact>-v<version>.yaml`.
3. **Archives** the previously active version of the same artifact into `archive/`. Nothing is deleted, and git keeps the full history.
4. **Rebuilds** `catalog.md`.

Run it from the repository root:

```
python src/logic/governance.py publish DP_Template path/to/contract.yaml
python src/logic/governance.py catalog
```

A document that fails validation is rejected with a reason and nothing changes.

## Status meanings

The `status` field in each document decides what the catalog reports as supported:

| Status | Meaning |
| --- | --- |
| proposed, draft | Not yet supported for consumers |
| active | Supported and current |
| deprecated | Still works, but consumers should migrate |
| retired | No longer supported |

## Target agent workflow

This is the intended behaviour of the Governance Agent. The validation and publishing steps above are implemented. Triggering them from pull requests in the product repositories is not yet automated.

1. Watch pull requests in each data product repository.
2. Check that the contracts exist (ODPS, ODCS, and OpenAPI where an API is exposed).
3. Check that each one is compliant with its standard.
4. Publish the latest versions to `data_products/` and rebuild the catalog.
5. Report the result back on the pull request.

## Repository layout

```
DS_Governance_Agent/
├── data_products/    # published documentation (active and archived)
├── catalog.md        # generated overview of active and archived versions
├── configs/          # environment and configuration files
├── src/
│   ├── logic/governance.py   # validate, publish, catalog
│   ├── pipeline.py
│   └── components/
├── local/            # development-only artifacts
└── README.md
```
