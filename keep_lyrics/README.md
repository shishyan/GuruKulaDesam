# Guru Kula Desam — Sacred Song Lyrics & Mantras Keep Repository (`gurukuladesam@gmail.com`)

> **Google Keep Account**: `gurukuladesam@gmail.com` | **Last Synced**: `2026-12-01 12:18 UTC`  
> **Total Notes**: **234** (`70` Pinned · `233` Active · `1` Archived) | **Attachments**: **9** | **Total Text**: **1,085,989 chars**

## Master Databases & Script Access

| File / Folder | Format | Purpose |
| :--- | :--- | :--- |
| **[`MASTER_LYRICS.sqlite`](./MASTER_LYRICS.sqlite)** | **SQLite3 + FTS5** | Instant full-text search across Tamil & English titles, bodies, labels & OCR (`python3 tools/search_notes.py "<query>"`) |
| **[`MASTER_LYRICS.csv`](./MASTER_LYRICS.csv)** | **GitHub CSV Table** | Interactive searchable table directly in GitHub UI |
| **[`MASTER_LYRICS.jsonl`](./MASTER_LYRICS.jsonl)** | **JSON Lines** | Streaming dataset for Python / Google Drive / Colab scripts |
| **[`NOTES_INDEX.json`](./NOTES_INDEX.json)** | **JSON Index** | Lightweight metadata & label catalog |
| **[`NOTES_CATALOG.md`](./NOTES_CATALOG.md)** | **Markdown Index** | Single-page `Ctrl+F` catalog of every note |
| **[`notes/*.md`](./notes/)** | **Markdown Files** | 1 standalone `.md` file per note with YAML frontmatter |
| **[`by_label/*.md`](./by_label/)** | **Label Indexes** | Notes grouped by Google Keep label |
| **[`notes_client.py`](./notes_client.py)** | **Python SDK** | Zero-dependency helper importable from Google Drive, Colab, or local pipelines |

## Quick Usage from Google Drive / Colab / Local Python Scripts

```python
import sys
# Works directly from mounted Google Drive, Colab Drive mount, or local GitHub clone:
sys.path.insert(0, '/home/shishyan/GoogleDrive_GuruKulaDesam/Notes_Repository')  # or '/content/drive/MyDrive/Notes_Repository'
from notes_client import NotesRepo

repo = NotesRepo()  # auto-discovers local Drive mount, Colab Drive, or rclone
hits = repo.search('kovai')
house_notes = repo.by_label('House')
# Also query GuruKulaDesam song lyrics directly:
lyrics_repo = NotesRepo.guru_kula_desam_lyrics()
thiruppugazh = lyrics_repo.search('திருப்புகழ்')
```

## Browse by Label

| Label | Count | Index |
| :--- | ---: | :--- |
| `Song Lyrics` | **181** | [`by_label/song-lyrics.md`](./by_label/song-lyrics.md) |
| `Unlabeled` | **53** | [`by_label/unlabeled.md`](./by_label/unlabeled.md) |
| `Music` | **7** | [`by_label/music.md`](./by_label/music.md) |
| `Thirukkural` | **5** | [`by_label/thirukkural.md`](./by_label/thirukkural.md) |

## Pinned & Recent Notes (Top 50)

