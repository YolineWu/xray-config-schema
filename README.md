# xray-config-schema

English | [简体中文](./README.zh-CN.md)

A modular JSON Schema (Draft-07) repository for [Xray-core](https://github.com/XTLS/Xray-core) configuration files.

> **Status:** Initial top-level structure and modular placeholders. The root schema strictly validates top-level keys, while each module under `schemas/modules/` currently serves as a structural placeholder ready to be expanded progressively.

## Features

- **Modular source schemas** under `schemas/modules/` organized by Xray-core top-level configuration sections.
- **Single-file bundled schema** at `dist/xray-config.schema.json` with zero external `$ref` dependencies, ready for `$schema` URL consumption in editors and CI.
- **Zero-dependency Python tooling** (`scripts/bundle.py` and `scripts/validate.py`) with optional full Draft-07 meta-schema validation via `jsonschema`.
- **Example fixtures & GitHub Actions CI** verifying bundle freshness, `$ref` integrity, and valid/invalid configurations.

## Usage

### 1. Reference via `$schema` in your `config.json`

Using GitHub Raw:

```json
{
  "$schema": "https://raw.githubusercontent.com/YolineWu/xray-config-schema/main/dist/xray-config.schema.json",
  "log": {
    "loglevel": "warning"
  },
  "inbounds": [],
  "outbounds": []
}
```

Or using jsDelivr CDN:

```json
{
  "$schema": "https://cdn.jsdelivr.net/gh/YolineWu/xray-config-schema@main/dist/xray-config.schema.json"
}
```

### 2. Configure in VS Code (`settings.json`)

```json
{
  "json.schemas": [
    {
      "fileMatch": ["xray*.json", "**/xray/config.json"],
      "url": "https://raw.githubusercontent.com/YolineWu/xray-config-schema/main/dist/xray-config.schema.json"
    }
  ]
}
```

## Directory Structure

```text
xray-config-schema/
├── .github/workflows/validate.yml   # CI checks for bundle freshness & validation
├── dist/
│   └── xray-config.schema.json      # Self-contained bundled Draft-07 schema
├── examples/
│   ├── valid/                       # Configs expected to pass validation
│   └── invalid/                     # Configs expected to fail validation
├── schemas/
│   ├── xray-config.schema.json      # Modular root schema
│   └── modules/                     # Per-section module schemas
├── scripts/
│   ├── bundle.py                    # Bundles schemas/ into dist/xray-config.schema.json
│   └── validate.py                  # Validates JSON, $refs, bundle, and examples
├── LICENSE
├── README.md
└── README.zh-CN.md
```

## Module Coverage Roadmap

| Top-level Key         | Module File                                     | Current Status                                  |
| --------------------- | ----------------------------------------------- | ----------------------------------------------- |
| `env`                 | `schemas/modules/env.schema.json`               | Placeholder (`object` of `string` values)       |
| `log`                 | `schemas/modules/log.schema.json`               | Placeholder (`object`)                          |
| `api`                 | `schemas/modules/api.schema.json`               | Placeholder (`object`)                          |
| `dns`                 | `schemas/modules/dns.schema.json`               | Placeholder (`object`)                          |
| `routing`             | `schemas/modules/routing.schema.json`           | Placeholder (`object`)                          |
| `policy`              | `schemas/modules/policy.schema.json`            | Placeholder (`object`)                          |
| `inbounds`            | `schemas/modules/inbounds.schema.json`          | Placeholder (`array` of `object`)               |
| `outbounds`           | `schemas/modules/outbounds.schema.json`         | Placeholder (`array` of `object`)               |
| `transport`           | `schemas/modules/transport.schema.json`         | Placeholder (`object`, deprecated in Xray-core) |
| `stats`               | `schemas/modules/stats.schema.json`             | Placeholder (`object`)                          |
| `reverse`             | `schemas/modules/reverse.schema.json`           | Placeholder (`object`)                          |
| `fakedns` / `fakeDns` | `schemas/modules/fakedns.schema.json`           | Placeholder (`object` or `array` of `object`)   |
| `metrics`             | `schemas/modules/metrics.schema.json`           | Placeholder (`object`)                          |
| `observatory`         | `schemas/modules/observatory.schema.json`       | Placeholder (`object`)                          |
| `burstObservatory`    | `schemas/modules/burst-observatory.schema.json` | Placeholder (`object`)                          |
| `geodata`             | `schemas/modules/geodata.schema.json`           | Placeholder (`object`)                          |
| `version`             | `schemas/modules/version.schema.json`           | Placeholder (`object`)                          |

## Local Development

Bundle the modular schemas into `dist/xray-config.schema.json`:

```bash
python3 scripts/bundle.py
```

Check whether `dist/xray-config.schema.json` is up to date:

```bash
python3 scripts/bundle.py --check
```

Validate all JSON files, local `$ref` links, bundle freshness, and examples:

```bash
python3 scripts/validate.py
```

For full Draft-07 meta-schema checks (as enforced in CI), install `jsonschema` and run:

```bash
pip install jsonschema
python3 scripts/validate.py --strict
```

## License

This project is licensed under the [MIT License](./LICENSE).
