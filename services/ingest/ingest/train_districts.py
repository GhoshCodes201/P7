"""Train small district prediction models from Wikipedia text.

The model is intentionally small: a TF-IDF n-gram matrix plus a random forest
per target. Targets are labelled from the text with transparent keyword rules
(landscape, best season, crowd, budget). This is a pilot, not a trained
foundation model: the labels are weak and the architecture doc explains how
to replace them with reviewed labels.

Outputs:
  data/models/district_models.joblib
  data/models/district_model_metrics.json
and updates predictions/similar slugs in Postgres.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from ingest.config import settings

MODEL_VERSION = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def landscape_label(text: str) -> str | None:
    value = text.lower()
    scores = {
        "island": len(re.findall(r"\bislands?\b|\bandaman\b|\blakshadweep\b", value)),
        "coastal": len(
            re.findall(
                r"\bcoastal\b|\bcoast\b|\barabian sea\b|\bbay of bengal\b", value
            )
        ),
        "desert": len(re.findall(r"\bdesert\b|\bthar\b|\bkutch\b", value)),
        "hill": len(
            re.findall(
                r"\bhills?\b|\bmountains?\b|\bhimalaya\b|\bghats\b|\bfoothills?\b",
                value,
            )
        ),
        "plateau": len(
            re.findall(r"\bplateau\b|\bdeccan\b|\bchota nagpur\b|\bmalwa\b", value)
        ),
        "plain": len(
            re.findall(
                r"\bplains?\b|\balluvial\b|\bgangetic plain\b|\bdelta\b", value
            )
        ),
    }
    best = max(scores, key=scores.get)  # type: ignore[arg-type]
    return best if scores[best] else None


def best_month_label(text: str) -> str | None:
    value = text.lower()
    if "best time" not in value and "season" not in value:
        return None
    if "monsoon" in value and re.search(r"\b(june|july|august|september)\b", value):
        return "monsoon"
    if "october" in value and re.search(r"\b(march|november|february)\b", value):
        return "winter"
    if "summer" in value and re.search(r"\b(april|may|june)\b", value):
        return "summer"
    if "year-round" in value or "throughout the year" in value:
        return "all year"
    return None


def crowd_label(text: str) -> str | None:
    value = text.lower()
    if (
        "less crowded" in value
        or "quiet" in value
        or "serene" in value
        or "off-season" in value
    ):
        return "low"
    if "crowded" in value or "crowd" in value:
        return "high"
    if "moderate" in value:
        return "moderate"
    return None


def budget_label(text: str) -> str | None:
    value = text.lower()
    if "budget" in value or "affordable" in value or "cheap" in value:
        return "low"
    if "luxury" in value or "expensive" in value:
        return "high"
    if "moderate" in value:
        return "moderate"
    return None


TARGETS = {
    "landscape": landscape_label,
    "best_month": best_month_label,
    "crowd_level": crowd_label,
    "budget_band": budget_label,
}


async def collect() -> tuple[list[dict[str, Any]], list[str]]:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT slug, name, state, body, summary FROM districts "
                    "WHERE body IS NOT NULL ORDER BY id"
                )
            )
        ).all()
        data = [
            {
                "slug": row.slug,
                "name": row.name,
                "state": row.state,
                "text": row.body or row.summary or "",
            }
            for row in rows
        ]
    await engine.dispose()
    return data, [row["slug"] for row in data]


async def update_predictions(
    predictions: dict[str, dict[str, Any]],
    similar: dict[str, list[str]],
    model_version: str,
) -> None:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    payload = []
    async with session_factory() as session:
        rows = (
            await session.execute(text("SELECT slug FROM districts ORDER BY id"))
        ).all()
        for (slug,) in rows:
            pred = predictions.get(slug, {})
            payload.append(
                {
                    "slug": slug,
                    "landscape": pred.get("landscape"),
                    "landscape_confidence": pred.get("landscape_confidence"),
                    "best_month": pred.get("best_month"),
                    "best_month_confidence": pred.get("best_month_confidence"),
                    "crowd_level": pred.get("crowd_level"),
                    "crowd_confidence": pred.get("crowd_confidence"),
                    "budget_band": pred.get("budget_band"),
                    "budget_confidence": pred.get("budget_confidence"),
                    "similar_slugs": similar.get(slug, []),
                    "model_version": model_version,
                }
            )
        await session.execute(
            text(
                """
                UPDATE districts SET
                    landscape = :landscape,
                    landscape_confidence = :landscape_confidence,
                    best_month = :best_month,
                    best_month_confidence = :best_month_confidence,
                    crowd_level = :crowd_level,
                    crowd_confidence = :crowd_confidence,
                    budget_band = :budget_band,
                    budget_confidence = :budget_confidence,
                    similar_slugs = :similar_slugs,
                    model_version = :model_version,
                    updated_at = now()
                WHERE slug = :slug
                """
            ),
            payload,
        )
        await session.commit()
    await engine.dispose()


async def train(model_dir: Path) -> dict[str, Any]:
    data, slugs = await collect()
    if len(data) < 10:
        raise SystemExit(f"not enough district text ({len(data)} rows); run the ingest first")

    texts = [row["text"] for row in data]
    vectorizer = TfidfVectorizer(
        sublinear_tf=True,
        ngram_range=(1, 2),
        min_df=2,
        max_features=30000,
        strip_accents="unicode",
    )
    matrix = vectorizer.fit_transform(texts)

    models: dict[str, Any] = {}
    predictions: dict[str, dict[str, Any]] = {
        row["slug"]: {} for row in data
    }
    metrics: dict[str, Any] = {
        "model_version": MODEL_VERSION,
        "rows": len(data),
        "targets": {},
    }

    for target, labeler in TARGETS.items():
        labels = [labeler(row["text"]) for row in data]
        labeled = [index for index, label in enumerate(labels) if label is not None]
        entry: dict[str, Any] = {
            "labeled": len(labeled),
            "classes": dict(Counter(label for index, label in enumerate(labels) if index in labeled)),
            "trained": False,
        }
        if len(labeled) < 5 or len(set(labels[index] for index in labeled)) < 2:
            metrics["targets"][target] = entry
            continue
        indices = np.array(labeled)
        target_labels = np.array([labels[index] for index in labeled])
        try:
            x_train, x_test, y_train, y_test = train_test_split(
                matrix[indices],
                target_labels,
                test_size=0.2,
                random_state=7,
                stratify=target_labels,
            )
        except ValueError:
            x_train, x_test, y_train, y_test = train_test_split(
                matrix[indices], target_labels, test_size=0.2, random_state=7
            )
        if len(labeled) >= 30:
            model = RandomForestClassifier(
                n_estimators=200,
                min_samples_leaf=2,
                class_weight="balanced",
                random_state=7,
                n_jobs=-1,
            )
            entry["method"] = "random_forest"
        else:
            model = KNeighborsClassifier(
                n_neighbors=min(10, len(labeled)),
                weights="distance",
                metric="cosine",
            )
            entry["method"] = "knn"
        model.fit(x_train, y_train)
        predicted = model.predict(x_test)
        entry["accuracy"] = round(float(accuracy_score(y_test, predicted)), 4)
        entry["macro_f1"] = round(
            float(f1_score(y_test, predicted, average="macro", zero_division=0)), 4
        )
        all_pred = model.predict(matrix)
        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(matrix)
            confidence = probabilities.max(axis=1)
        else:
            confidence = np.ones(len(matrix))
        for index, row in enumerate(data):
            predictions[row["slug"]][target] = {
                "value": str(all_pred[index]),
                "confidence": round(float(confidence[index]), 4),
            }
        models[target] = model
        entry["trained"] = True
        metrics["targets"][target] = entry

    nn = NearestNeighbors(n_neighbors=min(6, len(data)), metric="cosine")
    nn.fit(matrix)
    _, neighbors = nn.kneighbors(matrix)
    similar = {
        row["slug"]: [slugs[neighbor] for neighbor in neighbors[index][1:6]]
        for index, row in enumerate(data)
    }

    flat_predictions: dict[str, dict[str, Any]] = {}
    for row in data:
        target_predictions = predictions[row["slug"]]
        flat_predictions[row["slug"]] = {
            "landscape": target_predictions.get("landscape", {}).get("value"),
            "landscape_confidence": target_predictions.get("landscape", {}).get(
                "confidence"
            ),
            "best_month": target_predictions.get("best_month", {}).get("value"),
            "best_month_confidence": target_predictions.get("best_month", {}).get(
                "confidence"
            ),
            "crowd_level": target_predictions.get("crowd_level", {}).get("value"),
            "crowd_confidence": target_predictions.get("crowd_level", {}).get(
                "confidence"
            ),
            "budget_band": target_predictions.get("budget_band", {}).get("value"),
            "budget_confidence": target_predictions.get("budget_band", {}).get(
                "confidence"
            ),
        }

    await update_predictions(flat_predictions, similar, MODEL_VERSION)

    model_dir.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model_version": MODEL_VERSION,
        "vectorizer": vectorizer,
        "models": models,
        "targets": list(TARGETS),
    }
    joblib.dump(artifact, model_dir / "district_models.joblib")
    metrics["similar_counts"] = {
        "with_similar": sum(1 for value in similar.values() if value),
        "total": len(similar),
    }
    (model_dir / "district_model_metrics.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )
    print(json.dumps(metrics, indent=2))
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train district prediction models")
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=None,
    )
    args = parser.parse_args()
    model_dir = args.model_dir or (
        Path("/data/models")
        if Path("/data").exists()
        else Path(__file__).resolve().parents[3] / "data/models"
    )
    import asyncio

    asyncio.run(train(model_dir))


if __name__ == "__main__":
    main()