| Updated | Status | Labels | Title | Chars | Jump |
| :--- | :---: | :--- | :--- | ---: | :---: |
| `2026-04-23` | `Pinned` | `Song Lyrics` | **ஶ்ரீ அருணாசல அஷ்டகம்** | 1009 | [Open](./notes/2026-04-23_ஶ்ரீ-அருணாசல-அஷ்டகம்_25523878.md) |
| `2026-01-15` | `Pinned` | `Song Lyrics` | **பஞ்ச புராணம்** | 12512 | [Open](./notes/2026-01-15_பஞ்ச-புராணம்_37267000.md) |
| `2025-11-23` | `Pinned` | `Song Lyrics` | **5. இல்வாழ்க்கை** | 1381 | [Open](./notes/2025-11-23_5-இல்வாழ்க்கை_82253981.md) |
| `2025-11-22` | `Pinned` | `Song Lyrics`, `Thirukkural` | **4. அறன் வலியுறுத்தல்!** | 1602 | [Open](./notes/2025-11-22_4-அறன்-வலியுறுத்தல்_30573715.md) |
| `2025-11-22` | `Pinned` | `Song Lyrics`, `Thirukkural` | **2. வான் சிறப்பு!** | 1679 | [Open](./notes/2025-11-22_2-வான்-சிறப்பு_22690469.md) |
| `2025-11-22` | `Pinned` | `Song Lyrics`, `Thirukkural` | **1. கடவுள் வாழ்த்து!** | 1574 | [Open](./notes/2025-11-22_1-கடவுள்-வாழ்த்து_41124181.md) |
| `2025-11-16` | `Pinned` | `Song Lyrics` | **திருவாரூர் தில்லைவாழ் அந்தணர்தம் சுந்தரர்** | 3671 | [Open](./notes/2025-11-16_திருவாரூர்-தில்லைவாழ்-அந்தணர்தம்-சுந்தரர்_10102277.md) |
| `2025-11-15` | `Pinned` | `Song Lyrics` | **"Thirunavukkarasar thudhi" - Thirunavukkarasar praise** | 233 | [Open](./notes/2025-11-15_thirunavukkarasar-thudhi-thirunavukkarasar-praise_32400736.md) |
| `2025-11-10` | `Pinned` | `Song Lyrics` | **அருபெருஞ்சோதி அகவல் - Part 2** | 17711 | [Open](./notes/2025-11-10_அருபெருஞ்சோதி-அகவல்-part-2_51859064.md) |
| `2025-11-10` | `Pinned` | `Song Lyrics` | **அருட்பெருஞ்ஜோதி அகவல்** | 19694 | [Open](./notes/2025-11-10_அருட்பெருஞ்ஜோதி-அகவல்_19611708.md) |
| `2025-11-10` | `Pinned` | `Song Lyrics` | **திருவாசக மந்திர பாடல்!** | 1264 | [Open](./notes/2025-11-10_திருவாசக-மந்திர-பாடல்_49404945.md) |
| `2025-11-07` | `Pinned` | `Song Lyrics` | **கந்த சஷ்டி சாரம்! சாரமிர்தம்!** | 3051 | [Open](./notes/2025-11-07_கந்த-சஷ்டி-சாரம்-சாரமிர்தம்_07504371.md) |
| `2025-11-02` | `Pinned` | `Song Lyrics` | **அபிராமி அந்தாதி** | 12055 | [Open](./notes/2025-11-02_அபிராமி-அந்தாதி_192b1cc7.md) |
| `2025-09-11` | `Pinned` | `Song Lyrics` | **பழனி திருப்புகழ் 156!** | 698 | [Open](./notes/2025-09-11_பழனி-திருப்புகழ்-156_89964631.md) |
| `2025-09-11` | `Pinned` | `Song Lyrics` | **திருத்தணிகை திருப்புகழ் 269!** | 762 | [Open](./notes/2025-09-11_திருத்தணிகை-திருப்புகழ்-269_41611207.md) |
| `2025-08-27` | `Pinned` | `Song Lyrics` | **விநாயகர் அகவல்** | 2463 | [Open](./notes/2025-08-27_விநாயகர்-அகவல்_57576479.md) |
| `2025-07-12` | `Pinned` | `Song Lyrics` | **சிவய நம  ஓம் அங்க ஓங்க  இங்க \| தரிசனம்** | 19847 | [Open](./notes/2025-07-12_சிவய-நம-ஓம்-அங்க-ஓங்க-இங்க-தரிசனம்_65054249.md) |
| `2025-04-14` | `Pinned` | `Song Lyrics` | **முருகன் 1008 போற்றி - 2** | 8515 | [Open](./notes/2025-04-14_முருகன்-1008-போற்றி-2_80505077.md) |
| `2025-03-19` | `Pinned` | `Song Lyrics` | **திருப்புகழ்  'ஏறுமயில் ஏறி'** | 379 | [Open](./notes/2025-03-19_திருப்புகழ்-ஏறுமயில்-ஏறி_15662055.md) |
| `2025-02-27` | `Pinned` | `Song Lyrics` | **ஶிவாஷ்டகம் Shivashtakam** | 2617 | [Open](./notes/2025-02-27_ஶிவாஷ்டகம்-shivashtakam_13928420.md) |
| `2025-02-24` | `Pinned` | `Song Lyrics` | **காஞ்சி மகா பெரியவா விழி கிடைக்குமா!** | 507 | [Open](./notes/2025-02-24_காஞ்சி-மகா-பெரியவா-விழி-கிடைக்குமா_41937541.md) |
| `2025-01-14` | `Pinned` | `Song Lyrics` | **நடராஜர் பத்து** | 5544 | [Open](./notes/2025-01-14_நடராஜர்-பத்து_75276572.md) |
| `2024-12-01` | `Pinned` | `Song Lyrics` | **அருட்பெருஞ்சோதி - Part 3** | 19836 | [Open](./notes/2024-12-01_அருட்பெருஞ்சோதி-part-3_08728941.md) |
| `2024-12-01` | `Pinned` | `Song Lyrics` | **ஸ்ரீ ரேணுகாதேவி அஷ்டோத்திரம்** | 3232 | [Open](./notes/2024-12-01_ஸ்ரீ-ரேணுகாதேவி-அஷ்டோத்திரம்_24410927.md) |
| `2024-12-01` | `Pinned` | `Song Lyrics` | **முருகன் 1008 போற்றி** | 19754 | [Open](./notes/2024-12-01_முருகன்-1008-போற்றி_98225792.md) |
| `2024-12-01` | `Pinned` | `Song Lyrics` | **திருவாசக மந்திர பாடல்!** | 460 | [Open](./notes/2024-12-01_திருவாசக-மந்திர-பாடல்_99878901.md) |
| `2024-12-01` | `Pinned` | `Song Lyrics` | **முருகத் திருவடி போற்றி!** | 299 | [Open](./notes/2024-12-01_முருகத்-திருவடி-போற்றி_18872644.md) |
| `2024-12-01` | `Pinned` | `Song Lyrics` | **அருட்பெருஞ்சோதி - Part 4** | 1347 | [Open](./notes/2024-12-01_அருட்பெருஞ்சோதி-part-4_58597234.md) |
| `2024-12-01` | `Pinned` | `Song Lyrics` | **தில்லை திருமுறை பதிகங்கள் 07** | 329 | [Open](./notes/2024-12-01_தில்லை-திருமுறை-பதிகங்கள்-07_94201059.md) |
| `2024-10-08` | `Pinned` | `Song Lyrics` | **சிவ சுப்ரமணிய சித்தி கவசம்** | 986 | [Open](./notes/2024-10-08_சிவ-சுப்ரமணிய-சித்தி-கவசம்_a4aed78a.md) |
| `2024-08-29` | `Pinned` | `Song Lyrics` | **வேல் மாறல் (Original)** | 10510 | [Open](./notes/2024-08-29_வேல்-மாறல்-original_73951646.md) |
| `2024-07-01` | `Pinned` | `Song Lyrics` | **சிந்தியுங்க சிவயநம ஓம்!** | 410 | [Open](./notes/2024-07-01_சிந்தியுங்க-சிவயநம-ஓம்_96986855.md) |
| `2024-04-09` | `Pinned` | — | **தாரக மந்திரம் \| அஷ்ட நாதங்கள்** | 3969 | [Open](./notes/2024-04-09_தாரக-மந்திரம்-அஷ்ட-நாதங்கள்_25319877.md) |
| `2024-04-09` | `Pinned` | — | **பஞ்சதசாக்ஷரீ மந்திரம்** | 342 | [Open](./notes/2024-04-09_பஞ்சதசாக்ஷரீ-மந்திரம்_36067292.md) |
| `2024-04-09` | `Pinned` | — | **ஸ்ரீ வித்தை பஞ்சதசாக்ஷரீ மந்த்ரம்** | 13743 | [Open](./notes/2024-04-09_ஸ்ரீ-வித்தை-பஞ்சதசாக்ஷரீ-மந்த்ரம்_49789741.md) |
| `2024-04-09` | `Pinned` | — | **ஶ்ரீலலிதா த்ரிஸதீ நாமாவளி** | 9170 | [Open](./notes/2024-04-09_ஶ்ரீலலிதா-த்ரிஸதீ-நாமாவளி_77841623.md) |
| `2024-04-09` | `Pinned` | — | **தாரக மந்திரம் \| ழௌங் \| ழௌஞ் \| ழௌம் \| ழௌழ்** | 1874 | [Open](./notes/2024-04-09_தாரக-மந்திரம்-ழௌங்-ழௌஞ்-ழௌம்-ழௌழ்_47054843.md) |
| `2024-04-07` | `Pinned` | — | **மாதா தீட்சை** | 698 | [Open](./notes/2024-04-07_மாதா-தீட்சை_c453e2c9.md) |
| `2024-04-05` | `Pinned` | — | **தத்துவ ஞானயோக மந்திராதி** | 19990 | [Open](./notes/2024-04-05_தத்துவ-ஞானயோக-மந்திராதி_71359984.md) |
| `2024-04-05` | `Pinned` | — | **ஆறு ஆதாரங்கள்** | 475 | [Open](./notes/2024-04-05_ஆறு-ஆதாரங்கள்_63005837.md) |
| `2024-04-04` | `Pinned` | — | **தத்துவ ஞான யோக மந்திராதி 5** | 11410 | [Open](./notes/2024-04-04_தத்துவ-ஞான-யோக-மந்திராதி-5_07603800.md) |
| `2024-04-04` | `Pinned` | — | **தத்துவ ஞான யோக மந்திராதி 4** | 18743 | [Open](./notes/2024-04-04_தத்துவ-ஞான-யோக-மந்திராதி-4_90281701.md) |
| `2024-04-04` | `Pinned` | — | **தத்துவ ஞானயோக மந்திராதி 3** | 19570 | [Open](./notes/2024-04-04_தத்துவ-ஞானயோக-மந்திராதி-3_17592514.md) |
| `2024-04-04` | `Pinned` | — | **தத்துவ ஞானயோகமந்திராதி - 2** | 19999 | [Open](./notes/2024-04-04_தத்துவ-ஞானயோகமந்திராதி-2_98254507.md) |
| `2024-04-04` | `Pinned` | — | **அகத்தியர் \| 16 தரிசனங்கள்** | 19754 | [Open](./notes/2024-04-04_அகத்தியர்-16-தரிசனங்கள்_76049998.md) |
| `2024-04-03` | `Pinned` | — | **இல்லற தர்மம். .!** | 3136 | [Open](./notes/2024-04-03_இல்லற-தர்மம்_42325029.md) |
| `2024-04-02` | `Pinned` | — | **ஐந்து யோக முறைகள்** | 1379 | [Open](./notes/2024-04-02_ஐந்து-யோக-முறைகள்_94786576.md) |
| `2024-04-02` | `Pinned` | — | **பீஜ மந்திரம்** | 960 | [Open](./notes/2024-04-02_பீஜ-மந்திரம்_22236491.md) |
| `2024-04-02` | `Pinned` | — | **தசதீட்சை** | 3830 | [Open](./notes/2024-04-02_தசதீட்சை_53370420.md) |
| `2024-04-02` | `Pinned` | — | **அகத்தியர் மகிரிஷி - மந்திர வாள்** | 7663 | [Open](./notes/2024-04-02_அகத்தியர்-மகிரிஷி-மந்திர-வாள்_13066870.md) |