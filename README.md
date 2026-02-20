# apispecgen

Auto-detect web framework and generate API specification from source code — no annotations or configuration required.

## Features

- **Auto-detection** — scans project files to identify the framework automatically
- **Multiple output formats** — OpenAPI (YAML/JSON), CSV, and Excel (.xlsx)
- **Excel output** — summary sheet + per-endpoint detail sheets with colored method badges

## Supported Frameworks

| Framework | Language | Detection Source |
|-----------|----------|-----------------|
| FastAPI | Python | `requirements.txt`, imports |
| Flask | Python | `requirements.txt`, imports |
| Express | JavaScript/TypeScript | `package.json`, imports |
| Spring Boot | Java | `pom.xml`, `build.gradle`, annotations |
| ASP.NET Core | C# | `.csproj`, Minimal API & Controller style |
| Actix-web | Rust | `Cargo.toml`, `#[get/post/...]` macros |
| Crow | C++ | `CROW_ROUTE` macros |

## Installation

```bash
pip install apispecgen

# For Excel output
pip install apispecgen[excel]

# For Express (JavaScript) projects
pip install apispecgen[express]
```

## Usage

```bash
# Auto-detect framework and output OpenAPI YAML to stdout
apispecgen ./my-project

# Save to file
apispecgen ./my-project -o api_spec.yaml

# Choose output format
apispecgen ./my-project -f json -o api_spec.json
apispecgen ./my-project -f csv  -o api_spec.csv
apispecgen ./my-project -f excel -o api_spec.xlsx

# Force a specific framework (skip auto-detection)
apispecgen ./my-project -F spring -f excel

# Set API title and version
apispecgen ./my-project --title "My API" --version "1.0.0"

# Show detected framework and route count
apispecgen ./my-project --verbose
```

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `-f`, `--format` | `yaml` | Output format: `yaml`, `json`, `csv`, `excel` |
| `-o`, `--output` | stdout | Output file path |
| `-F`, `--framework` | auto | Force framework (see aliases below) |
| `--title` | folder name | API title |
| `--version` | `0.1.0` | API version |
| `--verbose` | off | Print detection info and route count to stderr |

### Framework aliases (`-F`)

| Input | Resolves to |
|-------|-------------|
| `flask` | Flask |
| `fastapi`, `fast-api` | FastAPI |
| `express`, `expressjs`, `express.js` | Express |
| `spring`, `spring-boot`, `springboot` | Spring Boot |
| `aspnet`, `asp.net`, `asp-net`, `aspnetcore` | ASP.NET Core |
| `actix`, `actix-web`, `actix_web` | Actix-web |
| `crow` | Crow |

All aliases are **case-insensitive** (`Spring-Boot`, `FLASK`, `Express.js` all work).

## Output Formats

### OpenAPI YAML / JSON

Standard OpenAPI 3.0 spec — compatible with Swagger UI, Redoc, Postman, etc.

```bash
apispecgen ./my-project -f yaml -o openapi.yaml
```

### Excel

Generates a styled `.xlsx` file:
- **Summary** sheet — all endpoints in one table with colored HTTP method badges
- **Per-endpoint sheets** — General Info, Path Parameters, Query Parameters, Request Body, Response

```bash
apispecgen ./my-project -f excel -o api_spec.xlsx
```

> Requires `openpyxl`: `pip install openpyxl` or `pip install apispecgen[excel]`

### CSV

Flat summary table: `#`, `Method`, `Path`, `Summary`, `Status`, `Tags`

```bash
apispecgen ./my-project -f csv -o api_spec.csv
```

## Examples

```bash
# Spring Boot project
apispecgen ./spring-app -F spring -f excel -o docs/api.xlsx

# FastAPI with verbose output
apispecgen ./fastapi-app --verbose

# ASP.NET Core — auto-detected from .csproj
apispecgen ./dotnet-app -f yaml -o openapi.yaml

# Actix-web Rust project (using alias)
apispecgen ./actix-app -F actix-web -f json

# Express.js using alias
apispecgen ./node-app -F express.js -f yaml
```

## Development

```bash
git clone https://github.com/yourname/apispecgen
cd apispecgen
pip install -e ".[dev,excel]"
pytest
```
