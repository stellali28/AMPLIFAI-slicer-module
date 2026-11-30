This is code for a POCUS application that will be built on top of 3DSlicer. 

## Workflow: 
### Step 1: Create mock DICOMS (stand in for real patient DICOMs, which cannot be accessed on a personal computer). 
- Once you run this script, a folder called "sandbox" will be created.
### Step 2: Read each DICOM's header and write one row per image in a CSV file.
- Once you run this script, a CSV file called "image_pool" is created.
### Step 3: Distribute the mock DICOMS to 2 readers.
- Once you run this script, a folder called "staging" is created with a folder for each reader. A CSV file called "image_pool" is created. 
