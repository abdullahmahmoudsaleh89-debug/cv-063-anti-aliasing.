# Data

**Source:** USC-SIPI Image Database, miscellaneous volume, <https://sipi.usc.edu/database/database.php?volume=misc>

| File | Name | Size | Fine pattern |
| --- | --- | --- | --- |
| `ruler.512` | Pixel ruler | 512 × 512 grey | thin regular grid lines and tick marks |
| `5.1.13` | Resolution chart | 256 × 256 grey | line groups of increasing frequency |
| `4.2.03` | Mandrill | 512 × 512 colour | fur and whiskers |
| `5.2.09` | Aerial | 512 × 512 grey | small roofs and streets |
| `5.2.10` | Stream and bridge | 512 × 512 grey | leaves and branches |
| `5.3.02` | Airport | 1024 × 1024 grey | runway markings and small structures |

**Integrity.** `download_data.py` compares each file with the checksum list published by USC-SIPI
(<https://sipi.usc.edu/database/checksums.php>) and stops if one differs.

| File | Bytes | Official `cksum` |
| --- | ---: | ---: |
| `ruler.512.tiff` | 262,278 | 3474880593 |
| `5.1.13.tiff` | 65,670 | 3183833270 |
| `4.2.03.tiff` | 786,572 | 3944512653 |
| `5.2.09.tiff` | 262,278 | 2449781192 |
| `5.2.10.tiff` | 262,278 | 1594033806 |
| `5.3.02.tiff` | 1,048,710 | 825310470 |

`download_data.py` puts the images in `data/raw/`. `src/prepare_data.py` writes the 8-bit grey versions to
`data/processed/`. Both folders are ignored by git, so the dataset is never uploaded.

**Copyright.** The images are distributed for research. USC-SIPI does not own most of them: it lists `ruler.512` as free to
use, `4.2.03` as belonging to its original publisher or photographer, and the others as unknown
(<https://sipi.usc.edu/database/copyright.php>).
