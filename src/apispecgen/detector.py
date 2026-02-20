import os
import json
from apispecgen.models import DetectionResult


def detect_framework(project_path: str) -> DetectionResult | None:
    scores: dict[str, float] = {"flask": 0, "fastapi": 0, "express": 0, "crow": 0, "actix": 0, "spring": 0, "aspnet": 0}
    entry_files: dict[str, list[str]] = {"flask": [], "fastapi": [], "express": [], "crow": [], "actix": [], "spring": [], "aspnet": []}

    # Check manifest files
    pkg_json = os.path.join(project_path, "package.json")
    if os.path.isfile(pkg_json):
        try:
            with open(pkg_json) as f:
                data = json.load(f)
            deps = {}
            deps.update(data.get("dependencies", {}))
            deps.update(data.get("devDependencies", {}))
            if "express" in deps:
                scores["express"] += 3.0
        except (json.JSONDecodeError, OSError):
            pass

    # Check requirements.txt
    req_txt = os.path.join(project_path, "requirements.txt")
    if os.path.isfile(req_txt):
        try:
            with open(req_txt) as f:
                reqs = f.read().lower()
            if "fastapi" in reqs:
                scores["fastapi"] += 3.0
            if "flask" in reqs:
                scores["flask"] += 3.0
        except OSError:
            pass

    # Check pyproject.toml for dependencies
    pyproject = os.path.join(project_path, "pyproject.toml")
    if os.path.isfile(pyproject):
        try:
            with open(pyproject) as f:
                content = f.read().lower()
            if "fastapi" in content:
                scores["fastapi"] += 2.0
            if "flask" in content:
                scores["flask"] += 2.0
        except OSError:
            pass

    # Check Cargo.toml (Rust/Actix)
    cargo_toml = os.path.join(project_path, "Cargo.toml")
    if os.path.isfile(cargo_toml):
        try:
            with open(cargo_toml) as f:
                cargo_content = f.read().lower()
            if "actix-web" in cargo_content:
                scores["actix"] += 3.0
        except OSError:
            pass

    # Check pom.xml / build.gradle (Spring)
    for manifest in ("pom.xml", "build.gradle", "build.gradle.kts"):
        mpath = os.path.join(project_path, manifest)
        if os.path.isfile(mpath):
            try:
                with open(mpath) as f:
                    mcontent = f.read().lower()
                if "spring-boot" in mcontent or "springframework" in mcontent:
                    scores["spring"] += 3.0
            except OSError:
                pass

    # Check .csproj (ASP.NET)
    for root_item in os.listdir(project_path):
        if root_item.endswith(".csproj"):
            csproj_path = os.path.join(project_path, root_item)
            try:
                with open(csproj_path) as f:
                    csproj_content = f.read().lower()
                if "aspnetcore" in csproj_content or "microsoft.net" in csproj_content:
                    scores["aspnet"] += 3.0
            except OSError:
                pass

    # Scan source files for imports and patterns
    skip_dirs = {"node_modules", "venv", ".venv", "__pycache__", ".git", "dist", "build"}
    for root, dirs, filenames in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fname in filenames:
            filepath = os.path.join(root, fname)
            try:
                with open(filepath) as f:
                    content = f.read()
            except (OSError, UnicodeDecodeError):
                continue

            if fname.endswith(".py"):
                if "from fastapi" in content or "import fastapi" in content:
                    scores["fastapi"] += 2.0
                    entry_files["fastapi"].append(filepath)
                if "from flask" in content or "import flask" in content:
                    scores["flask"] += 2.0
                    entry_files["flask"].append(filepath)
                if "FastAPI()" in content:
                    scores["fastapi"] += 1.0
                if "Flask(__name__)" in content:
                    scores["flask"] += 1.0

            elif fname.endswith((".js", ".ts", ".mjs")):
                if "require(" in content and "express" in content:
                    scores["express"] += 2.0
                    entry_files["express"].append(filepath)
                elif "from " in content and "express" in content:
                    scores["express"] += 2.0
                    entry_files["express"].append(filepath)
                if "express()" in content:
                    scores["express"] += 1.0

            elif fname.endswith((".cpp", ".cc", ".cxx", ".h", ".hpp")):
                if "crow.h" in content or "crow_all.h" in content or "CROW_ROUTE" in content:
                    scores["crow"] += 3.0
                    entry_files["crow"].append(filepath)

            elif fname.endswith(".rs"):
                if "actix_web" in content or "actix-web" in content:
                    scores["actix"] += 3.0
                    entry_files["actix"].append(filepath)
                if "#[get(" in content or "#[post(" in content or "web::resource" in content:
                    scores["actix"] += 1.0

            elif fname.endswith(".java"):
                if "springframework" in content or "SpringBootApplication" in content:
                    scores["spring"] += 3.0
                    entry_files["spring"].append(filepath)
                if "GetMapping" in content or "PostMapping" in content or "RequestMapping" in content:
                    scores["spring"] += 1.0

            elif fname.endswith(".cs"):
                if "Microsoft.AspNetCore" in content or "WebApplication" in content:
                    scores["aspnet"] += 3.0
                    entry_files["aspnet"].append(filepath)
                if "MapGet" in content or "MapPost" in content or "[HttpGet" in content or "[ApiController]" in content:
                    scores["aspnet"] += 1.0

    # Find the winner
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return None

    lang_map = {"flask": "python", "fastapi": "python", "express": "javascript", "crow": "c++", "actix": "rust", "spring": "java", "aspnet": "c#"}
    language = lang_map.get(best, "unknown")
    total_possible = 6.0
    confidence = min(scores[best] / total_possible, 1.0)

    return DetectionResult(
        framework=best,
        language=language,
        confidence=confidence,
        entry_files=entry_files[best],
    )
