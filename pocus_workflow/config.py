"""
config.py: every setting for the pipeline lives here.

Change these values instead of editing the other scripts.
All folders are created automatically inside SANDBOX (next to this file)
so nothing touches real patient data while you are testing.
"""
from pathlib import Path

# The folder this file is in. Everything else is relative to it.
HERE = Path(__file__).resolve().parent

# making folders
SANDBOX = HERE / "sandbox"            # change to e.g. Path("D:/POCUS") on the GPU computer
INBOX = SANDBOX / "inbox"             # DICOMS pulled from VNA go into sandbox 
STAGING = SANDBOX / "staging"         # for readers: staging/murthi, staging/stacy
SCORES = SANDBOX / "scores"           # rubrics saved by readers
EXPORT = SANDBOX / "export"           # export will connect to Ofure's model

POOL_CSV = SANDBOX / "image_pool.csv"          # the "bucket"
ASSIGNMENTS_CSV = SANDBOX / "assignments.csv"  # which reader assigned to which image

READERS = ["murthi", "stacy"]

BATCH_SIZE = 25          # images given to a reader at a time
REFILL_THRESHOLD = 5     # if a reader has fewer than this many left, give them another batch

TRAIN_FRACTION = 0.8     # ~80% of PATIENTS go to "train", the rest to "val"
