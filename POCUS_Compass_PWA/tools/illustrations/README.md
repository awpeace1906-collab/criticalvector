# Ultrasound illustrations

1. `cardiac.py` and `rest.py` draw each view: label-free `base/`, label layer `labels/`, app image `out/`.
2. `refined/` holds the finished picture used under the labels. 29 came from an image model (ElevenLabs, gpt-image-2.5-sunburst) working from the drawing; `align.py` fits each render back onto its drawing so the labels land on the anatomy. Four (s02-7, s02-13, s04-14, s04-16) were finished locally with `soften.py`. s01-1 is a plain diagram whose drawing is in the label layer, so the app uses `both/s01-1.jpg` with no toggle.
3. Real scans given to the model for appearance, all public domain or CC0 on Wikimedia Commons: Echocardiogram 4chambers; PLAX Mmode; Maximum length of spleen on ultrasonography; Ultrasonography of abdominal aortic aneurysm with mural thrombus; Ultrasonography of sludge and gallstones; Ultrasonography of deep vein thrombosis of the femoral vein.

Copy `out/<id>.jpg` and `labels/<id>.png` (as `<id>-labels.png`) into `content/images`, bump `CACHE_NAME` in `sw.js`, re-sync `ios/POCUSCompass/Resources/content`, then run `tools/build_native_content.py` and `tools/check_native_content.py`.
