"""Erreurs structurées pour SiteGenAI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class SiteGenError(Exception):
    """Erreur structurée avec code, message, champ, numéro de ligne et auto-correction."""

    code: str
    message: str
    champ: str | None = None
    ligne: int | None = None
    correction_proposee: str | None = None
    ligne_corrigee: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
            "champ": self.champ,
            "ligne": self.ligne,
        }
        if self.correction_proposee:
            payload["correction_proposee"] = self.correction_proposee
        if self.ligne_corrigee:
            payload["ligne_corrigee"] = self.ligne_corrigee
        return {"erreur": payload}

    def __str__(self) -> str:
        loc = f" Ligne {self.ligne}" if self.ligne is not None else ""
        fld = f" [{self.champ}]" if self.champ else ""
        parts = [f"ERREUR [{self.code}]{loc}{fld} : {self.message}"]
        if self.correction_proposee:
            parts.append(f"Correction proposee : {self.correction_proposee}")
        if self.ligne_corrigee:
            parts.append(f"Ligne corrigee : {self.ligne_corrigee}")
        return "\n".join(parts)


class ParseError(SiteGenError):
    """Erreur levée lors du parsing ou de la validation d'une structure imbriquée."""

    categorie: str = "syntaxe"
    etape: str = "analyse"

    def conseil_contextuel(self) -> str:
        return self.correction_proposee or "Vérifiez l'indentation et la syntaxe du fichier source."


class FormulaError(SiteGenError):
    """Erreur levée lors de la validation ou de l'évaluation d'une formule Decimal."""

    categorie: str = "formule"
    etape: str = "calcul"

    def conseil_contextuel(self) -> str:
        return self.correction_proposee or "Utilisez uniquement des nombres, variables définies et opérateurs (+, -, *, /)."


class DeployError(SiteGenError):
    """Erreur levée lors de la préparation ou du déploiement Vercel."""

    categorie: str = "deploiement"
    etape: str = "publication"

    def conseil_contextuel(self) -> str:
        return self.correction_proposee or "Vérifiez le dossier généré, la base de données et les variables d'environnement."
