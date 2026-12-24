# Reference verification log

Every entry in `references.bib` was verified on 2026-12-20 via the listed
method. DOI entries were resolved against the Crossref REST API
(`api.crossref.org/works/<doi>`) or DataCite (`api.datacite.org/dois/<doi>`);
the returned title/authors/year were compared with the entry. arXiv IDs were
resolved via the arXiv API. Venue pages (PMLR/JMLR/OpenReview/docs sites)
were fetched and returned HTTP 200.

| Key | Verification | Source | Status |
|---|---|---|---|
| redmon2016yolo | Crossref DOI 10.1109/CVPR.2016.91 → title+Redmon+2016 match | crossref | verified |
| ren2017faster | Crossref DOI 10.1109/TPAMI.2016.2577031 → match | crossref | verified |
| lin2014coco | Crossref DOI 10.1007/978-3-319-10602-1_48 → match | crossref | verified |
| everingham2010voc | Crossref DOI 10.1007/s11263-009-0275-4 → match | crossref | verified |
| carion2020detr | Crossref DOI 10.1007/978-3-030-58452-8_13 → match | crossref | verified |
| zhao2024rtdetr | Crossref DOI 10.1109/CVPR52733.2024.01605 → "DETRs Beat YOLOs…" (first draft DOI 01656 was a different paper; corrected) | crossref | verified |
| wang2024yolov10 | arXiv API 2405.14458 → title match | arxiv | verified |
| bochkovskiy2020yolov4 | arXiv API 2004.10934 → title match | arxiv | verified |
| khanam2024yolov11 | arXiv API 2410.17725 → title match | arxiv | verified |
| ultralytics_yolo26 | docs.ultralytics.com/models/yolo26/ → HTTP 200; version pinned from repo lock | web | verified |
| padilla2021metrics | Crossref DOI 10.3390/electronics10030279 → match | crossref | verified |
| deng2009imagenet | Crossref DOI 10.1109/CVPR.2009.5206848 → match | crossref | verified |
| tan2019efficientnet | proceedings.mlr.press/v97/tan19a.html → HTTP 200 | web | verified |
| sandler2018mobilenetv2 | Crossref DOI 10.1109/CVPR.2018.00474 → match | crossref | verified |
| hu2018senet | Crossref DOI 10.1109/CVPR.2018.00745 → match | crossref | verified |
| loshchilov2019adamw | OpenReview Bkg6RiCqY7 → HTTP 200; arXiv 1711.05101 → title match | web+arxiv | verified |
| loshchilov2017sgdr | OpenReview Skq89Scxx → HTTP 200; arXiv 1608.03983 → title match | web+arxiv | verified |
| szegedy2016smooth | Crossref DOI 10.1109/CVPR.2016.308 → match | crossref | verified |
| paszke2019pytorch | arXiv API 1912.01703 → title match | arxiv | verified |
| silvestre2019afid | Crossref DOI 10.2478/aut-2019-0035 → match | crossref | verified |
| bergmann2019mvtec | Crossref DOI 10.1109/CVPR.2019.00982 → match | crossref | verified |
| bergmann2021mvtec | Crossref DOI 10.1007/s11263-020-01400-4 → match | crossref | verified |
| roth2022patchcore | Crossref DOI 10.1109/CVPR52688.2022.01392 → match | crossref | verified |
| kumar2008survey | Crossref DOI 10.1109/TIE.1930.896476 → "Computer-Vision-Based Fabric Defect Detection: A Survey", Kumar, 2008 (legacy IEEE DOI confirmed) | crossref | verified |
| ngan2011survey | Crossref DOI 10.1016/j.imavis.2011.02.002 → match | crossref | verified |
| hanbay2016survey | Crossref DOI 10.1016/j.ijleo.2016.09.110 → match | crossref | verified |
| jing2022mobileunet | Crossref DOI 10.1177/0040517520928604 → match | crossref | verified |
| mao2025yoloreview | Crossref DOI 10.3390/s25072270 → match | crossref | verified |
| nath2026bdfd9 | DataCite DOI 10.17632/z49cc7zvfc.3 → title/creators/CC-BY-4.0 match | datacite | verified |
| jung2025stitchingnet | Crossref DOI 10.1093/jcde/qwaf037 → match | crossref | verified |
| jung2025stitchdata | DataCite DOI 10.17632/6tdthsjgfc.1 → creators Jung+Kim, CC BY-NC 4.0 | datacite | verified |
| abdallah2026yolo11seams | Crossref DOI 10.3390/textiles6030082 → match | crossref | verified |
| benabdallah2026sewingyolo11 | Crossref DOI 10.1080/00405000.2026.2719013 → match | crossref | verified |
| rjta2025yolov8sewing | Crossref search → DOI 10.1108/rjta-06-2025-0120 title match | crossref | verified |
| tekstilec2025sewing | Crossref search → DOI 10.14502/tekstilec.68.2025144 title match | crossref | verified |
| geirhos2020shortcut | Crossref DOI 10.1038/s42256-020-00257-z → match | crossref | verified |
| guo2017calibration | proceedings.mlr.press/v70/guo17a.html → HTTP 200 | web | verified |
| naeini2015ece | Crossref DOI 10.1609/aaai.v29i1.9602 → match (authors Pakdaman Naeini/Cooper/Hauskrecht) | crossref | verified |
| hendrycks2017baseline | arXiv API 1610.02136 → title match (first draft ID 1610.02357 was Xception; corrected) | arxiv | verified |
| efron1979bootstrap | Crossref DOI 10.1214/aos/1176344552 → match | crossref | verified |
| kaufman2012leakage | Crossref DOI 10.1145/2382577.2382579 → match; author list corrected to Kaufman/Rosset/Perlich/Stitelman | crossref | verified |
| roberts2017blocked | Crossref DOI 10.1111/ecog.02881 → match | crossref | verified |
| kapoor2023leakage | Crossref DOI 10.1016/j.patter.2023.100804 → match | crossref | verified |
| zech2018hospital | Crossref DOI 10.1371/journal.pmed.1002683 → match | crossref | verified |
| torralba2011bias | Crossref DOI 10.1109/CVPR.2011.5995347 → match | crossref | verified |
| recht2019imagenet | proceedings.mlr.press/v97/recht19a.html → HTTP 200 | web | verified |
| cawley2010overfit | jmlr.org/papers/v11/cawley10a.html → HTTP 200 | web | verified |
| raschka2018evaluation | arXiv API 1811.12808 → title match | arxiv | verified |
| onnxruntime | onnxruntime.ai → HTTP 200; version pinned from requirements | web | verified |
| ishakian2018serving | Crossref DOI 10.1109/IC2E.2018.00052 → match (first draft DOI 00034 was a different paper; corrected) | crossref | verified |
| jonas2019berkeley | arXiv API 1902.03383 → title match | arxiv | verified |
| mitchell2019modelcard | Crossref DOI 10.1145/3287560.3287596 → match | crossref | verified |
| gebru2021datasheets | Crossref DOI 10.1145/3458723 → match | crossref | verified |

## Dropped during verification
- Draft DOI guesses that resolved to wrong papers (RT-DETR, Ishakian,
  Kumar TIE suffix typo) were replaced by the correct DOIs above.
- YOLO26 has no arXiv paper at audit time → cited as verified software
  documentation instead of a paper.
- FabricSpotDefect (10.1016/j.dib.2024.111165) was considered but not
  cited since it is not load-bearing; left out rather than padded.
- A "ZJU-Leaper" entry could not be verified to a matching
  title/DOI → dropped.
