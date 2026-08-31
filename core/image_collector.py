"""
core/image_collector.py
Unsplash/Pixabay API로 키워드 기반 이미지 검색 및 로컬 캐싱.
"""

import hashlib
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import requests

from config import DATA_DIR

IMAGES_DIR = DATA_DIR / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

UNSPLASH_API = "https://api.unsplash.com/search/photos"
PIXABAY_API  = "https://pixabay.com/api/"

REQUEST_TIMEOUT = 10


@dataclass
class ImageResult:
    id: str
    thumb_url: str
    full_url: str
    description: str
    author: str
    source: str          # "unsplash" | "pixabay"
    local_path: str = "" # 다운로드 후 채워짐


# ── Unsplash ──────────────────────────────────────────────────────

def search_unsplash(keyword: str, api_key: str, per_page: int = 12) -> list[ImageResult]:
    if not api_key:
        return []
    try:
        resp = requests.get(
            UNSPLASH_API,
            params={"query": keyword, "per_page": per_page, "orientation": "landscape"},
            headers={"Authorization": f"Client-ID {api_key}"},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        results = []
        for item in resp.json().get("results", []):
            results.append(ImageResult(
                id=item["id"],
                thumb_url=item["urls"]["small"],
                full_url=item["urls"]["regular"],
                description=item.get("alt_description") or item.get("description") or keyword,
                author=item["user"]["name"],
                source="unsplash",
            ))
        return results
    except Exception:
        return []


# ── Pixabay ───────────────────────────────────────────────────────

def search_pixabay(keyword: str, api_key: str, per_page: int = 12) -> list[ImageResult]:
    if not api_key:
        return []
    try:
        resp = requests.get(
            PIXABAY_API,
            params={
                "key": api_key, "q": keyword,
                "image_type": "photo", "orientation": "horizontal",
                "per_page": per_page, "safesearch": "true",
            },
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        results = []
        for item in resp.json().get("hits", []):
            results.append(ImageResult(
                id=str(item["id"]),
                thumb_url=item["previewURL"],
                full_url=item["webformatURL"],
                description=item.get("tags", keyword),
                author=item.get("user", ""),
                source="pixabay",
            ))
        return results
    except Exception:
        return []


# ── 통합 검색 ─────────────────────────────────────────────────────

def search_images(
    keyword: str,
    unsplash_key: str = "",
    pixabay_key: str = "",
    per_page: int = 12,
) -> list[ImageResult]:
    results = search_unsplash(keyword, unsplash_key, per_page)
    if not results:
        results = search_pixabay(keyword, pixabay_key, per_page)
    return results


# ── 썸네일 다운로드 (로컬 캐싱) ──────────────────────────────────

def download_thumbnail(img: ImageResult) -> str:
    """썸네일을 로컬에 다운로드하고 경로 반환. 이미 있으면 캐시 반환."""
    url_hash = hashlib.md5(img.thumb_url.encode()).hexdigest()[:12]
    ext  = ".jpg"
    path = IMAGES_DIR / f"{img.source}_{url_hash}{ext}"

    if path.exists():
        img.local_path = str(path)
        return str(path)

    try:
        resp = requests.get(img.thumb_url, timeout=REQUEST_TIMEOUT, stream=True)
        resp.raise_for_status()
        with open(path, "wb") as f:
            shutil.copyfileobj(resp.raw, f)
        img.local_path = str(path)
        return str(path)
    except Exception:
        img.local_path = ""
        return ""


def download_full(img: ImageResult, dest_dir: Optional[str] = None) -> str:
    """원본 이미지 다운로드 후 경로 반환."""
    save_dir = Path(dest_dir) if dest_dir else IMAGES_DIR
    save_dir.mkdir(parents=True, exist_ok=True)

    url_hash = hashlib.md5(img.full_url.encode()).hexdigest()[:12]
    path = save_dir / f"{img.source}_{url_hash}_full.jpg"

    if path.exists():
        return str(path)

    try:
        resp = requests.get(img.full_url, timeout=30, stream=True)
        resp.raise_for_status()
        with open(path, "wb") as f:
            shutil.copyfileobj(resp.raw, f)
        return str(path)
    except Exception:
        return ""


def clear_cache():
    """캐시된 썸네일 전체 삭제."""
    for f in IMAGES_DIR.glob("*.jpg"):
        try:
            f.unlink()
        except Exception:
            pass
