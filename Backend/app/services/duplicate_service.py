from datetime import timezone
from typing import List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.user import Store


def detect_duplicate_incidents(
    db: Session,
    *,
    store_id: Optional[int] = None,
    hours_window: int = 72,
    min_similarity: float = 0.45,
) -> List[dict]:
    """
    Identifies suspected duplicate incident pairs matching:
      - Same store_id
      - Same category
      - Similar store_area & description (TF-IDF cosine similarity)
      - Reported within `hours_window` hours of each other
    Never auto-deletes; returns candidates for Store Manager / Admin review.
    """
    q = db.query(Incident).order_by(Incident.reported_at.asc())
    if store_id is not None:
        q = q.filter(Incident.store_id == store_id)
    incidents = q.all()
    if len(incidents) < 2:
        return []

    store_names = {s.id: s.name for s in db.query(Store).all()}
    corpus = [f"{i.title} {i.description} {i.store_area} {i.subcategory}" for i in incidents]
    vec = TfidfVectorizer(stop_words="english", max_features=400)
    matrix = vec.fit_transform(corpus)
    sim_matrix = cosine_similarity(matrix)

    candidates: List[dict] = []
    seen_duplicates = set()

    for idx_a in range(len(incidents)):
        orig = incidents[idx_a]
        t_a = orig.reported_at.replace(tzinfo=timezone.utc) if orig.reported_at.tzinfo is None else orig.reported_at

        for idx_b in range(idx_a + 1, len(incidents)):
            dup = incidents[idx_b]
            if dup.id in seen_duplicates:
                continue
            if orig.store_id != dup.store_id or orig.category != dup.category:
                continue

            t_b = dup.reported_at.replace(tzinfo=timezone.utc) if dup.reported_at.tzinfo is None else dup.reported_at
            diff_hours = abs((t_b - t_a).total_seconds()) / 3600.0
            if diff_hours > hours_window:
                continue

            text_sim = float(sim_matrix[idx_a, idx_b])
            area_match = orig.store_area.strip().lower() == dup.store_area.strip().lower()
            score = min(1.0, text_sim + (0.15 if area_match else 0.0))

            if score >= min_similarity:
                seen_duplicates.add(dup.id)
                reasons = [
                    f"Same store ({store_names.get(orig.store_id, orig.store_id)})",
                    f"Same category ({orig.category})",
                    f"Reported {diff_hours:.1f}h apart",
                ]
                if area_match:
                    reasons.append(f"Matching location ({orig.store_area})")

                candidates.append({
                    "original_id": orig.id,
                    "original_code": orig.incident_code,
                    "original_title": orig.title,
                    "original_status": orig.status,
                    "original_reported_at": orig.reported_at,
                    "duplicate_id": dup.id,
                    "duplicate_code": dup.incident_code,
                    "duplicate_title": dup.title,
                    "duplicate_status": dup.status,
                    "duplicate_reported_at": dup.reported_at,
                    "store_id": orig.store_id,
                    "store_name": store_names.get(orig.store_id, f"Store #{orig.store_id}"),
                    "category": orig.category,
                    "store_area": dup.store_area,
                    "similarity_score": round(score, 3),
                    "reasons": reasons,
                })

    candidates.sort(key=lambda c: c["similarity_score"], reverse=True)
    return candidates
