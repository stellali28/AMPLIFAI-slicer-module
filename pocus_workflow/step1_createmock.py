"""
Make fake ultrasound DICOM files to stand in for the VNA export.

Each fake image is a grainy gray image. 

The DICOM headers look like real ones: accession number, patient ID, manufacturer
(SonoSite or Philips CX50), and the ultrasound calibration tags (mm per pixel).

To reset or create new mock DICOMS, delete the "sandbox" folder and run this code again. 
"""

import csv
import random

import numpy as np
from pydicom.dataset import Dataset, FileDataset, FileMetaDataset
from pydicom.sequence import Sequence
from pydicom.uid import ExplicitVRLittleEndian, generate_uid
"""
pydicom is a general-purpose DICOM framework concerned with reading and writing DICOM datasets.
"""
import config

ROWS, COLS = 480, 640          # image height, width in pixels
MM_PER_PIXEL = 0.1             # so the image is 48 mm deep, 64 mm wide
N_PATIENTS = 8
IMAGES_PER_PATIENT = 5         # "always take 5 images" from the notes
QUALITY_CHOICES = ["good", "good", "good", "cropped", "dark", "oblique"]


# mock DICOMS (delete later)
def draw_thigh(rng, quality):
    img = np.zeros((ROWS, COLS), dtype=np.float32)
    x = np.arange(COLS)
    y = np.arange(ROWS)[:, None]                               # column vector of row numbers    
    img[(y >= 0) & (y < (60 * x))] = 50                             # make gray image
 
    # add ultrasound grain 
    img *= np.random.default_rng(rng.randint(0, 10**6)).gamma(4.0, 0.25, img.shape)

    if quality == "dark":
        img *= 0.25

    fat = rng.randint(30, 90)
    rf = rng.randint(90, 150)
    vi = rng.randint(70, 120)

    mm_measurement = {"fat_mm": 14 * MM_PER_PIXEL, "rf_mm": 15* MM_PER_PIXEL, "vi_mm": 10 * MM_PER_PIXEL} # vi = Ventricular Index
    return np.clip(img, 0, 255).astype(np.uint8), mm_measurement


# get mm-per-pixel info
def ultrasound_region():
    """The tag where real ultrasound machines store mm-per-pixel (in cm!)."""
    region = Dataset()
    region.RegionSpatialFormat = 1          # 1 = 2D image
    region.RegionDataType = 1               # 1 = tissue
    region.PhysicalUnitsXDirection = 3      # 3 = centimet
    region.PhysicalUnitsYDirection = 3
    region.PhysicalDeltaX = MM_PER_PIXEL / 10
    region.PhysicalDeltaY = MM_PER_PIXEL / 10
    region.RegionLocationMinX0, region.RegionLocationMinY0 = 0, 0
    region.RegionLocationMaxX1, region.RegionLocationMaxY1 = COLS - 1, ROWS - 1
    return Sequence([region])

 # set metadata for a DICOM image
def write_dicom(path, pixels, patient_id, accession, manufacturer, model, frames=1):
   
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.6.1"   # ultrasound image storage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian

    ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
    ds.SOPClassUID = meta.MediaStorageSOPClassUID
    ds.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    ds.StudyInstanceUID = generate_uid()
    ds.SeriesInstanceUID = generate_uid()
    ds.Modality = "US"
    ds.PatientID = patient_id # mock id
    ds.PatientName = "MOCK-PATIENT"
    ds.AccessionNumber = accession
    ds.StudyDate = "20261201"
    ds.Manufacturer = manufacturer
    ds.ManufacturerModelName = model
    ds.BurnedInAnnotation = "NO"
    ds.SequenceOfUltrasoundRegions = ultrasound_region()

    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.Rows, ds.Columns = pixels.shape[-2:]
    ds.BitsAllocated, ds.BitsStored, ds.HighBit = 8, 8, 7
    ds.PixelRepresentation = 0
    if frames > 1:
        ds.NumberOfFrames = frames
    ds.PixelData = pixels.tobytes()
    ds.save_as(str(path), enforce_file_format=True)


def main():
    rng = random.Random(42)                 
    config.INBOX.mkdir(parents=True, exist_ok=True)
    truth_rows = []

    for p in range(1, N_PATIENTS + 1):
        patient_id = f"MOCK-P{p:03d}" 
        accession = f"MOCKACC{p:04d}"

        # assigns Phillips Medical Systems and CX50 for every third entry 
        if p % 3 == 0:
            manufacturer, model = "Philips Medical Systems", "CX50"
        else:
            manufacturer, model = "FUJIFILM SonoSite, Inc.", "PX"
        for i in range(1, IMAGES_PER_PATIENT + 1):
            quality = rng.choice(QUALITY_CHOICES)
            pixels, truth = draw_thigh(rng, quality)
            filename = f"{accession}_{i:02d}.dcm"   # real VNA names will look different
            write_dicom(config.INBOX / filename, pixels, patient_id, accession, manufacturer, model)
            truth_rows.append({"file": filename, "quality": quality, **truth})

    with open(config.SANDBOX / "mock_truth.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(truth_rows[0]))
        writer.writeheader()
        writer.writerows(truth_rows)

    print(f"Made {len(truth_rows)} still images in {config.INBOX}")

if __name__ == "__main__":
    main()
