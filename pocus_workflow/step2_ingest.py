"""
STEP 2: Look in the inbox and add every new image to the pool (image_pool.csv).

Run:   python step2_ingest.py        (safe to run again; it only adds NEW files)

"Ingest" = read each DICOM's header (not the pixels) and write one row per image:
    image_id, file name, accession number, patient key, manufacturer, mm per pixel ...
Cine loops (more than one frame) and non-ultrasound files are kept in the pool but
marked status=excluded with a reason, so you can see what was skipped and why.

When the real VNA code exists, it only has to put DICOM files into config.INBOX.
Nothing in this script needs to change.
"""
import hashlib

import pydicom

import config
from csv_tools import read_rows, write_rows

POOL_COLUMNS = [
    "image_id", "file_name", "accession_number", "patient_key", "manufacturer",
    "model", "study_date", "rows", "cols", "mm_per_pixel", "frames", "status", "exclude_reason",
]


def short_id(text):
    """Turn a long DICOM UID into a short stable ID like IMG_3f9a1c2b7d."""
    return "IMG_" + hashlib.sha1(text.encode()).hexdigest()[:10]


def manufacturer_group(raw):
    """'FUJIFILM SonoSite, Inc.' -> 'SonoSite', 'Philips Medical Systems' -> 'Philips'."""
    raw_lower = raw.lower()
    for name in ["SonoSite", "Philips", "Butterfly", "GE"]:
        if name.lower() in raw_lower:
            return name
    return raw or "Unknown"


def mm_per_pixel(ds):
    regions = ds.get("SequenceOfUltrasoundRegions")
    if regions:
        region = regions[0]
        if region.get("PhysicalUnitsXDirection") == 3:   # 3 cm
            return round(float(region.PhysicalDeltaX) * 10, 4)
    return ""                                            # unknown -> measurements stay in pixels


def read_one(path):
    ds = pydicom.dcmread(path, stop_before_pixels=True)
    frames = int(ds.get("NumberOfFrames", 1) or 1)

    reason = ""
    if ds.get("Modality") != "US":
        reason = "not ultrasound"
    elif frames > 1:
        reason = "cine loop"

    return {
        "image_id": short_id(str(ds.SOPInstanceUID)),
        "file_name": path.name,
        "accession_number": ds.get("AccessionNumber", ""),
        # TODO (ask Ofure / README_DEID): real PatientIDs are PHI. Replace this with the
        # de-identified patient code the lab uses before anything leaves the GPU computer.
        "patient_key": ds.get("PatientID", ""),
        "manufacturer": manufacturer_group(str(ds.get("Manufacturer", ""))),
        "model": ds.get("ManufacturerModelName", ""),
        "study_date": ds.get("StudyDate", ""),
        "rows": ds.get("Rows", ""),
        "cols": ds.get("Columns", ""),
        "mm_per_pixel": mm_per_pixel(ds),
        "frames": frames,
        "status": "excluded" if reason else "ok",
        "exclude_reason": reason,
    }


def main():
    pool = read_rows(config.POOL_CSV)
    known_files = {row["file_name"] for row in pool}
    known_ids = {row["image_id"] for row in pool}

    added = 0
    for path in sorted(config.INBOX.glob("*.dcm")):
        if path.name in known_files:
            continue                         # already in the pool
        try:
            row = read_one(path)
        except Exception as error:           # corrupt or not a DICOM
            print(f"  could not read {path.name}: {error}")
            continue
        if row["image_id"] in known_ids:
            continue                         # same image exported twice under another name
        pool.append(row)
        known_ids.add(row["image_id"])
        added += 1

    write_rows(config.POOL_CSV, pool, POOL_COLUMNS)
    usable = sum(1 for r in pool if r["status"] == "ok")
    print(f"Added {added} new image(s). Pool now has {len(pool)} ({usable} usable).")


if __name__ == "__main__":
    main()
