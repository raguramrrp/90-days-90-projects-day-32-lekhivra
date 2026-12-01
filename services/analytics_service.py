"""Database-backed analytics and KPI computation for LEKHIVRA."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from database.models import CorrectionHistory, Document, get_session_factory, utc_now


def compute_dashboard_kpis(db_path: Optional[Path] = None) -> dict[str, Any]:
    """Compute real overview & analytics KPIs exclusively from SQLite records."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        docs = session.query(Document).all()
        correction_events = session.query(CorrectionHistory).count()

    total_docs = len(docs)
    total_pages = sum(d.page_count or 0 for d in docs)
    successful_docs = sum(1 for d in docs if d.status in ("Completed", "Completed with warnings"))
    failed_docs = sum(1 for d in docs if d.status == "Failed")
    durations = [d.processing_time_sec for d in docs if d.processing_time_sec is not None]
    avg_time = round(sum(durations) / len(durations), 2) if durations else 0.0
    corrected_docs = sum(1 for d in docs if d.is_corrected)

    # Real period comparison (last 7 days vs prior 7 days) only when both periods have data
    now = utc_now()
    cur_start = now - timedelta(days=7)
    prev_start = now - timedelta(days=14)
    cur_docs = [d for d in docs if d.uploaded_at and d.uploaded_at >= cur_start]
    prev_docs = [d for d in docs if d.uploaded_at and prev_start <= d.uploaded_at < cur_start]

    def pct_delta(cur_val: float, prev_val: float) -> Optional[float]:
        if prev_val <= 0:
            return None
        return round(((cur_val - prev_val) / prev_val) * 100.0, 1)

    cur_pages = sum(d.page_count or 0 for d in cur_docs)
    prev_pages = sum(d.page_count or 0 for d in prev_docs)
    cur_ok = sum(1 for d in cur_docs if d.status in ("Completed", "Completed with warnings"))
    prev_ok = sum(1 for d in prev_docs if d.status in ("Completed", "Completed with warnings"))
    cur_durs = [d.processing_time_sec for d in cur_docs if d.processing_time_sec is not None]
    prev_durs = [d.processing_time_sec for d in prev_docs if d.processing_time_sec is not None]
    cur_avg = (sum(cur_durs) / len(cur_durs)) if cur_durs else 0.0
    prev_avg = (sum(prev_durs) / len(prev_durs)) if prev_durs else 0.0

    return {
        "total_documents": total_docs,
        "pages_processed": total_pages,
        "successful_jobs": successful_docs,
        "failed_jobs": failed_docs,
        "avg_processing_time_sec": avg_time,
        "corrected_documents": corrected_docs,
        "manual_correction_events": correction_events,
        "deltas": {
            "documents": pct_delta(len(cur_docs), len(prev_docs)),
            "pages": pct_delta(cur_pages, prev_pages),
            "successful": pct_delta(cur_ok, prev_ok),
            "avg_time": pct_delta(cur_avg, prev_avg) if cur_durs and prev_durs else None,
        },
    }


