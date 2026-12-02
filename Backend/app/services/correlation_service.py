from collections import Counter
from typing import List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.user import Store
from app.schemas.ai import CorrelationResponse, RelatedIncidentItem


def find_related_incidents(
    db: Session,
    *,
    incident_id: Optional[int] = None,
    query_text: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 8,
) -> CorrelationResponse:
    """
    Uses TF-IDF vectorization + cosine similarity over historical incidents
    to detect duplicates, recurring equipment failures, and regional spikes.
    Always marks suspected root causes as requiring human confirmation.
    """
    all_incidents = db.query(Incident).order_by(Incident.reported_at.desc()).limit(250).all()
    if not all_incidents:
        return CorrelationResponse(
            incident_id=incident_id,
            related_incidents=[],
            cluster_detected=False,
            suspected_root_cause="Insufficient historical incident data.",
            requires_human_confirmation=True,
            recommended_investigation=["Continue logging incidents to build correlation baseline."],
        )

    target_inc = None
    if incident_id is not None:
        target_inc = next((i for i in all_incidents if i.id == incident_id), None)

    target_text = query_text or (
        f"{target_inc.title} {target_inc.description} {target_inc.category} {target_inc.subcategory}"
        if target_inc else ""
    )
    if not target_text.strip():
        target_text = category or "store maintenance incident"

    corpus = [
        f"{i.title} {i.description} {i.category} {i.subcategory} {i.store_area}"
        for i in all_incidents
    ]

    vectorizer = TfidfVectorizer(stop_words="english", max_features=500)
    matrix = vectorizer.fit_transform([target_text] + corpus)
    sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()

    store_names = {s.id: s.name for s in db.query(Store).all()}

    scored: List[tuple[float, Incident]] = []
    for idx, inc in enumerate(all_incidents):
        if target_inc and inc.id == target_inc.id:
            continue
        score = float(sims[idx])
        if target_inc and inc.category == target_inc.category:
            score = min(1.0, score + 0.15)
        if score >= 0.18:
            scored.append((score, inc))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:limit]

    related_items = [
        RelatedIncidentItem(
            incident_id=inc.id,
            incident_code=inc.incident_code,
            title=inc.title,
            store_id=inc.store_id,
            store_name=store_names.get(inc.store_id, f"Store #{inc.store_id}"),
            category=inc.category,
            subcategory=inc.subcategory,
            severity=inc.severity,
            status=inc.status,
            similarity_score=round(score, 3),
            reported_at=inc.reported_at,
        )
        for score, inc in top
    ]

    distinct_stores = len({r.store_id for r in related_items})
    cat_counts = Counter(r.category for r in related_items)
    dominant_cat = cat_counts.most_common(1)[0][0] if cat_counts else (category or "OPERATIONAL")
    cluster_detected = len(related_items) >= 3

    if cluster_detected and distinct_stores >= 2:
        suspected_rca = (
            f"Suspected cross-store {dominant_cat} pattern detected across {distinct_stores} stores "
            f"({len(related_items)} related incidents). Possible shared vendor batch, seasonal load, or firmware/equipment defect."
        )
    elif cluster_detected:
        suspected_rca = (
            f"Suspected recurring {dominant_cat} issue ({len(related_items)} similar incidents). "
            f"Possible incomplete prior repair or aging asset."
        )
    else:
        suspected_rca = "No major systemic cluster detected; isolated or low-frequency occurrence."

    recommendations = [
        "Human confirmation required before marking suspected root cause as established.",
        f"Audit recent {dominant_cat} maintenance logs and vendor SLA compliance.",
        "Check if affected assets share the same hardware model or power/network circuit.",
    ]

    return CorrelationResponse(
        incident_id=incident_id,
        related_incidents=related_items,
        cluster_detected=cluster_detected,
        suspected_root_cause=suspected_rca,
        requires_human_confirmation=True,
        recommended_investigation=recommendations,
    )
