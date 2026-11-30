"""
STEP 3: Hand images out to the readers.

Run:   python step3_distribute.py      (run it as often as you like)

Rules (from the 11/18 meeting):
  * Every usable image in the pool goes to ONE reader.
  * A reader gets BATCH_SIZE (25) images at a time, copied into staging/<reader>/.
  * Whenever a reader has fewer than REFILL_THRESHOLD (5) images left, they get the
    next 25. So nobody's folder runs dry.
  * Images are handed out oldest-first (the order they were ingested).

assignments.csv records every hand-out: image_id, reader, batch number, status.
status is "assigned" until the reader saves a score, then "done" (see scoring.py).
"""
import shutil
from datetime import datetime

import config
from csv_tools import read_rows, write_rows

ASSIGNMENT_COLUMNS = ["image_id", "reader", "batch", "assigned_at", "status", "done_at"]


def images_left(assignments, reader):
    return [a for a in assignments if a["reader"] == reader and a["status"] == "assigned"]


def next_batch_number(assignments, reader):
    batches = [int(a["batch"]) for a in assignments if a["reader"] == reader]
    return max(batches, default=0) + 1


def distribute(force=False):
    pool = read_rows(config.POOL_CSV)
    assignments = read_rows(config.ASSIGNMENTS_CSV)

    already_given = {a["image_id"] for a in assignments}
    waiting = [row for row in pool if row["status"] == "ok" and row["image_id"] not in already_given]

    handed_out = {}
    for reader in config.READERS:
        left = len(images_left(assignments, reader))
        if left >= config.REFILL_THRESHOLD and not force:
            print(f"{reader}: {left} left, no refill needed")
            continue

        batch = waiting[: config.BATCH_SIZE]
        waiting = waiting[config.BATCH_SIZE:]          # the next reader gets the next ones
        if not batch:
            print(f"{reader}: {left} left, but the pool is empty")
            continue

        batch_no = next_batch_number(assignments, reader)
        reader_folder = config.STAGING / reader
        reader_folder.mkdir(parents=True, exist_ok=True)
        now = datetime.now().isoformat(timespec="seconds")

        for row in batch:
            # Copy (not move) so the inbox keeps the original.
            shutil.copy2(config.INBOX / row["file_name"], reader_folder / f"{row['image_id']}.dcm")
            assignments.append({
                "image_id": row["image_id"], "reader": reader, "batch": batch_no,
                "assigned_at": now, "status": "assigned", "done_at": "",
            })
        handed_out[reader] = [row["image_id"] for row in batch]
        print(f"{reader}: had {left}, got batch {batch_no} with {len(batch)} image(s)")

    write_rows(config.ASSIGNMENTS_CSV, assignments, ASSIGNMENT_COLUMNS)
    print(f"{len(waiting)} usable image(s) still waiting in the pool")
    return handed_out


if __name__ == "__main__":
    distribute()
