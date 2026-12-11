# xray-config-schema

[English](./README.md) | 简体中文

一个面向 [Xray-core](https://github.com/XTLS/Xray-core) 配置文件的模块化 JSON Schema（Draft-07）仓库。

> **当前状态：** 顶层结构与模块化占位定义初版。根 Schema 已严格约束顶层配置字段，`schemas/modules/` 下的各模块目前为结构占位定义，便于后续逐步补全细粒度字段。

## 特性

- **模块化源码结构**：在 `schemas/modules/` 中按 Xray-core 顶层配置模块拆分维护。
- **单文件打包产物**：提供自包含的 `dist/xray-config.schema.json`，无外部 `$ref` 依赖，可直接通过 `$schema` URL 在编辑器或 CI 中引用。
- **零外部依赖的 Python 脚本**：`scripts/bundle.py` 与 `scripts/validate.py` 仅使用 Python 3 标准库即可运行；安装 `jsonschema` 后可开启完整 Draft-07 Meta-Schema 校验。
- **示例测试与 GitHub Actions CI**：自动校验打包产物同步状态、`$ref` 引用有效性以及正反配置示例。

## 使用方法

### 1. 在 `config.json` 中通过 `$schema` 引用

使用 GitHub Raw 地址：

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

或使用 jsDelivr CDN 地址：

```json
{
  "$schema": "https://cdn.jsdelivr.net/gh/YolineWu/xray-config-schema@main/dist/xray-config.schema.json"
}
```

### 2. 在 VS Code 中配置（`settings.json`）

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

## 目录结构

```text
xray-config-schema/
├── .github/workflows/validate.yml   # CI 自动校验打包与示例测试
├── dist/
│   └── xray-config.schema.json      # 打包后的单文件 Draft-07 Schema
├── examples/
│   ├── valid/                       # 预期校验通过的配置示例
│   └── invalid/                     # 预期校验失败的配置示例
├── schemas/
│   ├── xray-config.schema.json      # 模块化根 Schema
│   └── modules/                     # 按顶层字段拆分的模块 Schema
├── scripts/
│   ├── bundle.py                    # 将 schemas/ 打包为 dist/xray-config.schema.json
│   └── validate.py                  # 校验 JSON 语法、$ref、打包同步与示例
├── LICENSE
├── README.md
└── README.zh-CN.md
```

## 模块覆盖路线图

| 顶层字段              | 模块文件                                        | 当前状态                                 |
| --------------------- | ----------------------------------------------- | ---------------------------------------- |
| `env`                 | `schemas/modules/env.schema.json`               | 占位定义（值为 `string` 的 `object`）    |
| `log`                 | `schemas/modules/log.schema.json`               | 占位定义（`object`）                     |
| `api`                 | `schemas/modules/api.schema.json`               | 占位定义（`object`）                     |
| `dns`                 | `schemas/modules/dns.schema.json`               | 占位定义（`object`）                     |
| `routing`             | `schemas/modules/routing.schema.json`           | 占位定义（`object`）                     |
| `policy`              | `schemas/modules/policy.schema.json`            | 占位定义（`object`）                     |
| `inbounds`            | `schemas/modules/inbounds.schema.json`          | 占位定义（`object` 数组）                |
| `outbounds`           | `schemas/modules/outbounds.schema.json`         | 占位定义（`object` 数组）                |
| `transport`           | `schemas/modules/transport.schema.json`         | 占位定义（`object`，Xray-core 中已弃用） |
| `stats`               | `schemas/modules/stats.schema.json`             | 占位定义（`object`）                     |
| `reverse`             | `schemas/modules/reverse.schema.json`           | 占位定义（`object`）                     |
| `fakedns` / `fakeDns` | `schemas/modules/fakedns.schema.json`           | 占位定义（`object` 或 `object` 数组）    |
| `metrics`             | `schemas/modules/metrics.schema.json`           | 占位定义（`object`）                     |
| `observatory`         | `schemas/modules/observatory.schema.json`       | 占位定义（`object`）                     |
| `burstObservatory`    | `schemas/modules/burst-observatory.schema.json` | 占位定义（`object`）                     |
| `geodata`             | `schemas/modules/geodata.schema.json`           | 占位定义（`object`）                     |
| `version`             | `schemas/modules/version.schema.json`           | 占位定义（`object`）                     |

## 本地开发

将模块化 Schema 打包生成 `dist/xray-config.schema.json`：

```bash
python3 scripts/bundle.py
```

检查 `dist/xray-config.schema.json` 是否为最新：

```bash
python3 scripts/bundle.py --check
```

校验所有 JSON 文件、本地 `$ref` 引用、打包同步状态及示例配置：

```bash
python3 scripts/validate.py
```

如需运行与 CI 一致的完整 Draft-07 Meta-Schema 校验，可安装 `jsonschema` 后执行：

```bash
pip install jsonschema
python3 scripts/validate.py --strict
```

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源。
