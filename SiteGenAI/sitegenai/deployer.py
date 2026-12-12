"""Système de déploiement automatique vers Vercel (CLI Vercel ou API REST v13)."""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .errors import DeployError

_BINARY_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff2", ".woff"}


def _collect_project_files(project_dir: Path) -> list[dict[str, str]]:
    """Collecte les fichiers texte et binaires du projet pour l'API Vercel Deployments v13."""
    files: list[dict[str, str]] = []
    skip_dirs = {"__pycache__", ".git", ".venv", "venv", "node_modules", "data", ".vercel", "staticfiles"}
    for path in sorted(project_dir.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(project_dir)
        if any(p in skip_dirs for p in rel.parts):
            continue
        if path.name in (".env", ".DS_Store"):
            continue
        if path.suffix.lower() in _BINARY_EXTENSIONS:
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            files.append({"file": rel.as_posix(), "data": b64, "encoding": "base64"})
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            files.append({"file": rel.as_posix(), "data": b64, "encoding": "base64"})
            continue
        files.append({"file": rel.as_posix(), "data": content})
    return files


def _has_configured_database_url(project_dir: Path) -> bool:
    """Vérifie qu'une base persistante DATABASE_URL est configurée en environnement ou dans .env."""
    if os.environ.get("DATABASE_URL", "").strip():
        return True
    env_file = project_dir / ".env"
    if env_file.exists():
        for raw_line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            if key.strip() == "DATABASE_URL" and val.strip().strip('"').strip("'"):
                return True
    return False


def deployer_vercel_api(
    project_dir: Path,
    token: str,
    project_name: str | None = None,
    prod: bool = True,
) -> dict[str, Any]:
    """Déploie directement via l'API REST Vercel v13 sans nécessiter Node/CLI Vercel."""
    clean_name = re.sub(r"[^a-z0-9-]+", "-", (project_name or project_dir.name).lower()).strip("-") or "sitegenai-app"
    files = _collect_project_files(project_dir)
    if not files:
        raise DeployError("DEPLOY_VIDE", "Aucun fichier à déployer dans le dossier cible.")

    payload: dict[str, Any] = {
        "name": clean_name,
        "files": files,
        "projectSettings": {"framework": None},
    }
    if prod:
        payload["target"] = "production"

    req = urllib.request.Request(
        "https://api.vercel.com/v13/deployments",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            url = data.get("url", "")
            if url and not url.startswith("http"):
                url = f"https://{url}"
            return {
                "ok": True,
                "method": "vercel_rest_api",
                "deployment_id": data.get("id", ""),
                "url": url,
                "ready_state": data.get("readyState", "QUEUED"),
            }
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise DeployError("DEPLOY_VERCEL_ERREUR", f"Échec API Vercel ({exc.code}): {err_body}") from exc
    except Exception as exc:
        raise DeployError("DEPLOY_VERCEL_ERREUR", f"Erreur réseau lors du déploiement Vercel: {exc}") from exc


def deployer_vercel(
    project_dir: str | Path,
    prod: bool = True,
    project_name: str | None = None,
    token: str | None = None,
    allow_ephemeral: bool = False,
) -> dict[str, Any]:
    """Déploie automatiquement le projet généré sur Vercel (CLI via env VERCEL_TOKEN ou API REST)."""
    proj = Path(project_dir).resolve()
    if not (proj / "vercel.json").exists() or not (proj / "api" / "index.py").exists():
        raise DeployError(
            "PROJET_NON_PRET",
            f"Les fichiers Vercel ('vercel.json', 'api/index.py') sont absents de {proj}. Générez d'abord le projet.",
        )

    if not allow_ephemeral and not _has_configured_database_url(proj):
        raise DeployError(
            "DATABASE_URL_MANQUANTE",
            "DATABASE_URL (PostgreSQL) est requis avant de déployer sur Vercel pour éviter la perte des données. Définissez DATABASE_URL ou passez --allow-ephemeral pour une démo.",
        )

    vercel_token = (token if token is not None else os.environ.get("VERCEL_TOKEN", "")).strip()
    vercel_bin = shutil.which("vercel")

    if vercel_bin:
        cmd = [vercel_bin, "--yes"]
        if prod:
            cmd.append("--prod")
        if project_name:
            cmd.extend(["--name", project_name])
        env = os.environ.copy()
        if vercel_token:
            env["VERCEL_TOKEN"] = vercel_token
        proc = subprocess.run(cmd, cwd=str(proj), env=env, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise DeployError(
                "DEPLOY_VERCEL_CLI_ERREUR",
                (proc.stderr or proc.stdout or "Échec de la commande vercel.").strip(),
            )
        urls = re.findall(r"https://[^\s]+", proc.stdout or "")
        return {
            "ok": True,
            "method": "vercel_cli",
            "url": urls[-1] if urls else "",
            "logs": (proc.stdout or "").strip(),
        }

    if vercel_token:
        return deployer_vercel_api(proj, token=vercel_token, project_name=project_name, prod=prod)

    raise DeployError(
        "VERCEL_NON_CONFIGURE",
        "Définissez VERCEL_TOKEN dans l'environnement ou installez la CLI Vercel (`npm i -g vercel` puis `vercel login`) pour déployer automatiquement.",
    )
