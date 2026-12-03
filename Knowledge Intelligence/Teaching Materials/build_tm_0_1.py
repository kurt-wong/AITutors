"""Build the minimal Teaching Materials real-sample catalogue (TM-0.1).

Scope: one real chapter from one teaching PDF. No QCore writes, no Embedding,
no vector index, no RAG, no DeepTutor changes.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
KI_ROOT = HERE.parent
REPO_ROOT = KI_ROOT.parent
for path in (KI_ROOT, KI_ROOT / "Knowledge Canonical"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from knowledge_canonical import CanonicalStore  # noqa: E402
from knowledge_intelligence.anchors import extract_anchors  # noqa: E402
from knowledge_intelligence.assets import sha256_file, sha256_json, write_json, write_jsonl  # noqa: E402
from knowledge_intelligence.ollama import OllamaClient  # noqa: E402

from teaching_materials.materials import (  # noqa: E402
    build_units,
    clean_ocr_text,
    find_candidates,
    load_pages,
    unit_hash,
)
from teaching_materials.paper_library import register_pdf, render_page_asset  # noqa: E402
from teaching_materials.validation import validate_catalog  # noqa: E402

MODEL = "qwythos-9b:latest"
PROMPT_VERSION = "TMBP-0.1"
RULEBOOK_VERSION = "TM-BIND-0.1"
PDF_DEFAULT = KI_ROOT / "tests" / "教辅书" / "26版 化学 必刷题 狂K重点 （必修一）(1).pdf"
OCR_DEFAULT = Path(r"D:\Project\AITutors\DeepTutor\runs\tmp\ocr_ch1.json")
OUT = HERE / "v0.1"

BIND_SYSTEM = (
    "You map teaching-material units to canonical knowledge nodes. "
    "Never invent evidence: select only anchor ids. Return one JSON object."
)
BIND_SCHEMA = """
Return JSON:
{
  "unit_id": "string",
  "status": "accepted|needs_review",
  "node_ids": ["KFC node id"],
  "evidence_anchor_ids": ["A1"],
  "confidence_level": "high|medium|low",
  "reason": "<=120 chars"
}
""".strip()


def binding_prompt(unit: dict, anchors: list[dict], candidates: list[dict]) -> str:
    anchor_lines = "\n".join(f"[{a['anchor_id']}] {a['text']}" for a in anchors)
    candidate_lines = "\n".join(
        f"- {c['node_id']} | {c['canonical_name']} | type={c['node_type']} | "
        f"definition={c['definition'][:220]} | scope={c['scope'][:120]}"
        for c in candidates
    )
    return f"""Map this teaching-material unit to zero or more canonical knowledge nodes.
Only use the verbatim anchors below as evidence. The unit's own text must directly
explain or use the knowledge; do not map merely because a word appears. Never use
the unit title or a section heading as evidence; choose a substantive body anchor.
If evidence is insufficient, return status=needs_review with no node.
If no candidate fits, status=needs_review.

UNIT: {unit['unit_id']} ({unit['material_type']})
TITLE: {unit['title']}

ANCHORS:
{anchor_lines}

CANDIDATES (choose only from this list):
{candidate_lines or '(none)'}

