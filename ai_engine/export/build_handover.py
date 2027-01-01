"""Zip the verified release together with the current documents for Persons 2 and 4.

  python -m export.build_handover --version 0.2.0 --revision 1     # run from ai_engine/

The release is copied unchanged (and checked against its manifest first). Refuses to overwrite a package.
"""
import argparse
import hashlib
import json
import zipfile

from export.verify_release import check_hashes
from training.common import ROOT

PROJECT = ROOT.parent
DOCS = ["docs/ai/handover_person2_person4.md", "docs/ai/android_verification.md", "docs/ai/integration_guide.md",
        "docs/ai/inference_guide.md", "docs/ai/model_evaluation.md", "docs/ai/phase4_report.md",
        "docs/ai/release_checklist.md", "docs/ai/attribution.md", "docs/ai/annotation_guide.md",
        "docs/ai/localization_support.md", "docs/ai/dataset_versions.md",
        "docs/ai/phase5_report.md", "docs/ai/annotation_review.md", "docs/setup_windows.md",
        "TEST_RESULTS.md", "BLOCKERS.md", "ai_engine/reports/phase4/verification_windows.md",
        "ai_engine/reports/phase4/resolution_study.md"]


def final_extras(root=ROOT):
    """Files added from revision 3: contract, samples, phone check tool, final documents, dataset records."""
    project, ai = root.parent, root.name
    out = {f"contract/{p.relative_to(root / 'contract').as_posix()}": p.relative_to(project).as_posix()
           for p in sorted((root / "contract").rglob("*")) if p.is_file()}
    out.update({f"tools/export/{n}": f"{ai}/export/{n}"
                for n in ("__init__.py", "check_phone_output.py", "parity_check.py")})
    out.update({f"documents/final/{p.name}": p.relative_to(project).as_posix()
                for p in sorted((project / "docs" / "ai" / "final").glob("*.md"))})
    out.update({f"dataset/{n}": f"{ai}/data/versions/{n}"
                for n in ("v2.4_manifest.csv", "v2.4_checksums.sha256", "v2.4_exclusions.csv")})
    return out


def r4_extras(root=ROOT):
    """Added from revision 4: project status, the Windows log and the label change records."""
    ai = root.name
    return {**final_extras(root),
            "documents/MASTER_STATUS.md": "MASTER_STATUS.md",
            "documents/windows_verification.txt": f"{ai}/reports/final/windows_verification.txt",
            **{f"dataset/{n}": f"{ai}/data/versions/{n}"
               for n in ("v2.2_excluded.csv", "v2.3_label_corrections.csv")}}


START = ("Read documents/handover_person2_person4.md first.\n"
         "release/ is the verified baseline; documents/ is newer than release/docs/.\n")
STATUS = ("\nPENDING: Android device, rover camera and physical robot tests. Robot readiness is not claimed.\n"
          "UNDECIDED: Ultralytics AGPL-3.0 and the figshare licence statement (documents/BLOCKERS.md).\n")


def build(version, revision, root=ROOT, docs=DOCS, extra=None):
    project = root.parent
    release = root / "releases" / version
    changed = check_hashes(release)
    if changed:
        raise SystemExit("Release differs from its manifest: " + ", ".join(changed))
    out = project / "handover" / f"NIRAI_AI_handover_{version}_r{revision}.zip"
    if out.exists():
        raise SystemExit(f"{out.name} already exists; use a new --revision.")
    files = {f"release/{p.relative_to(release).as_posix()}": p for p in sorted(release.rglob("*"))
             if p.is_file() and "__pycache__" not in p.parts}
    files.update({f"documents/{d.split('/')[-1]}": project / d for d in docs})
    files.update({name: project / rel for name, rel in (extra or {}).items()})
    missing = [str(p) for p in files.values() if not p.is_file()]
    if missing:
        raise SystemExit("Cannot build, missing:\n  " + "\n  ".join(missing))
    out.parent.mkdir(exist_ok=True)
    start = (START + (STATUS if revision >= 4 else "")).encode()
    hashes = {name: hashlib.sha256(p.read_bytes()).hexdigest() for name, p in files.items()}
    hashes["START_HERE.txt"] = hashlib.sha256(start).hexdigest()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, p in files.items():
            z.write(p, name)
        z.writestr("HANDOVER_MANIFEST.json", json.dumps({"release": version, "revision": revision,
                                                         "sha256": hashes}, indent=2))
        z.writestr("START_HERE.txt", start)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True)
    ap.add_argument("--revision", type=int, required=True)
    a = ap.parse_args()
    out = build(a.version, a.revision, extra=r4_extras() if a.revision >= 4 else final_extras() if a.revision >= 3 else None)
    print(out, out.stat().st_size, "bytes, sha256", hashlib.sha256(out.read_bytes()).hexdigest())
