#!/usr/bin/env python3
"""Fetch and SHA-256 pin open-access ophthalmology JATS XML corpus from NCBI PMC (resumable)."""
import hashlib
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PROTOCOL = json.loads((BASE / "protocol.json").read_text())
RAW_DIR = BASE / "data" / "raw_xml"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "OpticsStatcheckAudit/1.0 (christopherhamiltonresearch@gmail.com)"}


def fetch_url(url: str, retries: int = 4) -> bytes:
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError("unreachable")


def esearch_pmc(term: str, retmax: int) -> tuple[int, list[str]]:
    params = urllib.parse.urlencode({
        "db": "pmc",
        "term": term,
        "retmax": retmax,
        "retmode": "json",
        "sort": "relevance",
    })
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?{params}"
    data = json.loads(fetch_url(url).decode("utf-8"))
    res = data["esearchresult"]
    return int(res["count"]), list(res["idlist"])


def efetch_pmc_batch(ids: list[str]) -> bytes:
    params = urllib.parse.urlencode({
        "db": "pmc",
        "id": ",".join(ids),
        "retmode": "xml",
    })
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?{params}"
    return fetch_url(url)


def index_xml_file(p: Path, stratum: str) -> dict | None:
    art_bytes = p.read_bytes()
    try:
        art = ET.fromstring(art_bytes)
    except Exception:
        return None
    doi = None
    for aid in art.findall(".//article-meta/article-id"):
        if aid.attrib.get("pub-id-type", "") == "doi" and aid.text:
            doi = aid.text.strip()
            break
    n_tables = len(art.findall(".//table-wrap"))
    journal_el = art.find(".//journal-meta//journal-title")
    journal = "".join(journal_el.itertext()).strip() if journal_el is not None else ""
    year_el = art.find(".//article-meta/pub-date/year")
    year = year_el.text.strip() if (year_el is not None and year_el.text) else ""
    return {
        "stratum": stratum,
        "doi": doi,
        "journal": journal,
        "year": year,
        "n_tables": n_tables,
        "bytes": len(art_bytes),
        "sha256": hashlib.sha256(art_bytes).hexdigest(),
    }


def main():
    retmax = PROTOCOL["target_fetch_per_stratum"]
    manifest = {
        "fetched_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "strata": {},
        "articles": {},
    }

    seen_ids = set()
    stratum_ids = {}
    for stratum, query in PROTOCOL["corpus_queries"].items():
        total_hits, ids = esearch_pmc(query, retmax)
        manifest["strata"][stratum] = {
            "total_pmc_hits": total_hits,
            "requested": retmax,
            "returned": len(ids),
        }
        stratum_ids[stratum] = ids
        print(f"[esearch] {stratum}: {total_hits} total hits, returned {len(ids)} IDs", flush=True)
        time.sleep(0.4)

    batch_size = 50
    for stratum, ids in stratum_ids.items():
        unique_stratum = []
        for i in ids:
            if i not in seen_ids:
                seen_ids.add(i)
                unique_stratum.append(i)
        to_download = []
        for i in unique_stratum:
            pmcid_norm = i if i.startswith("PMC") else f"PMC{i}"
            p = RAW_DIR / f"{pmcid_norm}.xml"
            if p.exists() and p.stat().st_size > 200:
                meta = index_xml_file(p, stratum)
                if meta:
                    manifest["articles"][pmcid_norm] = meta
                    continue
            to_download.append(i)
        print(f"[efetch] {stratum}: {len(unique_stratum)} unique ({len(unique_stratum)-len(to_download)} cached, {len(to_download)} downloading)", flush=True)
        for idx in range(0, len(to_download), batch_size):
            chunk = to_download[idx:idx + batch_size]
            try:
                xml_bytes = efetch_pmc_batch(chunk)
                root = ET.fromstring(xml_bytes)
            except Exception as e:
                print(f"  [warn] batch {idx} failed: {e}", flush=True)
                time.sleep(1.5)
                continue
            for art in root.findall(".//article"):
                pmcid = None
                for aid in art.findall(".//article-meta/article-id"):
                    t = aid.attrib.get("pub-id-type", "")
                    if t in ("pmc", "pmcid") and aid.text:
                        pmcid = aid.text.strip()
                        break
                if not pmcid:
                    continue
                pmcid_norm = pmcid if pmcid.startswith("PMC") else f"PMC{pmcid}"
                out_path = RAW_DIR / f"{pmcid_norm}.xml"
                art_bytes = ET.tostring(art, encoding="utf-8", xml_declaration=True)
                out_path.write_bytes(art_bytes)
                meta = index_xml_file(out_path, stratum)
                if meta:
                    manifest["articles"][pmcid_norm] = meta
            time.sleep(0.45)

    n_total = len(manifest["articles"])
    n_with_tables = sum(1 for a in manifest["articles"].values() if a["n_tables"] > 0)
    manifest["summary"] = {
        "unique_articles_saved": n_total,
        "articles_with_xml_tables": n_with_tables,
        "total_xml_tables": sum(a["n_tables"] for a in manifest["articles"].values()),
    }
    (BASE / "data" / "corpus_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"[DONE] Saved {n_total} unique PMC OA JATS XML articles ({n_with_tables} with <table-wrap>, {manifest['summary']['total_xml_tables']} tables total)", flush=True)


if __name__ == "__main__":
    main()