{BIND_SCHEMA}"""


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def _pick_binding_units(units: list[dict], nodes: dict[str, dict], limit: int = 8) -> list[dict]:
    chosen = []
    seen_types = set()
    for unit in units:
        if unit["material_type"] in seen_types:
            continue
        if find_candidates(unit["text"], nodes, unit["subject"]):
            chosen.append(unit)
            seen_types.add(unit["material_type"])
    for unit in units:
        if len(chosen) >= limit:
            break
        if unit not in chosen and find_candidates(unit["text"], nodes, unit["subject"]):
            chosen.append(unit)
    return chosen[:limit]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", type=Path, default=PDF_DEFAULT)
    parser.add_argument("--ocr", type=Path, default=OCR_DEFAULT)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--limit-bind", type=int, default=8)
    parser.add_argument("--no-bind", action="store_true")
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()

    out: Path = args.out
    (out / "raw").mkdir(parents=True, exist_ok=True)
    (out / "assets" / "pages").mkdir(parents=True, exist_ok=True)
    (out / "ocr").mkdir(parents=True, exist_ok=True)

    source = register_pdf(
        args.pdf,
        title="26版 化学 必刷题 狂K重点（必修一）",
        subject="化学",
        edition="26版",
        pdf_page_start=7,
        pdf_page_end=23,
        printed_page_start=1,
        printed_page_end=17,
        chapter="第一章 物质及其变化",
    )
    source_dict = source.as_dict()
    source_dict["source_path"] = _relative(args.pdf)
    source_dict["selected_page_count"] = source.pdf_page_end - source.pdf_page_start + 1
    source_dict["ocr_engine"] = "windows_media_ocr_zh-Hans-CN"
    source_dict["ocr_dpi"] = 300
    source_dict["notes"] = "Scanned image-only PDF; OCR is derived, original PDF remains source truth."

    ocr_payload = json.loads(args.ocr.read_text(encoding="utf-8"))
    if isinstance(ocr_payload, dict):
        ocr_payload = [ocr_payload]
    ocr_copy = out / "ocr" / "chapter1_windows_ocr.json"
    ocr_copy.write_text(
        json.dumps(ocr_payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    pages = load_pages(ocr_payload, source_dict)
    units = build_units(pages, source_dict)

    assets = []
    page_asset_ids: dict[int, str] = {}
    for page_no in (7, 10, 11, 22):
        asset_id = f"tma-{source.source_document_id[-8:]}-p{page_no:02d}"
        asset_path = out / "assets" / "pages" / f"p{page_no:02d}.png"
        meta = render_page_asset(args.pdf, pdf_page=page_no, output_path=asset_path, dpi=150)
        meta.update(
            {
                "asset_id": asset_id,
                "source_document_id": source.source_document_id,
                "pdf_sha256": source.pdf_sha256,
                "path": _relative(asset_path),
                "derived": True,
            }
        )
        assets.append(meta)
        page_asset_ids[page_no] = asset_id
    for unit in units:
        if unit["material_type"] == "image" and 7 in page_asset_ids:
            unit["asset_ids"] = [page_asset_ids[7]]
        if unit["material_type"] == "table" and 10 in page_asset_ids:
            unit["asset_ids"] = [page_asset_ids[10]]

    store = CanonicalStore(root=KI_ROOT / "Knowledge Canonical")
    nodes = store.nodes
    selected_units = _pick_binding_units(units, nodes, limit=args.limit_bind)
    bindings = []
    raw_rows = []
    client = None if args.no_bind else OllamaClient(model=args.model, num_predict=500, timeout=420)
    prompt_hash = sha256_json({"system": BIND_SYSTEM, "schema": BIND_SCHEMA})

    for unit in selected_units:
        anchors = extract_anchors(unit["text"])[:16]
        candidates = find_candidates(unit["text"], nodes, unit["subject"])
        binding = {
            "binding_id": f"tmb-{unit['unit_id']}",
            "unit_id": unit["unit_id"],
            "source_document_id": source.source_document_id,
            "pdf_page": unit["pdf_page_start"],
            "printed_page": unit["printed_page_start"],
            "material_type": unit["material_type"],
            "input_hash": unit_hash(unit),
            "rulebook_version": RULEBOOK_VERSION,
            "prompt_version": PROMPT_VERSION,
            "prompt_hash": prompt_hash,
            "model_name": args.model,
            "model_version": "",
            "status": "needs_review",
            "node_ids": [],
            "evidence": {},
            "confidence_level": "low",
            "reason": "",
            "anchors": anchors,
            "candidates": candidates,
        }
        if not candidates:
            binding["reason"] = "no candidate KFC node found in this unit"
        elif args.no_bind:
            binding["reason"] = "binding pass not run"
        else:
            try:
                parsed, raw, meta = client.generate_json(
                    binding_prompt(unit, anchors, candidates),
                    system=BIND_SYSTEM,
                    num_predict=500,
                )
                binding["model_version"] = meta.get("digest") or ""
                raw_rows.append(
                    {
                        "binding_id": binding["binding_id"],
                        "unit_id": unit["unit_id"],
                        "parsed": parsed,
                        "raw": raw,
                        "meta": meta,
                    }
                )
                status = str(parsed.get("status") or "needs_review")
                node_ids = [str(x) for x in (parsed.get("node_ids") or [])]
                candidate_ids = {candidate["node_id"] for candidate in candidates}
                node_ids = [node_id for node_id in node_ids if node_id in candidate_ids]
                anchor_ids = [str(x) for x in (parsed.get("evidence_anchor_ids") or [])]
                anchor_by_id = {anchor["anchor_id"]: anchor for anchor in anchors}
                confidence = str(parsed.get("confidence_level") or "low")
                reason = str(parsed.get("reason") or "")
                if status == "accepted" and node_ids and anchor_ids and confidence in {"high", "medium"}:
                    anchor = anchor_by_id.get(anchor_ids[0])
                    if anchor is not None and (
                        anchor["text"].strip() == unit["title"].strip()
                        or len(anchor["text"].strip()) < 12
                    ):
                        binding.update(
                            {
                                "status": "needs_review",
                                "node_ids": node_ids,
                                "confidence_level": confidence,
                                "reason": "heading/too-short anchor cannot support accepted binding",
                            }
                        )
                    elif anchor is not None:
                        # Every accepted node must be named in the selected
                        # verbatim evidence; do not let one quote cover several
                        # unrelated nodes.
                        candidate_names = {
                            candidate["node_id"]: candidate["canonical_name"]
                            for candidate in candidates
                        }
                        covered = []
                        for node_id in node_ids:
                            name = clean_ocr_text(candidate_names.get(node_id) or "")
                            if name and name in clean_ocr_text(anchor["text"]):
                                covered.append(node_id)
                        if not covered:
                            binding.update(
                                {
                                    "status": "needs_review",
                                    "node_ids": node_ids,
                                    "confidence_level": confidence,
                                    "reason": "evidence does not name any mapped node",
                                }
                            )
                        else:
                            binding.update(
                                {
                                    "status": "accepted",
                                    "node_ids": covered,
                                    "confidence_level": confidence,
                                    "reason": reason,
                                    "evidence": {
                                        "quote": anchor["text"],
                                        "anchor_id": anchor["anchor_id"],
                                        "start": anchor["start"],
                                        "end": anchor["end"],
                                    },
                                }
                            )
                    else:
                        binding["reason"] = "model selected unknown anchor; downgraded"
                else:
                    binding.update(
                        {
                            "status": "needs_review",
                            "node_ids": node_ids,
                            "confidence_level": confidence,
                            "reason": reason or "evidence insufficient for accepted binding",
                        }
                    )
            except Exception as exc:  # noqa: BLE001
                binding["reason"] = f"model binding failed: {exc}"
        bindings.append(binding)

    source_path = out / "source.json"
    pages_path = out / "pages.jsonl"
    units_path = out / "units.jsonl"
    assets_path = out / "assets.jsonl"
    bindings_path = out / "bindings.jsonl"
    write_json(source_path, source_dict)
    write_jsonl(pages_path, pages)
    write_jsonl(units_path, units)
    write_jsonl(assets_path, assets)
    write_jsonl(bindings_path, bindings)
    if raw_rows:
        write_jsonl(out / "raw" / "bindings_raw.jsonl", raw_rows)

    validation = validate_catalog(
        root=REPO_ROOT,
        source=source_dict,
        pages=pages,
        units=units,
        assets=assets,
        bindings=bindings,
        nodes=nodes,
    )
    validation.update(
        {
            "chapter": source_dict["chapter"],
            "pdf_pages": [source_dict["pdf_page_start"], source_dict["pdf_page_end"]],
            "printed_pages": [source_dict["printed_page_start"], source_dict["printed_page_end"]],
            "example_solution_links": [
                {
                    "example_unit_id": unit["unit_id"],
                    "solution_unit_ids": unit.get("solution_unit_ids") or [],
                }
                for unit in units
                if unit.get("solution_unit_ids")
            ],
            "binding_candidates": {
                binding["binding_id"]: len(binding.get("candidates") or []) for binding in bindings
            },
        }
    )
    if args.no_bind:
        validation["warnings"].append("binding pass skipped by --no-bind")
    write_json(out / "validation.json", validation)

    manifest = {
        "asset_version": "TM-0.1",
        "asset_type": "teaching_materials",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_document": {
            "source_document_id": source.source_document_id,
            "pdf_sha256": source.pdf_sha256,
            "size_bytes": source.size_bytes,
            "page_count": source.page_count,
            "selected_pdf_pages": [source.pdf_page_start, source.pdf_page_end],
            "selected_printed_pages": [source.printed_page_start, source.printed_page_end],
            "chapter": source_dict["chapter"],
            "source_truth": "original_pdf",
        },
        "ocr": {
            "engine": source_dict["ocr_engine"],
            "dpi": source_dict["ocr_dpi"],
            "payload_sha256": sha256_file(ocr_copy),
            "derived": True,
        },
        "inputs": {
            "pdf_sha256": source.pdf_sha256,
            "kfc_manifest_sha256": sha256_file(KI_ROOT / "Knowledge Canonical" / "manifest.json"),
            "ocr_payload_sha256": sha256_file(ocr_copy),
        },
        "counts": {
            "pages": len(pages),
            "units": len(units),
            "unit_types": dict(Counter(unit["material_type"] for unit in units)),
            "assets": len(assets),
            "bindings": len(bindings),
            "binding_statuses": dict(Counter(binding["status"] for binding in bindings)),
        },
        "files": {
            "source": {"path": "source.json", "sha256": sha256_file(source_path)},
            "pages": {"path": "pages.jsonl", "sha256": sha256_file(pages_path)},
            "units": {"path": "units.jsonl", "sha256": sha256_file(units_path)},
            "assets": {"path": "assets.jsonl", "sha256": sha256_file(assets_path)},
            "bindings": {"path": "bindings.jsonl", "sha256": sha256_file(bindings_path)},
            "validation": {"path": "validation.json", "sha256": sha256_file(out / "validation.json")},
        },
        "validation_status": "passed" if validation["ok"] else "failed",
        "acceptance_status": "minimal_sample_accepted" if validation["ok"] else "needs_review",
        "scope": {
            "one_real_pdf": True,
            "one_chapter": True,
            "rag": False,
            "embedding": False,
            "qcore_modified": False,
            "deeptutor_modified": False,
        },
    }
    write_json(out / "manifest.json", manifest)
    print(
        json.dumps(
            {
                "source": source.source_document_id,
                "pages": len(pages),
                "units": len(units),
                "types": dict(Counter(unit["material_type"] for unit in units)),
                "assets": len(assets),
                "bindings": dict(Counter(binding["status"] for binding in bindings)),
                "validation": validation["ok"],
                "errors": validation["errors"][:5],
            },
            ensure_ascii=False,
        )
    )
    return 0 if validation["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