def get_processing_trend_df(
    days: int = 7,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Build daily processed vs corrected document counts from real DB records."""
    now = utc_now().date()
    if start_date and end_date:
        s_date = start_date.date() if isinstance(start_date, datetime) else start_date
        e_date = end_date.date() if isinstance(end_date, datetime) else end_date
    else:
        e_date = now
        s_date = now - timedelta(days=max(1, days - 1))

    date_index = pd.date_range(start=s_date, end=e_date, freq="D")
    df = pd.DataFrame({"date": date_index})
    df["date_str"] = df["date"].dt.strftime("%a %d" if len(date_index) <= 10 else "%b %d")
    df["processed"] = 0
    df["corrected"] = 0

    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        docs = session.query(Document).all()
        corrections = session.query(CorrectionHistory).all()

    proc_counts: dict[Any, int] = {}
    for d in docs:
        dt = (d.processed_at or d.uploaded_at)
        if dt:
            day_key = dt.date()
            if s_date <= day_key <= e_date:
                proc_counts[day_key] = proc_counts.get(day_key, 0) + 1

    corr_counts: dict[Any, set[int]] = {}
    for c in corrections:
        if c.created_at:
            day_key = c.created_at.date()
            if s_date <= day_key <= e_date:
                corr_counts.setdefault(day_key, set()).add(c.document_id)

    # Also include documents flagged corrected without correction log rows (if any)
    for d in docs:
        if d.is_corrected:
            dt = d.updated_at or d.processed_at or d.uploaded_at
            if dt:
                day_key = dt.date()
                if s_date <= day_key <= e_date:
                    corr_counts.setdefault(day_key, set()).add(d.id)

    df["processed"] = df["date"].dt.date.map(lambda dt: proc_counts.get(dt, 0))
    df["corrected"] = df["date"].dt.date.map(lambda dt: len(corr_counts.get(dt, set())))
    return df


def get_analytics_breakdowns(
    days: Optional[int] = 30,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db_path: Optional[Path] = None,
) -> dict[str, pd.DataFrame]:
    """Return DataFrames for category distribution, status breakdown, duration, and correction activity."""
    now = utc_now()
    if start_date and end_date:
        s_dt = datetime.combine(start_date.date() if isinstance(start_date, datetime) else start_date, datetime.min.time())
        e_dt = datetime.combine(end_date.date() if isinstance(end_date, datetime) else end_date, datetime.max.time())
    elif days is not None:
        e_dt = now
        s_dt = now - timedelta(days=days)
    else:
        s_dt = None
        e_dt = None

    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        doc_q = session.query(Document)
        corr_q = session.query(CorrectionHistory)
        if s_dt and e_dt:
            doc_q = doc_q.filter(Document.uploaded_at >= s_dt, Document.uploaded_at <= e_dt)
            corr_q = corr_q.filter(CorrectionHistory.created_at >= s_dt, CorrectionHistory.created_at <= e_dt)
        docs = doc_q.all()
        corrections = corr_q.all()

    if not docs:
        empty = pd.DataFrame()
        return {
            "filtered_docs": empty,
            "categories": empty,
            "statuses": empty,
            "durations": empty,
            "corrections": empty,
        }

    docs_df = pd.DataFrame(
        [
            {
                "id": d.id,
                "filename": d.filename,
                "category": d.category,
                "status": d.status,
                "page_count": d.page_count,
                "processing_time_sec": d.processing_time_sec,
                "is_corrected": d.is_corrected,
                "uploaded_at": d.uploaded_at,
            }
            for d in docs
        ]
    )

    cat_df = docs_df.groupby("category", as_index=False).agg(count=("id", "count"), pages=("page_count", "sum"))
    status_df = docs_df.groupby("status", as_index=False).agg(count=("id", "count"))
    dur_df = docs_df[docs_df["processing_time_sec"].notna()][["filename", "category", "processing_time_sec"]].copy()

    if corrections:
        corr_rows = [{"date": c.created_at.date(), "edits": 1} for c in corrections if c.created_at]
        corr_df = pd.DataFrame(corr_rows).groupby("date", as_index=False)["edits"].sum()
        corr_df["date_str"] = pd.to_datetime(corr_df["date"]).dt.strftime("%b %d")
    else:
        corr_df = pd.DataFrame(columns=["date", "edits", "date_str"])

    return {
        "filtered_docs": docs_df,
        "categories": cat_df,
        "statuses": status_df,
        "durations": dur_df,
        "corrections": corr_df,
    }


def get_storage_usage_stats(storage_dir: Path) -> dict[str, Any]:
    """Calculate actual disk usage inside the storage directory."""
    total_bytes = 0
    file_count = 0
    if storage_dir.exists():
        for p in storage_dir.rglob("*"):
            if p.is_file() and p.name != ".gitkeep":
                file_count += 1
                try:
                    total_bytes += p.stat().st_size
                except OSError:
                    pass
    return {
        "file_count": file_count,
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
    }
