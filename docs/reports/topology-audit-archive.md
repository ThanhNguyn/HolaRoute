# Báo cáo kiểm toán topology

- GeoJSON đã validate: `data\processed\hoa-lac-valid.geojson`
- OSM node_id nguồn: `data\processed\osm\hoa-lac-bbox-extract.osm.pbf`
- CRS đầu ra: `EPSG:4326`; CRS tính chiều dài: `EPSG:32648`
- Chỉ nối tại node OSM dùng chung và cùng chữ ký `bridge/tunnel/layer`; không tự snap near-miss.
- Không đánh giá/cập nhật quyền đi. `tags_json` được giữ nguyên; `unknown` không được nâng thành `allowed`.

## Tổng quan

| Chỉ số | Trước | Sau / kết quả |
|---|---:|---:|
| Node hình học đầu mút (phân biệt tầng) | 1187 | 1435 |
| Edge | 944 | 1768 |
| Node OSM chung cùng tầng | — | 1073 |
| Node junction chung hiện diện trong edge đầu ra | — | 1073 |
| T-junction có node OSM chung | — | 335 |
| Edge con mới tạo do split | — | 824 |
| Giao cắt khác tầng giữ nguyên | — | 56 |
| Node OSM dùng chung nhưng tag tầng mâu thuẫn | — | 56 |
| Barrier node trên edge đầu ra | — | 10 |

Số node trước/sau là số tọa độ đầu mút duy nhất trong EPSG:32648 (làm tròn 1 µm), phân biệt theo tầng; không phải tổng node OSM trong bbox.

## Node OSM chung nhưng khác tầng

Các node dưới được giữ tách theo chữ ký tầng; không tạo split/join tại node mâu thuẫn.

| OSM node | Way và chữ ký bridge/tunnel/layer |
|---:|---|
| 10902019861 | way/595787166[bridge=no,tunnel=no,layer=0]; way/1173349930[bridge=yes,tunnel=no,layer=1] |
| 8830877847 | way/954125539[bridge=no,tunnel=no,layer=0]; way/954126412[bridge=yes,tunnel=no,layer=1] |
| 8830867590 | way/954125540[bridge=no,tunnel=no,layer=0]; way/954126415[bridge=yes,tunnel=no,layer=1] |
| 5677458649 | way/954126412[bridge=yes,tunnel=no,layer=1]; way/954126413[bridge=no,tunnel=no,layer=0] |
| 8830867589 | way/954126414[bridge=no,tunnel=no,layer=0]; way/954126415[bridge=yes,tunnel=no,layer=1] |
| 9884962546 | way/1078183538[bridge=yes,tunnel=no,layer=1]; way/1325575749[bridge=no,tunnel=no,layer=0] |
| 9884962547 | way/1078183538[bridge=yes,tunnel=no,layer=1]; way/1109241088[bridge=no,tunnel=no,layer=0] |
| 10902019884 | way/1117982205[bridge=no,tunnel=no,layer=0]; way/1173349934[bridge=yes,tunnel=no,layer=1] |
| 10902056412 | way/1173349929[bridge=no,tunnel=no,layer=0]; way/1173349933[bridge=yes,tunnel=no,layer=1] |
| 10902056408 | way/1173349930[bridge=yes,tunnel=no,layer=1]; way/1325575750[bridge=no,tunnel=no,layer=0] |
| 10902056414 | way/1173349933[bridge=yes,tunnel=no,layer=1]; way/1325575760[bridge=no,tunnel=no,layer=0] |
| 10902019846 | way/1173349934[bridge=yes,tunnel=no,layer=1]; way/1173349938[bridge=no,tunnel=no,layer=0] |
| 11037157026 | way/1188624810[bridge=no,tunnel=no,layer=0]; way/1188624820[bridge=yes,tunnel=no,layer=1] |
| 11037157042 | way/1188624812[bridge=no,tunnel=no,layer=0]; way/1188624814[bridge=yes,tunnel=no,layer=1] |
| 11037157028 | way/1188624814[bridge=yes,tunnel=no,layer=1]; way/1569959959[bridge=no,tunnel=no,layer=0] |
| 5677458631 | way/1188624818[bridge=no,tunnel=no,layer=0]; way/1188624820[bridge=yes,tunnel=no,layer=1] |
| 11953474408 | way/1289075477[bridge=no,tunnel=no,layer=0]; way/1569620585[bridge=no,tunnel=no,layer=1] |
| 14244741928 | way/1289075478[bridge=no,tunnel=no,layer=0]; way/1564583410[bridge=no,tunnel=no,layer=1] |
| 12205038771 | way/1318794019[bridge=no,tunnel=no,layer=0]; way/1318794020[bridge=yes,tunnel=no,layer=1] |
| 12205038770 | way/1318794020[bridge=yes,tunnel=no,layer=1]; way/1569620564[bridge=no,tunnel=no,layer=0] |
| 11082971959 | way/1318794021[bridge=no,tunnel=no,layer=0]; way/1318794022[bridge=yes,tunnel=no,layer=1] |
| 12205038772 | way/1318794022[bridge=yes,tunnel=no,layer=1]; way/1569628720[bridge=no,tunnel=no,layer=0] |
| 12205071325 | way/1318794029[bridge=yes,tunnel=no,layer=1]; way/1569047694[bridge=no,tunnel=no,layer=0] |
| 12205071326 | way/1318794029[bridge=yes,tunnel=no,layer=1]; way/1318794030[bridge=no,tunnel=no,layer=0] |
| 12205071417 | way/1318794049[bridge=no,tunnel=no,layer=0]; way/1318794050[bridge=yes,tunnel=no,layer=1] |
| 12205071415 | way/1318794050[bridge=yes,tunnel=no,layer=1]; way/1569630629[bridge=no,tunnel=no,layer=0] |
| 12205071371 | way/1318794051[bridge=no,tunnel=no,layer=0]; way/1318794052[bridge=yes,tunnel=no,layer=1] |
| 12205071373 | way/1318794052[bridge=yes,tunnel=no,layer=1]; way/1318794059[bridge=no,tunnel=no,layer=0] |
| 12205071442 | way/1318794061[bridge=no,tunnel=no,layer=0]; way/1318794062[bridge=yes,tunnel=no,layer=1] |
| 12205071443 | way/1318794062[bridge=yes,tunnel=no,layer=1]; way/1318794063[bridge=no,tunnel=no,layer=0] |
| 14307879327 | way/1365017480[bridge=no,tunnel=no,layer=0]; way/1570543810[bridge=yes,tunnel=no,layer=1] |
| 14244741925 | way/1564583401[bridge=no,tunnel=no,layer=0]; way/1564583408[bridge=no,tunnel=no,layer=1] |
| 14244741945 | way/1564583404[bridge=no,tunnel=no,layer=0]; way/1569620585[bridge=no,tunnel=no,layer=1] |
| 14244741926 | way/1564583407[bridge=no,tunnel=no,layer=0]; way/1564583408[bridge=no,tunnel=no,layer=1] |
| 11953474410 | way/1564583409[bridge=no,tunnel=no,layer=0]; way/1564583410[bridge=no,tunnel=no,layer=1] |
| 14251159187 | way/1565093166[bridge=no,tunnel=no,layer=0]; way/1565093167[bridge=yes,tunnel=no,layer=1] |
| 14251159188 | way/1565093167[bridge=yes,tunnel=no,layer=1]; way/1570303148[bridge=no,tunnel=no,layer=0] |
| 14251159190 | way/1565093168[bridge=yes,tunnel=no,layer=1]; way/1565093169[bridge=no,tunnel=no,layer=0] |
| 14251159189 | way/1565093168[bridge=yes,tunnel=no,layer=1]; way/1570303150[bridge=no,tunnel=no,layer=0] |
| 14251160948 | way/1565093196[bridge=no,tunnel=no,layer=0]; way/1565093198[bridge=yes,tunnel=no,layer=1] |
| 14251160953 | way/1565093197[bridge=no,tunnel=no,layer=0]; way/1565093198[bridge=yes,tunnel=no,layer=1] |
| 14251160758 | way/1565093199[bridge=no,tunnel=no,layer=0]; way/1565093200[bridge=yes,tunnel=no,layer=1] |
| 14251160954 | way/1565093200[bridge=yes,tunnel=no,layer=1]; way/1565093201[bridge=no,tunnel=no,layer=0] |
| 14307879323 | way/1569585196[bridge=no,tunnel=no,layer=0]; way/1570543803[bridge=yes,tunnel=no,layer=1] |
| 14298767281 | way/1569628663[bridge=no,tunnel=no,layer=0]; way/1569628665[bridge=yes,tunnel=no,layer=1] |
| 14298767282 | way/1569628664[bridge=no,tunnel=no,layer=0]; way/1569628665[bridge=yes,tunnel=no,layer=1] |
| 14299078016 | way/1569659652[bridge=no,tunnel=no,layer=0]; way/1570538089[bridge=yes,tunnel=no,layer=1] |
| 14301481090 | way/1569908844[bridge=no,tunnel=no,layer=0]; way/1570538095[bridge=yes,tunnel=no,layer=1] |
| 14305179545 | way/1570248957[bridge=no,tunnel=no,layer=0]; way/1570538089[bridge=yes,tunnel=no,layer=1] |
| 14307830860 | way/1570280391[bridge=no,tunnel=no,layer=0]; way/1570538095[bridge=yes,tunnel=no,layer=1] |
| 14305648508 | way/1570281217[bridge=no,tunnel=no,layer=0]; way/1570308550[bridge=yes,tunnel=no,layer=1] |
| 14305648510 | way/1570308550[bridge=yes,tunnel=no,layer=1]; way/1570330646[bridge=no,tunnel=no,layer=0] |
| 14305648515 | way/1570308562[bridge=no,tunnel=no,layer=0]; way/1570543794[bridge=yes,tunnel=no,layer=1] |
| 14305648514 | way/1570543792[bridge=no,tunnel=no,layer=0]; way/1570543794[bridge=yes,tunnel=no,layer=1] |
| 14307879325 | way/1570543801[bridge=no,tunnel=no,layer=0]; way/1570543803[bridge=yes,tunnel=no,layer=1] |
| 14305720553 | way/1570543806[bridge=no,tunnel=no,layer=0]; way/1570543810[bridge=yes,tunnel=no,layer=1] |

> **Giới hạn downstream:** `build_graph_from_geojson.py` hiện ghép node chỉ theo tọa độ đầu mút, không đọc chữ ký tầng. Nếu node khác tầng cùng OSM ID đã là đầu mút, graph builder có thể ghép lại dù file nodes giữ hai bản ghi. Không thể khắc phục điều này trong script này mà không sửa builder hoặc làm lệch tọa độ; cần xử lý trước khi dùng graph cho routing.

## T-junction không có node chung — cần kiểm chứng thủ công

Tìm endpoint cùng tầng cách phần interior của way khác tối đa 5.0 m: **958**. Không điểm nào được tự nối.

| Way endpoint | Way interior | Khoảng cách (m) | Bridge/Tunnel/Layer | Điểm UTM 48N (m) |
|---:|---:|---:|---|---|
| 1570303320 | 1364735085 | 0.638 | bridge=no,tunnel=no,layer=0 | 552449.652, 2322206.28 |
| 1570303327 | 1364735085 | 0.638 | bridge=no,tunnel=no,layer=0 | 552449.652, 2322206.28 |
| 595787150 | 1569621073 | 0.875 | bridge=no,tunnel=no,layer=0 | 551792.681, 2322036.135 |
| 1569899988 | 1569621073 | 0.875 | bridge=no,tunnel=no,layer=0 | 551792.681, 2322036.135 |
| 1569899993 | 1569621073 | 0.875 | bridge=no,tunnel=no,layer=0 | 551792.681, 2322036.135 |
| 1569621069 | 1569592404 | 0.966 | bridge=no,tunnel=no,layer=0 | 551855.859, 2322123.921 |
| 1569621071 | 1569592404 | 0.966 | bridge=no,tunnel=no,layer=0 | 551855.859, 2322123.921 |
| 1569905623 | 1569652007 | 1.016 | bridge=no,tunnel=no,layer=0 | 552078.214, 2321649.912 |
| 1569905624 | 1569652007 | 1.016 | bridge=no,tunnel=no,layer=0 | 552078.214, 2321649.912 |
| 1569905609 | 1569652007 | 1.040 | bridge=no,tunnel=no,layer=0 | 552076.756, 2321657.367 |
| 1569905612 | 1569652007 | 1.040 | bridge=no,tunnel=no,layer=0 | 552076.756, 2321657.367 |
| 1569638357 | 1569638340 | 1.041 | bridge=no,tunnel=no,layer=0 | 552194.337, 2321532.262 |
| 1569638359 | 1569638340 | 1.041 | bridge=no,tunnel=no,layer=0 | 552194.337, 2321532.262 |
| 1569959252 | 1569655972 | 1.072 | bridge=no,tunnel=no,layer=0 | 551905.755, 2321675.526 |
| 1569959255 | 1569655972 | 1.072 | bridge=no,tunnel=no,layer=0 | 551905.755, 2321675.526 |
| 1570238788 | 1570238783 | 1.112 | bridge=no,tunnel=no,layer=0 | 552326.577, 2321855.666 |
| 1570238790 | 1570238783 | 1.112 | bridge=no,tunnel=no,layer=0 | 552326.577, 2321855.666 |
| 1569621062 | 1569621070 | 1.127 | bridge=no,tunnel=no,layer=0 | 551788.234, 2322049.136 |
| 1569621073 | 1569621070 | 1.127 | bridge=no,tunnel=no,layer=0 | 551788.234, 2322049.136 |
| 1569621071 | 1569627993 | 1.141 | bridge=no,tunnel=no,layer=0 | 551829.106, 2322117.419 |
| 1569897465 | 1569627993 | 1.141 | bridge=no,tunnel=no,layer=0 | 551829.106, 2322117.419 |
| 1570245395 | 1570242135 | 1.143 | bridge=no,tunnel=no,layer=0 | 553270.377, 2322408.121 |
| 1570245398 | 1570242135 | 1.143 | bridge=no,tunnel=no,layer=0 | 553270.377, 2322408.121 |
| 1289075484 | 1216158211 | 1.187 | bridge=no,tunnel=no,layer=0 | 553846.56, 2322156.528 |
| 1569617631 | 1216158211 | 1.187 | bridge=no,tunnel=no,layer=0 | 553846.56, 2322156.528 |
| 1569621066 | 1569592404 | 1.214 | bridge=no,tunnel=no,layer=0 | 551920.842, 2322086.018 |
| 1569621069 | 1569592404 | 1.214 | bridge=no,tunnel=no,layer=0 | 551920.842, 2322086.018 |
| 1569959252 | 1569956894 | 1.224 | bridge=no,tunnel=no,layer=0 | 551865.615, 2321682.174 |
| 1569959253 | 1569956894 | 1.224 | bridge=no,tunnel=no,layer=0 | 551865.615, 2321682.174 |
| 1570246376 | 1570312259 | 1.253 | bridge=no,tunnel=no,layer=0 | 551283.733, 2323465.155 |
| 1570246378 | 1570312259 | 1.253 | bridge=no,tunnel=no,layer=0 | 551283.733, 2323465.155 |
| 1570274485 | 1570274480 | 1.264 | bridge=no,tunnel=no,layer=0 | 551293.986, 2323513.564 |
| 1570274487 | 1570274480 | 1.264 | bridge=no,tunnel=no,layer=0 | 551293.986, 2323513.564 |
| 1570318271 | 1570281217 | 1.352 | bridge=no,tunnel=no,layer=0 | 552494.147, 2321873.538 |
| 1570318272 | 1570281217 | 1.352 | bridge=no,tunnel=no,layer=0 | 552494.147, 2321873.538 |
| 1569621071 | 1569621070 | 1.362 | bridge=no,tunnel=no,layer=0 | 551829.106, 2322117.419 |
| 1569897465 | 1569621070 | 1.362 | bridge=no,tunnel=no,layer=0 | 551829.106, 2322117.419 |
| 1569621069 | 1569627992 | 1.363 | bridge=no,tunnel=no,layer=0 | 551855.859, 2322123.921 |
| 1569621071 | 1569627992 | 1.363 | bridge=no,tunnel=no,layer=0 | 551855.859, 2322123.921 |
| 1213862157 | 1241374528 | 1.366 | bridge=no,tunnel=no,layer=0 | 553886.059, 2321164.095 |
| 1569621065 | 1569592405 | 1.379 | bridge=no,tunnel=no,layer=0 | 551929.466, 2322053.739 |
| 1569621066 | 1569592405 | 1.379 | bridge=no,tunnel=no,layer=0 | 551929.466, 2322053.739 |
| 1570280392 | 1570280734 | 1.379 | bridge=no,tunnel=no,layer=0 | 552953.74, 2322420.645 |
| 1570280393 | 1570280734 | 1.379 | bridge=no,tunnel=no,layer=0 | 552953.74, 2322420.645 |
| 1570246375 | 954137115 | 1.381 | bridge=no,tunnel=no,layer=0 | 551208.752, 2323461.349 |
| 1570284459 | 954137115 | 1.381 | bridge=no,tunnel=no,layer=0 | 551208.752, 2323461.349 |
| 1569905617 | 1569655972 | 1.400 | bridge=no,tunnel=no,layer=0 | 552040.575, 2321644.205 |
| 1569905620 | 1569655972 | 1.400 | bridge=no,tunnel=no,layer=0 | 552040.575, 2321644.205 |
| 1570280686 | 1570280675 | 1.433 | bridge=no,tunnel=no,layer=0 | 553763.911, 2321340.779 |
| 1570306268 | 1570280675 | 1.433 | bridge=no,tunnel=no,layer=0 | 553763.911, 2321340.779 |
| 1569621065 | 1569592405 | 1.460 | bridge=no,tunnel=no,layer=0 | 551898.207, 2321992.558 |
| 1569621074 | 1569592405 | 1.460 | bridge=no,tunnel=no,layer=0 | 551898.207, 2321992.558 |
| 1570318579 | 1570312260 | 1.479 | bridge=no,tunnel=no,layer=0 | 551588.11, 2323173.446 |
| 1570318602 | 1570312260 | 1.479 | bridge=no,tunnel=no,layer=0 | 551588.11, 2323173.446 |
| 1213862157 | 1241374528 | 1.484 | bridge=no,tunnel=no,layer=0 | 553868.998, 2321163.648 |
| 1446456748 | 1569958646 | 1.488 | bridge=no,tunnel=no,layer=0 | 554110.391, 2322087.592 |
| 1570306270 | 1569958646 | 1.488 | bridge=no,tunnel=no,layer=0 | 554110.391, 2322087.592 |
| 1569903252 | 1569903218 | 1.532 | bridge=no,tunnel=no,layer=0 | 553298.809, 2322661.984 |
| 1569903254 | 1569903218 | 1.532 | bridge=no,tunnel=no,layer=0 | 553298.809, 2322661.984 |
| 1569984906 | 1569908840 | 1.548 | bridge=no,tunnel=no,layer=0 | 552372.285, 2322126.781 |
| 1569984909 | 1569908840 | 1.548 | bridge=no,tunnel=no,layer=0 | 552372.285, 2322126.781 |
| 1569638340 | 1569638348 | 1.557 | bridge=no,tunnel=no,layer=0 | 552205.758, 2321526.232 |
| 1569909539 | 1569905601 | 1.567 | bridge=no,tunnel=no,layer=0 | 551869.687, 2321716.098 |
| 1569909541 | 1569905601 | 1.567 | bridge=no,tunnel=no,layer=0 | 551869.687, 2321716.098 |
| 1569998477 | 1570237629 | 1.580 | bridge=no,tunnel=no,layer=0 | 552303.209, 2321830.325 |
| 1569998478 | 1570237629 | 1.580 | bridge=no,tunnel=no,layer=0 | 552303.209, 2321830.325 |
| 1569907114 | 1569958645 | 1.581 | bridge=no,tunnel=no,layer=0 | 554232.605, 2322091.598 |
| 1569960905 | 1569958645 | 1.581 | bridge=no,tunnel=no,layer=0 | 554232.605, 2322091.598 |
| 1570237624 | 1569903180 | 1.587 | bridge=no,tunnel=no,layer=0 | 552299.022, 2321849.404 |
| 1570237627 | 1569903180 | 1.587 | bridge=no,tunnel=no,layer=0 | 552299.022, 2321849.404 |
| 1570330311 | 1570312260 | 1.597 | bridge=no,tunnel=no,layer=0 | 551630.909, 2323162.931 |
| 1570330313 | 1570312260 | 1.597 | bridge=no,tunnel=no,layer=0 | 551630.909, 2323162.931 |
| 1570318274 | 1570280302 | 1.606 | bridge=no,tunnel=no,layer=0 | 552486.084, 2321905.586 |
| 1570318275 | 1570280302 | 1.606 | bridge=no,tunnel=no,layer=0 | 552486.084, 2321905.586 |
| 1569959249 | 1569608877 | 1.610 | bridge=no,tunnel=no,layer=0 | 553828.244, 2322086.731 |
| 1569959250 | 1569608877 | 1.610 | bridge=no,tunnel=no,layer=0 | 553828.244, 2322086.731 |
| 1570237628 | 1569998478 | 1.611 | bridge=no,tunnel=no,layer=0 | 552304.925, 2321829.821 |
| 1570237629 | 1569998478 | 1.611 | bridge=no,tunnel=no,layer=0 | 552304.925, 2321829.821 |
| 1570328577 | 1433296689 | 1.620 | bridge=no,tunnel=no,layer=0 | 552876.411, 2322111.643 |
| 1570281223 | 1570281221 | 1.629 | bridge=no,tunnel=no,layer=0 | 552443.828, 2321861.647 |
| 1570281224 | 1570281221 | 1.629 | bridge=no,tunnel=no,layer=0 | 552443.828, 2321861.647 |
| 1569621063 | 1569621061 | 1.643 | bridge=no,tunnel=no,layer=0 | 551855.723, 2321984.357 |
| 1569621074 | 1569621061 | 1.643 | bridge=no,tunnel=no,layer=0 | 551855.723, 2321984.357 |
| 1570318268 | 1570281217 | 1.651 | bridge=no,tunnel=no,layer=0 | 552498.561, 2321881.044 |
| 1570318270 | 1570281217 | 1.651 | bridge=no,tunnel=no,layer=0 | 552498.561, 2321881.044 |
| 1570280088 | 1570300290 | 1.658 | bridge=no,tunnel=no,layer=0 | 551208.467, 2323527.013 |
| 1570280089 | 1570300290 | 1.658 | bridge=no,tunnel=no,layer=0 | 551208.467, 2323527.013 |
| 1569909539 | 1569903180 | 1.662 | bridge=no,tunnel=no,layer=0 | 551910.953, 2321711.689 |
| 1569909542 | 1569903180 | 1.662 | bridge=no,tunnel=no,layer=0 | 551910.953, 2321711.689 |
| 1569630626 | 1570544392 | 1.667 | bridge=no,tunnel=no,layer=0 | 552996.653, 2323013.912 |
| 1569630628 | 1570544392 | 1.667 | bridge=no,tunnel=no,layer=0 | 552996.653, 2323013.912 |
| 1569620613 | 1564583405 | 1.694 | bridge=no,tunnel=no,layer=0 | 552202.342, 2321488.802 |
| 1569620619 | 1564583405 | 1.694 | bridge=no,tunnel=no,layer=0 | 552202.342, 2321488.802 |
| 1569905616 | 1569903180 | 1.705 | bridge=no,tunnel=no,layer=0 | 552053.276, 2321667.498 |
| 1569905618 | 1569903180 | 1.705 | bridge=no,tunnel=no,layer=0 | 552053.276, 2321667.498 |
| 1570280392 | 1570280423 | 1.705 | bridge=no,tunnel=no,layer=0 | 552969.406, 2322478.192 |
| 1570280395 | 1570280423 | 1.705 | bridge=no,tunnel=no,layer=0 | 552969.406, 2322478.192 |
| 1570242507 | 1570303184 | 1.717 | bridge=no,tunnel=no,layer=0 | 553249.118, 2322351.342 |
| 1570242509 | 1570303184 | 1.717 | bridge=no,tunnel=no,layer=0 | 553249.118, 2322351.342 |
| 1569968649 | 1569903218 | 1.718 | bridge=no,tunnel=no,layer=0 | 553321.196, 2322623.264 |
| 1569968650 | 1569903218 | 1.718 | bridge=no,tunnel=no,layer=0 | 553321.196, 2322623.264 |
| 1570246375 | 1570284462 | 1.740 | bridge=no,tunnel=no,layer=0 | 551198.19, 2323486.119 |
| 1570284460 | 1570284462 | 1.740 | bridge=no,tunnel=no,layer=0 | 551198.19, 2323486.119 |
| 1570281036 | 1213862160 | 1.749 | bridge=no,tunnel=no,layer=0 | 553867.919, 2321187.884 |
| 1570311895 | 1213862160 | 1.749 | bridge=no,tunnel=no,layer=0 | 553867.919, 2321187.884 |
| 1569906303 | 1569955880 | 1.769 | bridge=no,tunnel=no,layer=0 | 552315.464, 2322169.998 |
| 1569955879 | 1569955880 | 1.769 | bridge=no,tunnel=no,layer=0 | 552315.464, 2322169.998 |
| 1216158202 | 1216158205 | 1.775 | bridge=no,tunnel=no,layer=0 | 553922.861, 2322116.942 |
| 1569587589 | 1216158205 | 1.775 | bridge=no,tunnel=no,layer=0 | 553922.861, 2322116.942 |
| 1570330311 | 1570312259 | 1.778 | bridge=no,tunnel=no,layer=0 | 551630.909, 2323162.931 |
| 1570330313 | 1570312259 | 1.778 | bridge=no,tunnel=no,layer=0 | 551630.909, 2323162.931 |
| 1569621063 | 1569621061 | 1.780 | bridge=no,tunnel=no,layer=0 | 551795.604, 2322022.143 |
| 1569621073 | 1569621061 | 1.780 | bridge=no,tunnel=no,layer=0 | 551795.604, 2322022.143 |
| 1569909239 | 1569655972 | 1.781 | bridge=no,tunnel=no,layer=0 | 551909.993, 2321679.756 |
| 1569909240 | 1569655972 | 1.781 | bridge=no,tunnel=no,layer=0 | 551909.993, 2321679.756 |
| 1569903251 | 1569903218 | 1.783 | bridge=no,tunnel=no,layer=0 | 553175.429, 2322692.866 |
| 1569906361 | 1569903218 | 1.783 | bridge=no,tunnel=no,layer=0 | 553175.429, 2322692.866 |
| 1564583403 | 1569583356 | 1.792 | bridge=no,tunnel=no,layer=0 | 552507.761, 2321475.796 |
| 1569594565 | 1569583356 | 1.792 | bridge=no,tunnel=no,layer=0 | 552507.761, 2321475.796 |
| 1564583412 | 1570245907 | 1.804 | bridge=no,tunnel=no,layer=0 | 552929.036, 2321588.396 |
| 1570243723 | 1570245907 | 1.804 | bridge=no,tunnel=no,layer=0 | 552929.036, 2321588.396 |
| 1364735062 | 1318794023 | 1.809 | bridge=no,tunnel=no,layer=0 | 553668.563, 2323131.182 |
| 1570274485 | 1570274483 | 1.810 | bridge=no,tunnel=no,layer=0 | 551277.203, 2323533.555 |
| 1570274486 | 1570274483 | 1.810 | bridge=no,tunnel=no,layer=0 | 551277.203, 2323533.555 |
| 1569942995 | 1569903219 | 1.838 | bridge=no,tunnel=no,layer=0 | 553339.883, 2322707.306 |
| 1569942998 | 1569903219 | 1.838 | bridge=no,tunnel=no,layer=0 | 553339.883, 2322707.306 |
| 1570245710 | 1565093182 | 1.846 | bridge=no,tunnel=no,layer=0 | 553467.644, 2323559.478 |
| 1570550284 | 1565093182 | 1.846 | bridge=no,tunnel=no,layer=0 | 553467.644, 2323559.478 |
| 1570274498 | 1570274485 | 1.855 | bridge=no,tunnel=no,layer=0 | 551284.798, 2323527.381 |
| 1570318277 | 1570280302 | 1.864 | bridge=no,tunnel=no,layer=0 | 552492.37, 2321903.039 |
| 1570318278 | 1570280302 | 1.864 | bridge=no,tunnel=no,layer=0 | 552492.37, 2321903.039 |
| 1569975856 | 1569975855 | 1.868 | bridge=no,tunnel=no,layer=0 | 552305.703, 2322180.371 |
| 1569905623 | 1569655972 | 1.891 | bridge=no,tunnel=no,layer=0 | 552064.758, 2321628.543 |
| 1569905625 | 1569655972 | 1.891 | bridge=no,tunnel=no,layer=0 | 552064.758, 2321628.543 |
| 1570246378 | 1570274480 | 1.894 | bridge=no,tunnel=no,layer=0 | 551294.383, 2323513.045 |
| 1570274487 | 1570274480 | 1.894 | bridge=no,tunnel=no,layer=0 | 551294.383, 2323513.045 |
| 957752517 | 1569984906 | 1.898 | bridge=no,tunnel=no,layer=0 | 552382.083, 2322131.061 |
| 1570302059 | 1569984906 | 1.898 | bridge=no,tunnel=no,layer=0 | 552382.083, 2322131.061 |
| 1570302061 | 1569984906 | 1.898 | bridge=no,tunnel=no,layer=0 | 552382.083, 2322131.061 |
| 1216158202 | 1289075474 | 1.911 | bridge=no,tunnel=no,layer=0 | 553918.651, 2322091.794 |
| 1569608878 | 1289075474 | 1.911 | bridge=no,tunnel=no,layer=0 | 553918.651, 2322091.794 |
| 1570281223 | 1569583356 | 1.955 | bridge=no,tunnel=no,layer=0 | 552443.828, 2321861.647 |
| 1570281224 | 1569583356 | 1.955 | bridge=no,tunnel=no,layer=0 | 552443.828, 2321861.647 |
| 1564583411 | 1570243717 | 1.956 | bridge=no,tunnel=no,layer=0 | 552957.624, 2321596.589 |
| 1570248736 | 1570243717 | 1.956 | bridge=no,tunnel=no,layer=0 | 552957.624, 2321596.589 |
| 1570328562 | 1433296689 | 1.964 | bridge=no,tunnel=no,layer=0 | 552870.722, 2322112.787 |
| 1569650363 | 1216158211 | 1.972 | bridge=no,tunnel=no,layer=0 | 553383.667, 2322639.823 |
| 1569650365 | 1216158211 | 1.972 | bridge=no,tunnel=no,layer=0 | 553383.667, 2322639.823 |
| 1564583412 | 1289075478 | 1.981 | bridge=no,tunnel=no,layer=0 | 552936.27, 2321562.377 |
| 1570245914 | 1289075478 | 1.981 | bridge=no,tunnel=no,layer=0 | 552936.27, 2321562.377 |
| 1570274480 | 1570246376 | 1.981 | bridge=no,tunnel=no,layer=0 | 551281.371, 2323466.044 |
| 1570274481 | 1570246376 | 1.981 | bridge=no,tunnel=no,layer=0 | 551281.371, 2323466.044 |
| 1570242507 | 1570242135 | 1.983 | bridge=no,tunnel=no,layer=0 | 553262.291, 2322404.93 |
| 1570242512 | 1570242135 | 1.983 | bridge=no,tunnel=no,layer=0 | 553262.291, 2322404.93 |
| 1570274497 | 1570274485 | 1.986 | bridge=no,tunnel=no,layer=0 | 551289.293, 2323522.237 |
| 1570318579 | 1570312259 | 1.986 | bridge=no,tunnel=no,layer=0 | 551588.11, 2323173.446 |
| 1570318602 | 1570312259 | 1.986 | bridge=no,tunnel=no,layer=0 | 551588.11, 2323173.446 |
| 1570302060 | 1569984906 | 1.994 | bridge=no,tunnel=no,layer=0 | 552413.346, 2322134.502 |
| 1570542844 | 1569984906 | 1.994 | bridge=no,tunnel=no,layer=0 | 552413.346, 2322134.502 |
| 1569942995 | 1569938411 | 1.999 | bridge=no,tunnel=no,layer=0 | 553368.569, 2322700.425 |
| 1569942996 | 1569938411 | 1.999 | bridge=no,tunnel=no,layer=0 | 553368.569, 2322700.425 |
| 1564583411 | 1564583395 | 2.013 | bridge=no,tunnel=no,layer=0 | 552957.624, 2321596.589 |
| 1570248736 | 1564583395 | 2.013 | bridge=no,tunnel=no,layer=0 | 552957.624, 2321596.589 |
| 1569630629 | 1569628663 | 2.017 | bridge=no,tunnel=no,layer=0 | 552988.826, 2322962.112 |
| 1569630631 | 1569628663 | 2.017 | bridge=no,tunnel=no,layer=0 | 552988.826, 2322962.112 |
| 1569630623 | 1318794061 | 2.031 | bridge=no,tunnel=no,layer=0 | 552966.218, 2323002.26 |
| 1569630624 | 1318794061 | 2.031 | bridge=no,tunnel=no,layer=0 | 552966.218, 2323002.26 |
| 1318794060 | 1570544392 | 2.034 | bridge=no,tunnel=no,layer=0 | 552989.221, 2323017.474 |
| 1569617923 | 1570544392 | 2.034 | bridge=no,tunnel=no,layer=0 | 552989.221, 2323017.474 |
| 1569907114 | 1569958643 | 2.037 | bridge=no,tunnel=no,layer=0 | 554234.621, 2322066.027 |
| 1569960906 | 1569958643 | 2.037 | bridge=no,tunnel=no,layer=0 | 554234.621, 2322066.027 |
| 1318794045 | 1570544386 | 2.045 | bridge=no,tunnel=no,layer=0 | 553275.995, 2323106.613 |
| 1318794046 | 1570544386 | 2.045 | bridge=no,tunnel=no,layer=0 | 553275.995, 2323106.613 |
| 1364735084 | 1569975855 | 2.053 | bridge=no,tunnel=no,layer=0 | 552309.514, 2322181.324 |
| 1569975856 | 1569975855 | 2.059 | bridge=no,tunnel=no,layer=0 | 552309.421, 2322168.186 |
| 1364735084 | 1569975855 | 2.073 | bridge=no,tunnel=no,layer=0 | 552313.398, 2322169.316 |
| 1569955880 | 1569975855 | 2.073 | bridge=no,tunnel=no,layer=0 | 552313.398, 2322169.316 |
| 1570302061 | 1569984906 | 2.074 | bridge=no,tunnel=no,layer=0 | 552383.114, 2322127.224 |
| 1570542845 | 1569984906 | 2.074 | bridge=no,tunnel=no,layer=0 | 552383.114, 2322127.224 |
| 1569905609 | 1569903180 | 2.079 | bridge=no,tunnel=no,layer=0 | 552059.303, 2321668.081 |
| 1569905610 | 1569903180 | 2.079 | bridge=no,tunnel=no,layer=0 | 552059.303, 2321668.081 |
| 1564583396 | 1570243721 | 2.085 | bridge=no,tunnel=no,layer=0 | 552627.387, 2321507.507 |
| 1570242122 | 1570243721 | 2.085 | bridge=no,tunnel=no,layer=0 | 552627.387, 2321507.507 |
| 1570286847 | 1570300290 | 2.090 | bridge=no,tunnel=no,layer=0 | 551208.072, 2323526.812 |
| 1325575760 | 1570281215 | 2.095 | bridge=no,tunnel=no,layer=0 | 552454.729, 2321862.124 |
| 1570306993 | 1570281215 | 2.095 | bridge=no,tunnel=no,layer=0 | 552454.729, 2321862.124 |
| 1289075483 | 1570240542 | 2.106 | bridge=no,tunnel=no,layer=0 | 553364.429, 2321776.047 |
| 1570240552 | 1570240542 | 2.106 | bridge=no,tunnel=no,layer=0 | 553364.429, 2321776.047 |
| 1569903177 | 1569909239 | 2.109 | bridge=no,tunnel=no,layer=0 | 551914.119, 2321693.094 |
| 1569965278 | 1569909239 | 2.109 | bridge=no,tunnel=no,layer=0 | 551914.119, 2321693.094 |
| 1325575751 | 1569984906 | 2.119 | bridge=no,tunnel=no,layer=0 | 552412.263, 2322138.472 |
| 1364735085 | 1569984906 | 2.119 | bridge=no,tunnel=no,layer=0 | 552412.263, 2322138.472 |
| 1570302060 | 1569984906 | 2.119 | bridge=no,tunnel=no,layer=0 | 552412.263, 2322138.472 |
| 1569959249 | 1569622859 | 2.120 | bridge=no,tunnel=no,layer=0 | 553818.379, 2322119.459 |
| 1569959251 | 1569622859 | 2.120 | bridge=no,tunnel=no,layer=0 | 553818.379, 2322119.459 |
| 1569620616 | 1569620587 | 2.121 | bridge=no,tunnel=no,layer=0 | 552219.946, 2321512.774 |
| 1569620618 | 1569620587 | 2.121 | bridge=no,tunnel=no,layer=0 | 552219.946, 2321512.774 |
| 1570284462 | 1570286847 | 2.121 | bridge=no,tunnel=no,layer=0 | 551209.929, 2323527.847 |
| 1570300290 | 1570286847 | 2.121 | bridge=no,tunnel=no,layer=0 | 551209.929, 2323527.847 |
| 1318794055 | 1570544381 | 2.122 | bridge=no,tunnel=no,layer=0 | 553236.847, 2323096.36 |
| 1318794056 | 1570544381 | 2.122 | bridge=no,tunnel=no,layer=0 | 553236.847, 2323096.36 |
| 1565093171 | 1565093173 | 2.124 | bridge=no,tunnel=no,layer=0 | 553502.423, 2323551.212 |
| 1570246069 | 1565093173 | 2.124 | bridge=no,tunnel=no,layer=0 | 553502.423, 2323551.212 |
| 1569968649 | 1569617628 | 2.132 | bridge=no,tunnel=no,layer=0 | 553346.438, 2322617.59 |
| 1569968652 | 1569617628 | 2.132 | bridge=no,tunnel=no,layer=0 | 553346.438, 2322617.59 |
| 1569903177 | 1569905616 | 2.141 | bridge=no,tunnel=no,layer=0 | 552044.933, 2321656.67 |
| 1570245395 | 1570238912 | 2.141 | bridge=no,tunnel=no,layer=0 | 553296.686, 2322403.712 |
| 1570245396 | 1570238912 | 2.141 | bridge=no,tunnel=no,layer=0 | 553296.686, 2322403.712 |
| 1570537381 | 1569905616 | 2.141 | bridge=no,tunnel=no,layer=0 | 552044.933, 2321656.67 |
| 1569909239 | 1569903180 | 2.149 | bridge=no,tunnel=no,layer=0 | 551914.085, 2321707.205 |
| 1569909242 | 1569903180 | 2.149 | bridge=no,tunnel=no,layer=0 | 551914.085, 2321707.205 |
| 1364735083 | 1569621066 | 2.153 | bridge=no,tunnel=no,layer=0 | 551925.296, 2322077.698 |
| 1570302053 | 1569621066 | 2.153 | bridge=no,tunnel=no,layer=0 | 551925.296, 2322077.698 |
| 1565093184 | 1565093182 | 2.154 | bridge=no,tunnel=no,layer=0 | 553249.528, 2323458.869 |
| 1570327485 | 1565093182 | 2.154 | bridge=no,tunnel=no,layer=0 | 553249.528, 2323458.869 |
| 1570318271 | 1569585196 | 2.155 | bridge=no,tunnel=no,layer=0 | 552494.147, 2321873.538 |
| 1570318272 | 1569585196 | 2.155 | bridge=no,tunnel=no,layer=0 | 552494.147, 2321873.538 |
| 1569968649 | 1569976264 | 2.172 | bridge=no,tunnel=no,layer=0 | 553346.438, 2322617.59 |
| 1569968652 | 1569976264 | 2.172 | bridge=no,tunnel=no,layer=0 | 553346.438, 2322617.59 |
| 1569620616 | 1564583404 | 2.179 | bridge=no,tunnel=no,layer=0 | 552219.946, 2321512.774 |
| 1569620618 | 1564583404 | 2.179 | bridge=no,tunnel=no,layer=0 | 552219.946, 2321512.774 |
| 1564583403 | 1564583402 | 2.193 | bridge=no,tunnel=no,layer=0 | 552515.601, 2321448.517 |
| 1569594563 | 1564583402 | 2.193 | bridge=no,tunnel=no,layer=0 | 552515.601, 2321448.517 |
| 1570302055 | 1364735084 | 2.195 | bridge=no,tunnel=no,layer=0 | 552311.643, 2322181.873 |
| 1570302056 | 1364735084 | 2.195 | bridge=no,tunnel=no,layer=0 | 552311.643, 2322181.873 |
| 1318794048 | 1569587697 | 2.210 | bridge=no,tunnel=no,layer=0 | 553287.643, 2323061.792 |
| 1569617917 | 1569587697 | 2.210 | bridge=no,tunnel=no,layer=0 | 553287.643, 2323061.792 |
| 1570542844 | 1365017481 | 2.216 | bridge=no,tunnel=no,layer=0 | 552436.79, 2322046.644 |
| 1570542846 | 1365017481 | 2.216 | bridge=no,tunnel=no,layer=0 | 552436.79, 2322046.644 |
| 1565093194 | 1570550133 | 2.236 | bridge=no,tunnel=no,layer=0 | 553574.962, 2323641.593 |
| 1570242257 | 1570550133 | 2.236 | bridge=no,tunnel=no,layer=0 | 553574.962, 2323641.593 |
| 1564583403 | 1289075478 | 2.238 | bridge=no,tunnel=no,layer=0 | 552515.601, 2321448.517 |
| 1569594563 | 1289075478 | 2.238 | bridge=no,tunnel=no,layer=0 | 552515.601, 2321448.517 |
| 1325575749 | 1570280308 | 2.250 | bridge=no,tunnel=no,layer=0 | 552493.532, 2321890.491 |
| 1570310689 | 1570280308 | 2.250 | bridge=no,tunnel=no,layer=0 | 552493.532, 2321890.491 |
| 1569592404 | 1569627992 | 2.251 | bridge=no,tunnel=no,layer=0 | 551854.914, 2322123.686 |
| 1570544381 | 1569617926 | 2.252 | bridge=no,tunnel=no,layer=0 | 553240.335, 2323107.195 |
| 1570544391 | 1569617926 | 2.252 | bridge=no,tunnel=no,layer=0 | 553240.335, 2323107.195 |
| 1569650363 | 1216158205 | 2.255 | bridge=no,tunnel=no,layer=0 | 553390.727, 2322668.079 |
| 1569941530 | 1216158205 | 2.255 | bridge=no,tunnel=no,layer=0 | 553390.727, 2322668.079 |
| 1565093194 | 1565093182 | 2.267 | bridge=no,tunnel=no,layer=0 | 553548.44, 2323651.457 |
| 1570548358 | 1565093182 | 2.267 | bridge=no,tunnel=no,layer=0 | 553548.44, 2323651.457 |
| 1570548379 | 1565093174 | 2.267 | bridge=no,tunnel=no,layer=0 | 553562.185, 2323617.435 |
| 1570548394 | 1565093174 | 2.267 | bridge=no,tunnel=no,layer=0 | 553562.185, 2323617.435 |
| 1364735082 | 1569621066 | 2.270 | bridge=no,tunnel=no,layer=0 | 551928.776, 2322065.114 |
| 1564583396 | 1289075478 | 2.270 | bridge=no,tunnel=no,layer=0 | 552634.747, 2321480.78 |
| 1570242121 | 1289075478 | 2.270 | bridge=no,tunnel=no,layer=0 | 552634.747, 2321480.78 |
| 1570302054 | 1569621066 | 2.270 | bridge=no,tunnel=no,layer=0 | 551928.776, 2322065.114 |
| 1569627698 | 1289075474 | 2.280 | bridge=no,tunnel=no,layer=0 | 553561.844, 2321972.99 |
| 1569627699 | 1289075474 | 2.280 | bridge=no,tunnel=no,layer=0 | 553561.844, 2321972.99 |
| 1289075482 | 1289075476 | 2.281 | bridge=no,tunnel=no,layer=0 | 553291.603, 2321801.302 |
| 1570248605 | 1289075476 | 2.281 | bridge=no,tunnel=no,layer=0 | 553291.603, 2321801.302 |
| 1569984906 | 1569908839 | 2.284 | bridge=no,tunnel=no,layer=0 | 552424.275, 2322139.163 |
| 1569994297 | 1569908839 | 2.284 | bridge=no,tunnel=no,layer=0 | 552424.275, 2322139.163 |
| 595787199 | 1569959249 | 2.289 | bridge=no,tunnel=no,layer=0 | 553825.76, 2322102.893 |
| 1569591590 | 1569959249 | 2.289 | bridge=no,tunnel=no,layer=0 | 553825.76, 2322102.893 |
| 1569591591 | 1569959249 | 2.289 | bridge=no,tunnel=no,layer=0 | 553825.76, 2322102.893 |
| 1570543806 | 1570543792 | 2.289 | bridge=no,tunnel=no,layer=0 | 552547.723, 2321916.971 |
| 1569585196 | 1570281217 | 2.297 | bridge=no,tunnel=no,layer=0 | 552552.18, 2321894.772 |
| 1570308550 | 1570543803 | 2.298 | bridge=yes,tunnel=no,layer=1 | 552551.725, 2321897.028 |
| 1570544360 | 1570544374 | 2.299 | bridge=no,tunnel=no,layer=0 | 553278.154, 2321937.403 |
| 1109241088 | 1570329888 | 2.301 | bridge=no,tunnel=no,layer=0 | 552857.099, 2322040.095 |
| 1570322051 | 1570329888 | 2.301 | bridge=no,tunnel=no,layer=0 | 552857.099, 2322040.095 |
| 1117982205 | 1569905623 | 2.305 | bridge=no,tunnel=no,layer=0 | 552073.211, 2321637.611 |
| 1570537381 | 1569905623 | 2.305 | bridge=no,tunnel=no,layer=0 | 552073.211, 2321637.611 |
| 1570543810 | 1570543794 | 2.320 | bridge=yes,tunnel=no,layer=1 | 552547.723, 2321916.971 |
| 1570280397 | 1570280410 | 2.332 | bridge=no,tunnel=no,layer=0 | 552994.746, 2322406.244 |
| 1570280398 | 1570280410 | 2.332 | bridge=no,tunnel=no,layer=0 | 552994.746, 2322406.244 |
| 1569620587 | 1569620588 | 2.356 | bridge=no,tunnel=no,layer=0 | 552211.991, 2321520.729 |
| 1569630623 | 1569628663 | 2.357 | bridge=no,tunnel=no,layer=0 | 552981.213, 2322963.737 |
| 1569630625 | 1569628663 | 2.357 | bridge=no,tunnel=no,layer=0 | 552981.213, 2322963.737 |
| 1570330646 | 1570329890 | 2.361 | bridge=no,tunnel=no,layer=0 | 552865.24, 2322035.893 |
| 1318794055 | 1569617915 | 2.365 | bridge=no,tunnel=no,layer=0 | 553251.196, 2323058.565 |
| 1569617921 | 1569617915 | 2.365 | bridge=no,tunnel=no,layer=0 | 553251.196, 2323058.565 |
| 1570237628 | 1569998481 | 2.374 | bridge=no,tunnel=no,layer=0 | 552304.925, 2321829.821 |
| 1570237629 | 1569998481 | 2.374 | bridge=no,tunnel=no,layer=0 | 552304.925, 2321829.821 |
| 1318794045 | 1569587697 | 2.375 | bridge=no,tunnel=no,layer=0 | 553291.049, 2323069.174 |
| 1569590204 | 1569587697 | 2.375 | bridge=no,tunnel=no,layer=0 | 553291.049, 2323069.174 |
| 1570238933 | 1570303186 | 2.377 | bridge=no,tunnel=no,layer=0 | 553290.109, 2322341.579 |
| 1570238935 | 1570303186 | 2.377 | bridge=no,tunnel=no,layer=0 | 553290.109, 2322341.579 |
| 1318794055 | 1570544382 | 2.380 | bridge=no,tunnel=no,layer=0 | 553236.847, 2323096.36 |
| 1318794056 | 1570544382 | 2.380 | bridge=no,tunnel=no,layer=0 | 553236.847, 2323096.36 |
| 1569975855 | 1569648772 | 2.383 | bridge=no,tunnel=no,layer=0 | 552304.392, 2322190.837 |
| 897389760 | 1569644151 | 2.395 | bridge=no,tunnel=no,layer=0 | 553413.506, 2321912.304 |
| 1570306264 | 1569644151 | 2.395 | bridge=no,tunnel=no,layer=0 | 553413.506, 2321912.304 |
| 1570329891 | 1570329890 | 2.402 | bridge=no,tunnel=no,layer=0 | 552869.727, 2322033.45 |
| 1570543801 | 1570329890 | 2.402 | bridge=no,tunnel=no,layer=0 | 552869.727, 2322033.45 |
| 1569617915 | 1569628667 | 2.410 | bridge=no,tunnel=no,layer=0 | 553010.082, 2322970.957 |
| 1569630631 | 1569628667 | 2.410 | bridge=no,tunnel=no,layer=0 | 553010.082, 2322970.957 |
| 595787163 | 1569984920 | 2.423 | bridge=no,tunnel=no,layer=0 | 552398.194, 2322071.214 |
| 1570542845 | 1569984920 | 2.423 | bridge=no,tunnel=no,layer=0 | 552398.194, 2322071.214 |
| 1569621070 | 1569627993 | 2.426 | bridge=no,tunnel=no,layer=0 | 551830.436, 2322117.744 |
| 1569627992 | 1569592404 | 2.444 | bridge=no,tunnel=no,layer=0 | 551857.303, 2322124.291 |
| 1565093188 | 1569617876 | 2.457 | bridge=no,tunnel=no,layer=0 | 553228.077, 2323442.685 |
| 1570327483 | 1569617876 | 2.457 | bridge=no,tunnel=no,layer=0 | 553228.077, 2323442.685 |
| 1569903251 | 1193924638 | 2.460 | bridge=no,tunnel=no,layer=0 | 553181.052, 2322715.285 |
| 1569906397 | 1193924638 | 2.460 | bridge=no,tunnel=no,layer=0 | 553181.052, 2322715.285 |
| 1569620613 | 1564583409 | 2.464 | bridge=no,tunnel=no,layer=0 | 552202.342, 2321488.802 |
| 1569620619 | 1564583409 | 2.464 | bridge=no,tunnel=no,layer=0 | 552202.342, 2321488.802 |
| 1318794044 | 1565093187 | 2.489 | bridge=no,tunnel=no,layer=0 | 553265.351, 2323113.529 |
| 1569617926 | 1565093187 | 2.489 | bridge=no,tunnel=no,layer=0 | 553265.351, 2323113.529 |
| 1564583411 | 1289075478 | 2.492 | bridge=no,tunnel=no,layer=0 | 552965.65, 2321569.919 |
| 1570245916 | 1289075478 | 2.492 | bridge=no,tunnel=no,layer=0 | 552965.65, 2321569.919 |
| 1570244488 | 1570244491 | 2.507 | bridge=no,tunnel=no,layer=0 | 553482.358, 2323534.413 |
| 1570245710 | 1570244491 | 2.507 | bridge=no,tunnel=no,layer=0 | 553482.358, 2323534.413 |
| 1569984906 | 1569621064 | 2.508 | bridge=no,tunnel=no,layer=0 | 552372.285, 2322126.781 |
| 1569984909 | 1569621064 | 2.508 | bridge=no,tunnel=no,layer=0 | 552372.285, 2322126.781 |
| 1565093183 | 1570323466 | 2.531 | bridge=no,tunnel=no,layer=0 | 553249.496, 2323420.021 |
| 1570323467 | 1570323466 | 2.531 | bridge=no,tunnel=no,layer=0 | 553249.496, 2323420.021 |
| 1570248959 | 1570280428 | 2.539 | bridge=no,tunnel=no,layer=0 | 553013.441, 2322472.035 |
| 1570248962 | 1570280428 | 2.539 | bridge=no,tunnel=no,layer=0 | 553013.441, 2322472.035 |
| 1570326387 | 1446456741 | 2.541 | bridge=no,tunnel=no,layer=0 | 552873.385, 2322037.059 |
| 1570329891 | 1446456741 | 2.541 | bridge=no,tunnel=no,layer=0 | 552873.385, 2322037.059 |
| 595787141 | 1569650363 | 2.554 | bridge=no,tunnel=no,layer=0 | 553389.395, 2322652.215 |
| 1570284298 | 1569650363 | 2.554 | bridge=no,tunnel=no,layer=0 | 553389.395, 2322652.215 |
| 1570284299 | 1569650363 | 2.554 | bridge=no,tunnel=no,layer=0 | 553389.395, 2322652.215 |
| 1289075475 | 1216158204 | 2.562 | bridge=no,tunnel=no,layer=0 | 553981.771, 2322072.099 |
| 1570238933 | 1570238912 | 2.562 | bridge=no,tunnel=no,layer=0 | 553302.929, 2322398.453 |
| 1570238936 | 1570238912 | 2.562 | bridge=no,tunnel=no,layer=0 | 553302.929, 2322398.453 |
| 1570306266 | 1216158204 | 2.562 | bridge=no,tunnel=no,layer=0 | 553981.771, 2322072.099 |
| 1569906394 | 1569903219 | 2.565 | bridge=no,tunnel=no,layer=0 | 553303.545, 2322685.817 |
| 1569906395 | 1569903219 | 2.565 | bridge=no,tunnel=no,layer=0 | 553303.545, 2322685.817 |
| 595787199 | 1289075481 | 2.566 | bridge=no,tunnel=no,layer=0 | 553377.782, 2321851.35 |
| 1570306261 | 1289075481 | 2.566 | bridge=no,tunnel=no,layer=0 | 553377.782, 2321851.35 |
| 1570280400 | 1570280410 | 2.574 | bridge=no,tunnel=no,layer=0 | 553008.081, 2322409.385 |
| 1570280402 | 1570280410 | 2.574 | bridge=no,tunnel=no,layer=0 | 553008.081, 2322409.385 |
| 1569621062 | 1569621070 | 2.580 | bridge=no,tunnel=no,layer=0 | 551827.922, 2322117.094 |
| 1569627993 | 1569621070 | 2.580 | bridge=no,tunnel=no,layer=0 | 551827.922, 2322117.094 |
| 1569897465 | 1569621070 | 2.580 | bridge=no,tunnel=no,layer=0 | 551827.922, 2322117.094 |
| 1569975855 | 1569648774 | 2.584 | bridge=no,tunnel=no,layer=0 | 552304.392, 2322190.837 |
| 1569974760 | 1364735077 | 2.595 | bridge=no,tunnel=no,layer=0 | 552453.881, 2322219.73 |
| 1565093183 | 1569617876 | 2.598 | bridge=no,tunnel=no,layer=0 | 553228.04, 2323438.026 |
| 1570327481 | 1569617876 | 2.598 | bridge=no,tunnel=no,layer=0 | 553228.04, 2323438.026 |
| 1289075482 | 1289075478 | 2.600 | bridge=no,tunnel=no,layer=0 | 553308.332, 2321780.073 |
| 1564583402 | 1289075478 | 2.600 | bridge=no,tunnel=no,layer=0 | 553308.332, 2321780.073 |
| 1527789749 | 1216158205 | 2.616 | bridge=no,tunnel=no,layer=0 | 553893.387, 2322155.053 |
| 1569589278 | 1216158205 | 2.616 | bridge=no,tunnel=no,layer=0 | 553893.387, 2322155.053 |
| 1569906394 | 1569903255 | 2.618 | bridge=no,tunnel=no,layer=0 | 553303.545, 2322685.817 |
| 1569906395 | 1569903255 | 2.618 | bridge=no,tunnel=no,layer=0 | 553303.545, 2322685.817 |
| 1318794055 | 1569617919 | 2.620 | bridge=no,tunnel=no,layer=0 | 553251.196, 2323058.565 |
| 1569617921 | 1569617919 | 2.620 | bridge=no,tunnel=no,layer=0 | 553251.196, 2323058.565 |
| 1564583407 | 1564583404 | 2.628 | bridge=no,tunnel=no,layer=0 | 552272.804, 2321481.021 |
| 1569001130 | 1569907114 | 2.633 | bridge=no,tunnel=no,layer=0 | 554230.945, 2322077.991 |
| 1569001131 | 1569907114 | 2.633 | bridge=no,tunnel=no,layer=0 | 554230.945, 2322077.991 |
| 1569001132 | 1569907114 | 2.633 | bridge=no,tunnel=no,layer=0 | 554230.945, 2322077.991 |
| 1569001133 | 1569907114 | 2.633 | bridge=no,tunnel=no,layer=0 | 554230.945, 2322077.991 |
| 1569001134 | 1569907114 | 2.633 | bridge=no,tunnel=no,layer=0 | 554230.945, 2322077.991 |
| 1569903248 | 1109241087 | 2.639 | bridge=no,tunnel=no,layer=0 | 552993.334, 2322480.747 |
| 1569903251 | 1569903247 | 2.639 | bridge=no,tunnel=no,layer=0 | 553175.429, 2322692.866 |
| 1569906361 | 1569903247 | 2.639 | bridge=no,tunnel=no,layer=0 | 553175.429, 2322692.866 |
| 1569974760 | 1364735077 | 2.665 | bridge=no,tunnel=no,layer=0 | 552457.336, 2322208.43 |
| 1570303327 | 1569974760 | 2.669 | bridge=no,tunnel=no,layer=0 | 552454.761, 2322207.724 |
| 1570303329 | 1569974760 | 2.669 | bridge=no,tunnel=no,layer=0 | 552454.761, 2322207.724 |
| 1569630626 | 1569617919 | 2.672 | bridge=no,tunnel=no,layer=0 | 553012.265, 2322977.361 |
| 1569630627 | 1569617919 | 2.672 | bridge=no,tunnel=no,layer=0 | 553012.265, 2322977.361 |
| 640496776 | 1289075483 | 2.673 | bridge=no,tunnel=no,layer=0 | 553374.911, 2321787.204 |
| 1570240557 | 1289075483 | 2.673 | bridge=no,tunnel=no,layer=0 | 553374.911, 2321787.204 |
| 1569975557 | 1364735077 | 2.677 | bridge=no,tunnel=no,layer=0 | 552448.814, 2322218.264 |
| 1364735085 | 1364735077 | 2.683 | bridge=no,tunnel=no,layer=0 | 552452.175, 2322207.008 |
| 1569975557 | 1364735077 | 2.683 | bridge=no,tunnel=no,layer=0 | 552452.175, 2322207.008 |
| 1565093198 | 1565093200 | 2.684 | bridge=yes,tunnel=no,layer=1 | 553040.485, 2324066.106 |
| 1569644150 | 1570544374 | 2.688 | bridge=no,tunnel=no,layer=0 | 553281.41, 2321933.307 |
| 1569655969 | 1364735086 | 2.690 | bridge=no,tunnel=no,layer=0 | 551897.108, 2321691.956 |
| 1569961581 | 1364735086 | 2.690 | bridge=no,tunnel=no,layer=0 | 551897.108, 2321691.956 |
| 1570244488 | 1565093187 | 2.715 | bridge=no,tunnel=no,layer=0 | 553482.358, 2323534.413 |
| 1570245710 | 1565093187 | 2.715 | bridge=no,tunnel=no,layer=0 | 553482.358, 2323534.413 |
| 1569903218 | 1570245395 | 2.723 | bridge=no,tunnel=no,layer=0 | 553273.811, 2322410.313 |
| 1570242135 | 1570245395 | 2.723 | bridge=no,tunnel=no,layer=0 | 553273.811, 2322410.313 |
| 1570306268 | 1569958644 | 2.723 | bridge=no,tunnel=no,layer=0 | 554119.359, 2322050.013 |
| 1570306271 | 1569958644 | 2.723 | bridge=no,tunnel=no,layer=0 | 554119.359, 2322050.013 |
| 1570312260 | 1570312259 | 2.726 | bridge=no,tunnel=no,layer=0 | 551285.092, 2323465.834 |
| 1570245400 | 1570303184 | 2.740 | bridge=no,tunnel=no,layer=0 | 553253.378, 2322345.191 |
| 1570245401 | 1570303184 | 2.740 | bridge=no,tunnel=no,layer=0 | 553253.378, 2322345.191 |
| 1569617923 | 1570544381 | 2.743 | bridge=no,tunnel=no,layer=0 | 553238.578, 2323104.19 |
| 1569617926 | 1570544381 | 2.743 | bridge=no,tunnel=no,layer=0 | 553238.578, 2323104.19 |
| 1570318302 | 1570329755 | 2.755 | bridge=no,tunnel=no,layer=0 | 552847.908, 2322044.57 |
| 1565093184 | 1565093185 | 2.758 | bridge=no,tunnel=no,layer=0 | 553268.621, 2323438.643 |
| 1570323463 | 1565093185 | 2.758 | bridge=no,tunnel=no,layer=0 | 553268.621, 2323438.643 |
| 1565093200 | 1565093198 | 2.770 | bridge=yes,tunnel=no,layer=1 | 553087.946, 2324056.397 |
| 1565093197 | 1565093201 | 2.773 | bridge=no,tunnel=no,layer=0 | 553088.486, 2324053.388 |
| 1318794044 | 1570544386 | 2.775 | bridge=no,tunnel=no,layer=0 | 553265.351, 2323113.529 |
| 1569617926 | 1570544386 | 2.775 | bridge=no,tunnel=no,layer=0 | 553265.351, 2323113.529 |
| 1565093184 | 1570323466 | 2.778 | bridge=no,tunnel=no,layer=0 | 553268.621, 2323438.643 |
| 1570323463 | 1570323466 | 2.778 | bridge=no,tunnel=no,layer=0 | 553268.621, 2323438.643 |
| 1564583396 | 1564583402 | 2.789 | bridge=no,tunnel=no,layer=0 | 552634.747, 2321480.78 |
| 1570242121 | 1564583402 | 2.789 | bridge=no,tunnel=no,layer=0 | 552634.747, 2321480.78 |
| 1318794053 | 1569942995 | 2.803 | bridge=no,tunnel=no,layer=0 | 553355.09, 2322706.536 |
| 1570284296 | 1569942995 | 2.803 | bridge=no,tunnel=no,layer=0 | 553355.09, 2322706.536 |
| 1570284297 | 1569942995 | 2.803 | bridge=no,tunnel=no,layer=0 | 553355.09, 2322706.536 |
| 954137360 | 1570284462 | 2.813 | bridge=no,tunnel=no,layer=0 | 551197.781, 2323487.114 |
| 1570284460 | 1570284462 | 2.813 | bridge=no,tunnel=no,layer=0 | 551197.781, 2323487.114 |
| 1570286847 | 1570284462 | 2.813 | bridge=no,tunnel=no,layer=0 | 551197.781, 2323487.114 |
| 1570284462 | 954137360 | 2.815 | bridge=no,tunnel=no,layer=0 | 551198.87, 2323484.516 |
| 1173349928 | 1365017481 | 2.818 | bridge=no,tunnel=no,layer=0 | 552438.0, 2322041.755 |
| 1570280683 | 1570280663 | 2.818 | bridge=no,tunnel=no,layer=0 | 553723.827, 2321336.123 |
| 1570280685 | 1570280663 | 2.818 | bridge=no,tunnel=no,layer=0 | 553723.827, 2321336.123 |
| 1570542846 | 1365017481 | 2.818 | bridge=no,tunnel=no,layer=0 | 552438.0, 2322041.755 |
| 1570245400 | 1570303186 | 2.825 | bridge=no,tunnel=no,layer=0 | 553282.562, 2322338.91 |
| 1570245403 | 1570303186 | 2.825 | bridge=no,tunnel=no,layer=0 | 553282.562, 2322338.91 |
| 1569621066 | 1570304043 | 2.827 | bridge=no,tunnel=no,layer=0 | 551920.842, 2322086.018 |
| 1569621069 | 1570304043 | 2.827 | bridge=no,tunnel=no,layer=0 | 551920.842, 2322086.018 |
| 1569959249 | 1289075474 | 2.827 | bridge=no,tunnel=no,layer=0 | 553828.244, 2322086.731 |
| 1569959250 | 1289075474 | 2.827 | bridge=no,tunnel=no,layer=0 | 553828.244, 2322086.731 |
| 1564583401 | 1289075477 | 2.830 | bridge=no,tunnel=no,layer=0 | 552296.575, 2321471.002 |
| 1569976264 | 1570245395 | 2.836 | bridge=no,tunnel=no,layer=0 | 553293.734, 2322407.056 |
| 1570238912 | 1570245395 | 2.836 | bridge=no,tunnel=no,layer=0 | 553293.734, 2322407.056 |
| 1289075476 | 1570329890 | 2.848 | bridge=no,tunnel=no,layer=0 | 552868.043, 2322040.307 |
| 1569620566 | 1569630626 | 2.859 | bridge=no,tunnel=no,layer=0 | 553003.467, 2323005.246 |
| 1570303182 | 1569630626 | 2.859 | bridge=no,tunnel=no,layer=0 | 553003.467, 2323005.246 |
| 1117984373 | 1564583396 | 2.861 | bridge=no,tunnel=no,layer=0 | 552628.283, 2321493.454 |
| 1564583397 | 1564583396 | 2.861 | bridge=no,tunnel=no,layer=0 | 552628.283, 2321493.454 |
| 1564583398 | 1564583396 | 2.861 | bridge=no,tunnel=no,layer=0 | 552628.283, 2321493.454 |
| 1569984906 | 1569984912 | 2.869 | bridge=no,tunnel=no,layer=0 | 552424.275, 2322139.163 |
| 1569994297 | 1569984912 | 2.869 | bridge=no,tunnel=no,layer=0 | 552424.275, 2322139.163 |
| 1565093188 | 1565093182 | 2.878 | bridge=no,tunnel=no,layer=0 | 553243.976, 2323459.526 |
| 1565093193 | 1565093182 | 2.878 | bridge=no,tunnel=no,layer=0 | 553243.976, 2323459.526 |
| 1570244491 | 1565093171 | 2.878 | bridge=no,tunnel=no,layer=0 | 553506.516, 2323548.713 |
| 1570248738 | 1565093171 | 2.878 | bridge=no,tunnel=no,layer=0 | 553506.516, 2323548.713 |
| 1569037560 | 1569617926 | 2.880 | bridge=no,tunnel=no,layer=0 | 553250.725, 2323111.457 |
| 1570303178 | 1569617926 | 2.880 | bridge=no,tunnel=no,layer=0 | 553250.725, 2323111.457 |
| 1570280308 | 1570281217 | 2.907 | bridge=no,tunnel=no,layer=0 | 552497.091, 2321885.987 |
| 1570280309 | 1570281217 | 2.907 | bridge=no,tunnel=no,layer=0 | 552497.091, 2321885.987 |
| 1289075478 | 1569620609 | 2.908 | bridge=no,tunnel=no,layer=0 | 552287.587, 2321447.046 |
| 1289075474 | 1569907114 | 2.910 | bridge=no,tunnel=no,layer=0 | 554231.569, 2322067.229 |
| 1570248959 | 1570280423 | 2.916 | bridge=no,tunnel=no,layer=0 | 552975.996, 2322481.489 |
| 1570248960 | 1570280423 | 2.916 | bridge=no,tunnel=no,layer=0 | 552975.996, 2322481.489 |
| 1570284458 | 1570281216 | 2.917 | bridge=no,tunnel=no,layer=0 | 552485.731, 2321869.516 |
| 1570306995 | 1570281216 | 2.917 | bridge=no,tunnel=no,layer=0 | 552485.731, 2321869.516 |
| 1564583402 | 1289075478 | 2.936 | bridge=no,tunnel=no,layer=0 | 552292.592, 2321441.981 |
| 1569620609 | 1289075478 | 2.936 | bridge=no,tunnel=no,layer=0 | 552292.592, 2321441.981 |
| 1569622860 | 1569622859 | 2.937 | bridge=no,tunnel=no,layer=0 | 553541.738, 2322003.472 |
| 1569622861 | 1569622859 | 2.937 | bridge=no,tunnel=no,layer=0 | 553541.738, 2322003.472 |
| 1569903247 | 1570245398 | 2.944 | bridge=no,tunnel=no,layer=0 | 553269.511, 2322412.656 |
| 1570242137 | 1570245398 | 2.944 | bridge=no,tunnel=no,layer=0 | 553269.511, 2322412.656 |
| 1569617915 | 1569617919 | 2.952 | bridge=no,tunnel=no,layer=0 | 553261.327, 2323052.655 |
| 1569617917 | 1569617919 | 2.952 | bridge=no,tunnel=no,layer=0 | 553261.327, 2323052.655 |
| 1318794025 | 1570245710 | 2.962 | bridge=no,tunnel=no,layer=0 | 553477.679, 2323547.79 |
| 1570246068 | 1570245710 | 2.962 | bridge=no,tunnel=no,layer=0 | 553477.679, 2323547.79 |
| 1570548377 | 1570245710 | 2.962 | bridge=no,tunnel=no,layer=0 | 553477.679, 2323547.79 |
| 1570318268 | 1569585196 | 2.966 | bridge=no,tunnel=no,layer=0 | 552498.561, 2321881.044 |
| 1570318270 | 1569585196 | 2.966 | bridge=no,tunnel=no,layer=0 | 552498.561, 2321881.044 |
| 1570245907 | 1570245897 | 2.968 | bridge=no,tunnel=no,layer=0 | 552940.003, 2321594.341 |
| 1570248610 | 1570245897 | 2.968 | bridge=no,tunnel=no,layer=0 | 552940.003, 2321594.341 |
| 1569583356 | 1569998496 | 3.012 | bridge=no,tunnel=no,layer=0 | 552399.526, 2321853.129 |
| 1569998493 | 1569998496 | 3.012 | bridge=no,tunnel=no,layer=0 | 552399.526, 2321853.129 |
| 1564583409 | 1569620609 | 3.030 | bridge=no,tunnel=no,layer=0 | 552265.255, 2321455.852 |
| 1318794059 | 1318794061 | 3.031 | bridge=no,tunnel=no,layer=0 | 552968.557, 2323008.521 |
| 1318794060 | 1318794061 | 3.031 | bridge=no,tunnel=no,layer=0 | 552968.557, 2323008.521 |
| 957752517 | 1569906303 | 3.048 | bridge=no,tunnel=no,layer=0 | 552316.429, 2322167.101 |
| 1569955880 | 1569906303 | 3.048 | bridge=no,tunnel=no,layer=0 | 552316.429, 2322167.101 |
| 1570245710 | 1565093193 | 3.074 | bridge=no,tunnel=no,layer=0 | 553467.644, 2323559.478 |
| 1570550284 | 1565093193 | 3.074 | bridge=no,tunnel=no,layer=0 | 553467.644, 2323559.478 |
| 1318794058 | 1569630626 | 3.076 | bridge=no,tunnel=no,layer=0 | 553000.313, 2323013.171 |
| 1570544392 | 1569630626 | 3.076 | bridge=no,tunnel=no,layer=0 | 553000.313, 2323013.171 |
| 1570318301 | 1570329755 | 3.082 | bridge=no,tunnel=no,layer=0 | 552844.025, 2322046.462 |
| 1569638348 | 1569638337 | 3.089 | bridge=no,tunnel=no,layer=0 | 552206.919, 2321527.288 |
| 1569620585 | 1564583408 | 3.091 | bridge=no,tunnel=no,layer=1 | 552274.262, 2321477.053 |
| 1570245403 | 1570238931 | 3.092 | bridge=no,tunnel=no,layer=0 | 553289.134, 2322337.758 |
| 1570274486 | 1570274483 | 3.113 | bridge=no,tunnel=no,layer=0 | 551276.254, 2323534.549 |
| 1570280091 | 1570274483 | 3.113 | bridge=no,tunnel=no,layer=0 | 551276.254, 2323534.549 |
| 1569620585 | 1564583408 | 3.123 | bridge=no,tunnel=no,layer=1 | 552294.223, 2321468.604 |
| 1569968649 | 1569903247 | 3.131 | bridge=no,tunnel=no,layer=0 | 553321.196, 2322623.264 |
| 1569968650 | 1569903247 | 3.131 | bridge=no,tunnel=no,layer=0 | 553321.196, 2322623.264 |
| 1570237624 | 1365017479 | 3.140 | bridge=no,tunnel=no,layer=0 | 552299.022, 2321849.404 |
| 1570237627 | 1365017479 | 3.140 | bridge=no,tunnel=no,layer=0 | 552299.022, 2321849.404 |
| 1565093183 | 1570327483 | 3.145 | bridge=no,tunnel=no,layer=0 | 553228.04, 2323438.026 |
| 1570327481 | 1570327483 | 3.145 | bridge=no,tunnel=no,layer=0 | 553228.04, 2323438.026 |
| 1565093183 | 1570330109 | 3.152 | bridge=no,tunnel=no,layer=0 | 553228.04, 2323438.026 |
| 1570327481 | 1570330109 | 3.152 | bridge=no,tunnel=no,layer=0 | 553228.04, 2323438.026 |
| 1570312259 | 1570312260 | 3.161 | bridge=no,tunnel=no,layer=0 | 551742.512, 2323134.204 |
| 1569638340 | 1569638337 | 3.162 | bridge=no,tunnel=no,layer=0 | 552205.758, 2321526.232 |
| 1289075485 | 1216158205 | 3.175 | bridge=no,tunnel=no,layer=0 | 553877.056, 2322165.724 |
| 1569586535 | 1216158205 | 3.175 | bridge=no,tunnel=no,layer=0 | 553877.056, 2322165.724 |
| 1569585884 | 733919207 | 3.185 | bridge=no,tunnel=no,layer=0 | 553966.753, 2322183.978 |
| 1569585885 | 733919207 | 3.185 | bridge=no,tunnel=no,layer=0 | 553966.753, 2322183.978 |
| 1570281221 | 1569583356 | 3.197 | bridge=no,tunnel=no,layer=0 | 552436.87, 2321866.273 |
| 1570544386 | 1569617926 | 3.200 | bridge=no,tunnel=no,layer=0 | 553261.458, 2323115.564 |
| 1570544389 | 1569617926 | 3.200 | bridge=no,tunnel=no,layer=0 | 553261.458, 2323115.564 |
| 1289075479 | 1570245400 | 3.201 | bridge=no,tunnel=no,layer=0 | 553255.999, 2322341.348 |
| 1570303184 | 1570245400 | 3.201 | bridge=no,tunnel=no,layer=0 | 553255.999, 2322341.348 |
| 1570281223 | 1570281221 | 3.202 | bridge=no,tunnel=no,layer=0 | 552441.221, 2321861.019 |
| 1569585877 | 733919207 | 3.220 | bridge=no,tunnel=no,layer=0 | 553972.963, 2322185.548 |
| 1569585885 | 733919207 | 3.220 | bridge=no,tunnel=no,layer=0 | 553972.963, 2322185.548 |
| 1569617628 | 1570245396 | 3.224 | bridge=no,tunnel=no,layer=0 | 553299.707, 2322408.26 |
| 1570238915 | 1570245396 | 3.224 | bridge=no,tunnel=no,layer=0 | 553299.707, 2322408.26 |
| 1215981812 | 1216158211 | 3.240 | bridge=no,tunnel=no,layer=0 | 553844.535, 2322156.134 |
| 1569617631 | 1216158211 | 3.240 | bridge=no,tunnel=no,layer=0 | 553844.535, 2322156.134 |
| 1569622859 | 1216158211 | 3.240 | bridge=no,tunnel=no,layer=0 | 553844.535, 2322156.134 |
| 1569957712 | 1569957715 | 3.246 | bridge=no,tunnel=no,layer=0 | 551756.822, 2322490.496 |
| 1569905623 | 1569655971 | 3.262 | bridge=no,tunnel=no,layer=0 | 552064.758, 2321628.543 |
| 1569905625 | 1569655971 | 3.262 | bridge=no,tunnel=no,layer=0 | 552064.758, 2321628.543 |
| 1569903252 | 1569903247 | 3.271 | bridge=no,tunnel=no,layer=0 | 553298.809, 2322661.984 |
| 1569903254 | 1569903247 | 3.271 | bridge=no,tunnel=no,layer=0 | 553298.809, 2322661.984 |
| 1570245226 | 954137115 | 3.273 | bridge=no,tunnel=no,layer=0 | 551207.999, 2323463.106 |
| 1564583395 | 1570243717 | 3.275 | bridge=no,tunnel=no,layer=0 | 552956.953, 2321598.49 |
| 1570248736 | 1570243717 | 3.275 | bridge=no,tunnel=no,layer=0 | 552956.953, 2321598.49 |
| 1216158205 | 1569958645 | 3.285 | bridge=no,tunnel=no,layer=0 | 554232.714, 2322089.839 |
| 1117984373 | 1289075482 | 3.289 | bridge=no,tunnel=no,layer=0 | 553301.918, 2321793.51 |
| 1570306263 | 1289075482 | 3.289 | bridge=no,tunnel=no,layer=0 | 553301.918, 2321793.51 |
| 1570245709 | 1565093194 | 3.293 | bridge=no,tunnel=no,layer=0 | 553560.906, 2323643.307 |
| 1570548396 | 1565093194 | 3.293 | bridge=no,tunnel=no,layer=0 | 553560.906, 2323643.307 |
| 1570548399 | 1565093194 | 3.293 | bridge=no,tunnel=no,layer=0 | 553560.906, 2323643.307 |
| 1570280400 | 1570280428 | 3.294 | bridge=no,tunnel=no,layer=0 | 553022.911, 2322464.871 |
| 1570280403 | 1570280428 | 3.294 | bridge=no,tunnel=no,layer=0 | 553022.911, 2322464.871 |
| 954137115 | 1570245226 | 3.314 | bridge=no,tunnel=no,layer=0 | 551209.349, 2323460.078 |
| 1570284459 | 1570245226 | 3.314 | bridge=no,tunnel=no,layer=0 | 551209.349, 2323460.078 |
| 1570284461 | 1570245226 | 3.314 | bridge=no,tunnel=no,layer=0 | 551209.349, 2323460.078 |
| 1569620270 | 1569630626 | 3.318 | bridge=no,tunnel=no,layer=0 | 553010.248, 2322990.525 |
| 1570303181 | 1569630626 | 3.318 | bridge=no,tunnel=no,layer=0 | 553010.248, 2322990.525 |
| 1565093191 | 1565093181 | 3.328 | bridge=no,tunnel=no,layer=0 | 553791.488, 2323917.481 |
| 1570306262 | 1289075480 | 3.358 | bridge=no,tunnel=no,layer=0 | 553312.765, 2321862.619 |
| 1570547774 | 1289075480 | 3.358 | bridge=no,tunnel=no,layer=0 | 553312.765, 2321862.619 |
| 1569998477 | 1569998481 | 3.359 | bridge=no,tunnel=no,layer=0 | 552303.209, 2321830.325 |
| 1569998478 | 1569998481 | 3.359 | bridge=no,tunnel=no,layer=0 | 552303.209, 2321830.325 |
| 1569585196 | 1216789473 | 3.367 | bridge=no,tunnel=no,layer=0 | 552576.813, 2321585.563 |
| 1569585197 | 1216789473 | 3.367 | bridge=no,tunnel=no,layer=0 | 552576.813, 2321585.563 |
| 1570238782 | 1570238783 | 3.374 | bridge=no,tunnel=no,layer=0 | 552433.271, 2321880.495 |
| 1570240086 | 1570238783 | 3.374 | bridge=no,tunnel=no,layer=0 | 552433.271, 2321880.495 |
| 1570303190 | 1289075479 | 3.376 | bridge=no,tunnel=no,layer=0 | 553170.864, 2322005.071 |
| 1570303191 | 1289075479 | 3.376 | bridge=no,tunnel=no,layer=0 | 553170.864, 2322005.071 |
| 1570330313 | 1570312259 | 3.376 | bridge=no,tunnel=no,layer=0 | 551631.247, 2323164.493 |
| 1569652012 | 1569998477 | 3.377 | bridge=no,tunnel=no,layer=0 | 552125.503, 2321730.047 |
| 1569998481 | 1569998477 | 3.377 | bridge=no,tunnel=no,layer=0 | 552125.503, 2321730.047 |
| 1570244491 | 1565093173 | 3.385 | bridge=no,tunnel=no,layer=0 | 553506.516, 2323548.713 |
| 1570248738 | 1565093173 | 3.385 | bridge=no,tunnel=no,layer=0 | 553506.516, 2323548.713 |
| 1318794045 | 1318794048 | 3.390 | bridge=no,tunnel=no,layer=0 | 553291.049, 2323069.174 |
| 1569590204 | 1318794048 | 3.390 | bridge=no,tunnel=no,layer=0 | 553291.049, 2323069.174 |
| 1570548394 | 1570550133 | 3.403 | bridge=no,tunnel=no,layer=0 | 553561.571, 2323627.316 |
| 1570548396 | 1570550133 | 3.403 | bridge=no,tunnel=no,layer=0 | 553561.571, 2323627.316 |
| 1569960905 | 1216158205 | 3.405 | bridge=no,tunnel=no,layer=0 | 554232.475, 2322093.236 |
| 1569638348 | 1569905624 | 3.412 | bridge=no,tunnel=no,layer=0 | 552082.461, 2321651.054 |
| 1569652012 | 1569905624 | 3.412 | bridge=no,tunnel=no,layer=0 | 552082.461, 2321651.054 |
| 1569652007 | 1569652012 | 3.424 | bridge=no,tunnel=no,layer=0 | 552122.421, 2321731.575 |
| 1569998477 | 1569652012 | 3.424 | bridge=no,tunnel=no,layer=0 | 552122.421, 2321731.575 |
| 1318794059 | 1569628671 | 3.427 | bridge=no,tunnel=no,layer=0 | 552968.557, 2323008.521 |
| 1318794060 | 1569628671 | 3.427 | bridge=no,tunnel=no,layer=0 | 552968.557, 2323008.521 |
| 1216158203 | 1570306270 | 3.434 | bridge=no,tunnel=no,layer=0 | 554107.299, 2322085.977 |
| 1569958646 | 1570306270 | 3.434 | bridge=no,tunnel=no,layer=0 | 554107.299, 2322085.977 |
| 1570280397 | 1570280734 | 3.434 | bridge=no,tunnel=no,layer=0 | 552955.651, 2322414.675 |
| 1570280735 | 1570280734 | 3.434 | bridge=no,tunnel=no,layer=0 | 552955.651, 2322414.675 |
| 1569959252 | 1569655971 | 3.444 | bridge=no,tunnel=no,layer=0 | 551905.755, 2321675.526 |
| 1569959255 | 1569655971 | 3.444 | bridge=no,tunnel=no,layer=0 | 551905.755, 2321675.526 |
| 1570318602 | 1570312259 | 3.465 | bridge=no,tunnel=no,layer=0 | 551588.449, 2323174.885 |
| 1570330314 | 1570330317 | 3.475 | bridge=no,tunnel=no,layer=0 | 551719.945, 2323105.424 |
| 1564583411 | 1564583402 | 3.481 | bridge=no,tunnel=no,layer=0 | 552965.65, 2321569.919 |
| 1570245916 | 1564583402 | 3.481 | bridge=no,tunnel=no,layer=0 | 552965.65, 2321569.919 |
| 1570318272 | 1569585196 | 3.496 | bridge=no,tunnel=no,layer=0 | 552493.095, 2321874.387 |
| 1569650362 | 1569898954 | 3.503 | bridge=no,tunnel=no,layer=0 | 553816.253, 2322400.506 |
| 1569898960 | 1569898954 | 3.503 | bridge=no,tunnel=no,layer=0 | 553816.253, 2322400.506 |
| 1569630623 | 1569630629 | 3.512 | bridge=no,tunnel=no,layer=0 | 552981.213, 2322963.737 |
| 1569630625 | 1569630629 | 3.512 | bridge=no,tunnel=no,layer=0 | 552981.213, 2322963.737 |
| 1569617915 | 1569906392 | 3.517 | bridge=no,tunnel=no,layer=0 | 553261.327, 2323052.655 |
| 1569617917 | 1569906392 | 3.517 | bridge=no,tunnel=no,layer=0 | 553261.327, 2323052.655 |
| 1289075483 | 1289075478 | 3.521 | bridge=no,tunnel=no,layer=0 | 553364.429, 2321776.047 |
| 1570240552 | 1289075478 | 3.521 | bridge=no,tunnel=no,layer=0 | 553364.429, 2321776.047 |
| 1289075474 | 1569958643 | 3.523 | bridge=no,tunnel=no,layer=0 | 554231.569, 2322067.229 |
| 1570318271 | 1570281217 | 3.524 | bridge=no,tunnel=no,layer=0 | 552495.835, 2321872.171 |
| 1364735080 | 1569901632 | 3.526 | bridge=no,tunnel=no,layer=0 | 552741.789, 2322467.606 |
| 1570303333 | 1569901632 | 3.526 | bridge=no,tunnel=no,layer=0 | 552741.789, 2322467.606 |
| 1569903248 | 1570248959 | 3.529 | bridge=no,tunnel=no,layer=0 | 552993.334, 2322480.747 |
| 1569905617 | 1569655971 | 3.532 | bridge=no,tunnel=no,layer=0 | 552040.575, 2321644.205 |
| 1569905620 | 1569655971 | 3.532 | bridge=no,tunnel=no,layer=0 | 552040.575, 2321644.205 |
| 1570328562 | 1570329755 | 3.545 | bridge=no,tunnel=no,layer=0 | 552846.937, 2322052.436 |
| 1570242135 | 1570242507 | 3.549 | bridge=no,tunnel=no,layer=0 | 553258.223, 2322403.246 |
| 1569630623 | 1318794059 | 3.567 | bridge=no,tunnel=no,layer=0 | 552966.218, 2323002.26 |
| 1569630624 | 1318794059 | 3.567 | bridge=no,tunnel=no,layer=0 | 552966.218, 2323002.26 |
| 1569960906 | 1289075474 | 3.570 | bridge=no,tunnel=no,layer=0 | 554234.722, 2322063.991 |
| 1289075474 | 1569958643 | 3.572 | bridge=no,tunnel=no,layer=0 | 554234.46, 2322067.554 |
| 1570280303 | 1570543806 | 3.588 | bridge=no,tunnel=no,layer=0 | 552543.792, 2321914.579 |
| 1570543792 | 1570543806 | 3.588 | bridge=no,tunnel=no,layer=0 | 552543.792, 2321914.579 |
| 1565093196 | 1565093199 | 3.622 | bridge=no,tunnel=no,layer=0 | 552677.196, 2324151.488 |
| 1569909539 | 1365017479 | 3.628 | bridge=no,tunnel=no,layer=0 | 551910.953, 2321711.689 |
| 1569909542 | 1365017479 | 3.628 | bridge=no,tunnel=no,layer=0 | 551910.953, 2321711.689 |
| 1565093188 | 1570330109 | 3.629 | bridge=no,tunnel=no,layer=0 | 553228.077, 2323442.685 |
| 1570327483 | 1570330109 | 3.629 | bridge=no,tunnel=no,layer=0 | 553228.077, 2323442.685 |
| 1569585192 | 1216789473 | 3.639 | bridge=no,tunnel=no,layer=0 | 552578.352, 2321578.728 |
| 1569585197 | 1216789473 | 3.639 | bridge=no,tunnel=no,layer=0 | 552578.352, 2321578.728 |
| 1565093188 | 1570327481 | 3.643 | bridge=no,tunnel=no,layer=0 | 553228.077, 2323442.685 |
| 1570327483 | 1570327481 | 3.643 | bridge=no,tunnel=no,layer=0 | 553228.077, 2323442.685 |
| 1289075482 | 1564583395 | 3.661 | bridge=no,tunnel=no,layer=0 | 553291.603, 2321801.302 |
| 1570248605 | 1564583395 | 3.661 | bridge=no,tunnel=no,layer=0 | 553291.603, 2321801.302 |
| 1564583412 | 1564583402 | 3.663 | bridge=no,tunnel=no,layer=0 | 552936.27, 2321562.377 |
| 1570245914 | 1564583402 | 3.663 | bridge=no,tunnel=no,layer=0 | 552936.27, 2321562.377 |
| 1565093194 | 1565093193 | 3.666 | bridge=no,tunnel=no,layer=0 | 553548.44, 2323651.457 |
| 1570548358 | 1565093193 | 3.666 | bridge=no,tunnel=no,layer=0 | 553548.44, 2323651.457 |
| 1570304043 | 1569592404 | 3.677 | bridge=no,tunnel=no,layer=0 | 551918.881, 2322088.414 |
| 1364735061 | 1318794023 | 3.696 | bridge=no,tunnel=no,layer=0 | 553670.398, 2323151.256 |
| 1565093184 | 1565093193 | 3.697 | bridge=no,tunnel=no,layer=0 | 553249.528, 2323458.869 |
| 1570327485 | 1565093193 | 3.697 | bridge=no,tunnel=no,layer=0 | 553249.528, 2323458.869 |
| 1569905616 | 1569655972 | 3.713 | bridge=no,tunnel=no,layer=0 | 552043.024, 2321648.695 |
| 1569905617 | 1569655972 | 3.713 | bridge=no,tunnel=no,layer=0 | 552043.024, 2321648.695 |
| 1569958643 | 1289075474 | 3.713 | bridge=no,tunnel=no,layer=0 | 554211.681, 2322061.788 |
| 1569627698 | 1569608877 | 3.721 | bridge=no,tunnel=no,layer=0 | 553561.844, 2321972.99 |
| 1569627699 | 1569608877 | 3.721 | bridge=no,tunnel=no,layer=0 | 553561.844, 2321972.99 |
| 1565093184 | 1565093187 | 3.723 | bridge=no,tunnel=no,layer=0 | 553268.621, 2323438.643 |
| 1570323463 | 1565093187 | 3.723 | bridge=no,tunnel=no,layer=0 | 553268.621, 2323438.643 |
| 1564583401 | 1289075477 | 3.728 | bridge=no,tunnel=no,layer=0 | 552495.252, 2321474.241 |
| 1569583356 | 1289075477 | 3.728 | bridge=no,tunnel=no,layer=0 | 552495.252, 2321474.241 |
| 1569627713 | 1569627691 | 3.728 | bridge=no,tunnel=no,layer=0 | 553390.989, 2321839.329 |
| 1569627714 | 1569627691 | 3.728 | bridge=no,tunnel=no,layer=0 | 553390.989, 2321839.329 |
| 1570303196 | 595787185 | 3.738 | bridge=no,tunnel=no,layer=0 | 553182.149, 2321989.568 |
| 1570303197 | 595787185 | 3.738 | bridge=no,tunnel=no,layer=0 | 553182.149, 2321989.568 |
| 1570306257 | 1570280686 | 3.742 | bridge=no,tunnel=no,layer=0 | 553759.216, 2321336.625 |
| 1570306258 | 1570280686 | 3.742 | bridge=no,tunnel=no,layer=0 | 553759.216, 2321336.625 |
| 595787141 | 1215981813 | 3.744 | bridge=no,tunnel=no,layer=0 | 553861.11, 2322156.852 |
| 1569594628 | 1215981813 | 3.744 | bridge=no,tunnel=no,layer=0 | 553861.11, 2322156.852 |
| 1569594629 | 1215981813 | 3.744 | bridge=no,tunnel=no,layer=0 | 553861.11, 2322156.852 |
| 1569905609 | 1569652012 | 3.762 | bridge=no,tunnel=no,layer=0 | 552076.756, 2321657.367 |
| 1569905612 | 1569652012 | 3.762 | bridge=no,tunnel=no,layer=0 | 552076.756, 2321657.367 |
| 1570300293 | 1570300290 | 3.763 | bridge=no,tunnel=no,layer=0 | 550826.051, 2324120.287 |
| 1433296650 | 1570242507 | 3.769 | bridge=no,tunnel=no,layer=0 | 553255.624, 2322393.73 |
| 1570303144 | 1570242507 | 3.769 | bridge=no,tunnel=no,layer=0 | 553255.624, 2322393.73 |
| 1527789749 | 1446456748 | 3.780 | bridge=no,tunnel=no,layer=0 | 554070.939, 2322202.202 |
| 1569589277 | 1446456748 | 3.780 | bridge=no,tunnel=no,layer=0 | 554070.939, 2322202.202 |
| 1569909239 | 1569655971 | 3.795 | bridge=no,tunnel=no,layer=0 | 551909.993, 2321679.756 |
| 1569909240 | 1569655971 | 3.795 | bridge=no,tunnel=no,layer=0 | 551909.993, 2321679.756 |
| 1569959249 | 1216158211 | 3.796 | bridge=no,tunnel=no,layer=0 | 553818.379, 2322119.459 |
| 1569959251 | 1216158211 | 3.796 | bridge=no,tunnel=no,layer=0 | 553818.379, 2322119.459 |
| 1569620564 | 1569630623 | 3.801 | bridge=no,tunnel=no,layer=0 | 552966.828, 2322990.254 |
| 1570303182 | 1569630623 | 3.801 | bridge=no,tunnel=no,layer=0 | 552966.828, 2322990.254 |
| 1569909239 | 1365017479 | 3.809 | bridge=no,tunnel=no,layer=0 | 551914.085, 2321707.205 |
| 1569909242 | 1365017479 | 3.809 | bridge=no,tunnel=no,layer=0 | 551914.085, 2321707.205 |
| 1318794040 | 1364735074 | 3.837 | bridge=no,tunnel=no,layer=0 | 552793.033, 2324551.335 |
| 1364735081 | 1569901632 | 3.838 | bridge=no,tunnel=no,layer=0 | 552753.055, 2322464.178 |
| 1570303332 | 1569901632 | 3.838 | bridge=no,tunnel=no,layer=0 | 552753.055, 2322464.178 |
| 1570246377 | 1570245226 | 3.839 | bridge=no,tunnel=no,layer=0 | 551254.169, 2323447.322 |
| 1570284461 | 1570245226 | 3.839 | bridge=no,tunnel=no,layer=0 | 551254.169, 2323447.322 |
| 1570312268 | 1570245226 | 3.839 | bridge=no,tunnel=no,layer=0 | 551254.169, 2323447.322 |
| 1570246377 | 1570312270 | 3.840 | bridge=no,tunnel=no,layer=0 | 551254.169, 2323447.322 |
| 1570284461 | 1570312270 | 3.840 | bridge=no,tunnel=no,layer=0 | 551254.169, 2323447.322 |
| 1570303186 | 1570245400 | 3.840 | bridge=no,tunnel=no,layer=0 | 553277.156, 2322336.148 |
| 1570303189 | 1570245400 | 3.840 | bridge=no,tunnel=no,layer=0 | 553277.156, 2322336.148 |
| 1570312268 | 1570312270 | 3.840 | bridge=no,tunnel=no,layer=0 | 551254.169, 2323447.322 |
| 1289075483 | 1289075474 | 3.852 | bridge=no,tunnel=no,layer=0 | 553387.198, 2321793.043 |
| 1570237474 | 1289075474 | 3.852 | bridge=no,tunnel=no,layer=0 | 553387.198, 2321793.043 |
| 1570330312 | 1570330317 | 3.852 | bridge=no,tunnel=no,layer=0 | 551622.659, 2323128.895 |
| 1570330314 | 1570330317 | 3.852 | bridge=no,tunnel=no,layer=0 | 551622.659, 2323128.895 |
| 1569638372 | 1569905623 | 3.859 | bridge=no,tunnel=no,layer=0 | 552069.042, 2321628.091 |
| 1569655972 | 1569905623 | 3.859 | bridge=no,tunnel=no,layer=0 | 552069.042, 2321628.091 |
| 1570243717 | 1570245897 | 3.866 | bridge=no,tunnel=no,layer=0 | 552946.951, 2321596.201 |
| 1570248610 | 1570245897 | 3.866 | bridge=no,tunnel=no,layer=0 | 552946.951, 2321596.201 |
| 1570280089 | 1570300290 | 3.871 | bridge=no,tunnel=no,layer=0 | 551206.422, 2323526.01 |
| 1570300293 | 1570300290 | 3.871 | bridge=no,tunnel=no,layer=0 | 551206.422, 2323526.01 |
| 1570542848 | 1365017481 | 3.906 | bridge=no,tunnel=no,layer=0 | 552436.41, 2322048.291 |
| 1565093194 | 1570242256 | 3.908 | bridge=no,tunnel=no,layer=0 | 553574.962, 2323641.593 |
| 1570242257 | 1570242256 | 3.908 | bridge=no,tunnel=no,layer=0 | 553574.962, 2323641.593 |
| 1364735084 | 1569975856 | 3.923 | bridge=no,tunnel=no,layer=0 | 552309.514, 2322181.324 |
| 1570328577 | 1570329755 | 3.925 | bridge=no,tunnel=no,layer=0 | 552851.902, 2322049.973 |
| 1569626111 | 1569655972 | 3.933 | bridge=no,tunnel=no,layer=0 | 551873.232, 2321539.568 |
| 1569655971 | 1569655972 | 3.933 | bridge=no,tunnel=no,layer=0 | 551873.232, 2321539.568 |
| 1569594565 | 1289075477 | 3.936 | bridge=no,tunnel=no,layer=0 | 552507.195, 2321477.499 |
| 1289075477 | 1569583356 | 3.939 | bridge=no,tunnel=no,layer=0 | 552508.34, 2321473.729 |
| 1569589560 | 1569583356 | 3.939 | bridge=no,tunnel=no,layer=0 | 552508.34, 2321473.729 |
| 1570300274 | 1570300275 | 3.946 | bridge=no,tunnel=no,layer=0 | 550855.667, 2324143.528 |
| 1569648772 | 1569975855 | 3.949 | bridge=no,tunnel=no,layer=0 | 552301.284, 2322187.518 |
| 1570304042 | 1569975855 | 3.949 | bridge=no,tunnel=no,layer=0 | 552301.284, 2322187.518 |
| 1569622860 | 1216158211 | 3.953 | bridge=no,tunnel=no,layer=0 | 553541.738, 2322003.472 |
| 1569622861 | 1216158211 | 3.953 | bridge=no,tunnel=no,layer=0 | 553541.738, 2322003.472 |
| 1570318277 | 1570543806 | 3.954 | bridge=no,tunnel=no,layer=0 | 552492.37, 2321903.039 |
| 1570318278 | 1570543806 | 3.954 | bridge=no,tunnel=no,layer=0 | 552492.37, 2321903.039 |
| 1569638357 | 1569638367 | 3.960 | bridge=no,tunnel=no,layer=0 | 552176.137, 2321512.471 |
| 1569638378 | 1569638367 | 3.960 | bridge=no,tunnel=no,layer=0 | 552176.137, 2321512.471 |
| 1570548382 | 1565093174 | 3.961 | bridge=no,tunnel=no,layer=0 | 553549.577, 2323621.223 |
| 1570548392 | 1565093174 | 3.961 | bridge=no,tunnel=no,layer=0 | 553549.577, 2323621.223 |
| 1570280400 | 1570242137 | 3.963 | bridge=no,tunnel=no,layer=0 | 553022.911, 2322464.871 |
| 1570280403 | 1570242137 | 3.963 | bridge=no,tunnel=no,layer=0 | 553022.911, 2322464.871 |
| 1569905623 | 1569652012 | 3.967 | bridge=no,tunnel=no,layer=0 | 552078.214, 2321649.912 |
| 1569905624 | 1569652012 | 3.967 | bridge=no,tunnel=no,layer=0 | 552078.214, 2321649.912 |
| 1570318268 | 1570281217 | 3.968 | bridge=no,tunnel=no,layer=0 | 552499.609, 2321878.27 |
| 1365017479 | 1569903180 | 3.969 | bridge=no,tunnel=no,layer=0 | 551900.722, 2321992.489 |
| 1569621064 | 1569592405 | 3.969 | bridge=no,tunnel=no,layer=0 | 551930.326, 2322051.295 |
| 1569621064 | 1569648760 | 3.971 | bridge=no,tunnel=no,layer=0 | 551930.326, 2322051.295 |
| 1365017479 | 1569592405 | 3.976 | bridge=no,tunnel=no,layer=0 | 551900.722, 2321992.489 |
| 1569644173 | 1216158211 | 3.981 | bridge=no,tunnel=no,layer=0 | 553369.459, 2321866.763 |
| 1569644174 | 1216158211 | 3.981 | bridge=no,tunnel=no,layer=0 | 553369.459, 2321866.763 |
| 1569638357 | 1564583405 | 3.982 | bridge=no,tunnel=no,layer=0 | 552176.137, 2321512.471 |
| 1569638378 | 1564583405 | 3.982 | bridge=no,tunnel=no,layer=0 | 552176.137, 2321512.471 |
| 1565093171 | 1570244491 | 3.984 | bridge=no,tunnel=no,layer=0 | 553502.423, 2323551.212 |
| 1570246069 | 1570244491 | 3.984 | bridge=no,tunnel=no,layer=0 | 553502.423, 2323551.212 |
| 1569627691 | 897389759 | 4.011 | bridge=no,tunnel=no,layer=0 | 553418.535, 2321760.682 |
| 1570237482 | 897389759 | 4.011 | bridge=no,tunnel=no,layer=0 | 553418.535, 2321760.682 |
| 1318794048 | 1569941529 | 4.017 | bridge=no,tunnel=no,layer=0 | 553287.643, 2323061.792 |
| 1569617917 | 1569941529 | 4.017 | bridge=no,tunnel=no,layer=0 | 553287.643, 2323061.792 |
| 1364735083 | 1569975855 | 4.021 | bridge=no,tunnel=no,layer=0 | 552303.616, 2322179.833 |
| 1570302056 | 1569975855 | 4.021 | bridge=no,tunnel=no,layer=0 | 552303.616, 2322179.833 |
| 1570242507 | 1570242137 | 4.027 | bridge=no,tunnel=no,layer=0 | 553262.291, 2322404.93 |
| 1570242512 | 1570242137 | 4.027 | bridge=no,tunnel=no,layer=0 | 553262.291, 2322404.93 |
| 1569984909 | 1569908840 | 4.041 | bridge=no,tunnel=no,layer=0 | 552369.834, 2322126.231 |
| 1569905616 | 1569905610 | 4.043 | bridge=no,tunnel=no,layer=0 | 552053.276, 2321667.498 |
| 1569905618 | 1569905610 | 4.043 | bridge=no,tunnel=no,layer=0 | 552053.276, 2321667.498 |
| 595787135 | 1569903252 | 4.044 | bridge=no,tunnel=no,layer=0 | 553297.107, 2322674.176 |
| 1570284294 | 1569903252 | 4.044 | bridge=no,tunnel=no,layer=0 | 553297.107, 2322674.176 |
| 1570284295 | 1569903252 | 4.044 | bridge=no,tunnel=no,layer=0 | 553297.107, 2322674.176 |
| 1569617907 | 1569617917 | 4.063 | bridge=no,tunnel=no,layer=0 | 553276.591, 2323053.655 |
| 1570303172 | 1569617917 | 4.063 | bridge=no,tunnel=no,layer=0 | 553276.591, 2323053.655 |
| 1569908840 | 1569621064 | 4.064 | bridge=no,tunnel=no,layer=0 | 552373.802, 2322127.14 |
| 1569905616 | 1365017479 | 4.067 | bridge=no,tunnel=no,layer=0 | 552053.276, 2321667.498 |
| 1569905618 | 1365017479 | 4.067 | bridge=no,tunnel=no,layer=0 | 552053.276, 2321667.498 |
| 1569592404 | 1570304043 | 4.076 | bridge=no,tunnel=no,layer=0 | 551921.168, 2322084.813 |
| 1570304042 | 1570304043 | 4.076 | bridge=no,tunnel=no,layer=0 | 551921.168, 2322084.813 |
| 1564583407 | 1569620587 | 4.087 | bridge=no,tunnel=no,layer=0 | 552221.261, 2321514.339 |
| 1569620588 | 1569620587 | 4.087 | bridge=no,tunnel=no,layer=0 | 552221.261, 2321514.339 |
| 1569620618 | 1569620587 | 4.087 | bridge=no,tunnel=no,layer=0 | 552221.261, 2321514.339 |
| 1570311897 | 1213862160 | 4.094 | bridge=no,tunnel=no,layer=0 | 553876.059, 2321193.986 |
| 1570314316 | 1213862160 | 4.094 | bridge=no,tunnel=no,layer=0 | 553876.059, 2321193.986 |
| 1570318300 | 1570318302 | 4.094 | bridge=no,tunnel=no,layer=0 | 552773.722, 2321984.823 |
| 1570318301 | 1570318302 | 4.094 | bridge=no,tunnel=no,layer=0 | 552773.722, 2321984.823 |
| 1570318302 | 1570318300 | 4.096 | bridge=no,tunnel=no,layer=0 | 552775.428, 2321981.099 |
| 1569898959 | 1569898954 | 4.105 | bridge=no,tunnel=no,layer=0 | 553818.099, 2322391.913 |
| 1569898960 | 1569898954 | 4.105 | bridge=no,tunnel=no,layer=0 | 553818.099, 2322391.913 |
| 1570237617 | 1570238783 | 4.113 | bridge=no,tunnel=no,layer=0 | 552325.757, 2321858.552 |
| 1570238788 | 1570238783 | 4.113 | bridge=no,tunnel=no,layer=0 | 552325.757, 2321858.552 |
| 595787193 | 1570306269 | 4.114 | bridge=no,tunnel=no,layer=0 | 554110.586, 2322069.353 |
| 1569609412 | 1570306269 | 4.114 | bridge=no,tunnel=no,layer=0 | 554110.586, 2322069.353 |
| 1569903251 | 1569906396 | 4.123 | bridge=no,tunnel=no,layer=0 | 553181.052, 2322715.285 |
| 1569906397 | 1569906396 | 4.123 | bridge=no,tunnel=no,layer=0 | 553181.052, 2322715.285 |
| 1570303150 | 1570280392 | 4.124 | bridge=no,tunnel=no,layer=0 | 552952.662, 2322432.849 |
| 1570303153 | 1570280392 | 4.124 | bridge=no,tunnel=no,layer=0 | 552952.662, 2322432.849 |
| 1570308562 | 1365017480 | 4.130 | bridge=no,tunnel=no,layer=0 | 552764.728, 2321976.107 |
| 1569959252 | 1569626133 | 4.132 | bridge=no,tunnel=no,layer=0 | 551865.615, 2321682.174 |
| 1569959253 | 1569626133 | 4.132 | bridge=no,tunnel=no,layer=0 | 551865.615, 2321682.174 |
| 1569975856 | 1364735084 | 4.132 | bridge=no,tunnel=no,layer=0 | 552309.421, 2322168.186 |
| 1565093190 | 1565093181 | 4.138 | bridge=no,tunnel=no,layer=0 | 553215.014, 2324055.575 |
| 1215981812 | 1216158211 | 4.144 | bridge=no,tunnel=no,layer=0 | 553383.249, 2322637.298 |
| 1569617628 | 1216158211 | 4.144 | bridge=no,tunnel=no,layer=0 | 553383.249, 2322637.298 |
| 1569650365 | 1216158211 | 4.144 | bridge=no,tunnel=no,layer=0 | 553383.249, 2322637.298 |
| 1318794023 | 1364735061 | 4.153 | bridge=no,tunnel=no,layer=0 | 553670.016, 2323147.077 |
| 1318794060 | 1569628678 | 4.156 | bridge=no,tunnel=no,layer=0 | 552989.221, 2323017.474 |
| 1569617923 | 1569628678 | 4.156 | bridge=no,tunnel=no,layer=0 | 552989.221, 2323017.474 |
| 1570280734 | 1570280392 | 4.158 | bridge=no,tunnel=no,layer=0 | 552950.525, 2322424.984 |
| 1569620619 | 1564583409 | 4.159 | bridge=no,tunnel=no,layer=0 | 552201.275, 2321487.481 |
| 1364735082 | 1569975855 | 4.165 | bridge=no,tunnel=no,layer=0 | 552307.396, 2322167.604 |
| 1569955879 | 1569975855 | 4.165 | bridge=no,tunnel=no,layer=0 | 552307.396, 2322167.604 |
| 1569942995 | 1569906392 | 4.173 | bridge=no,tunnel=no,layer=0 | 553339.883, 2322707.306 |
| 1569942998 | 1569906392 | 4.173 | bridge=no,tunnel=no,layer=0 | 553339.883, 2322707.306 |
| 1570303190 | 1570303189 | 4.184 | bridge=no,tunnel=no,layer=0 | 553200.424, 2321998.137 |
| 1570303193 | 1570303189 | 4.184 | bridge=no,tunnel=no,layer=0 | 553200.424, 2321998.137 |
| 1570318301 | 1570318302 | 4.185 | bridge=no,tunnel=no,layer=0 | 552844.025, 2322046.462 |
| 1569957713 | 1569957712 | 4.186 | bridge=no,tunnel=no,layer=0 | 551753.154, 2322487.009 |
| 1569957715 | 1569957712 | 4.186 | bridge=no,tunnel=no,layer=0 | 551753.154, 2322487.009 |
| 1564583407 | 1564583404 | 4.200 | bridge=no,tunnel=no,layer=0 | 552221.261, 2321514.339 |
| 1569620588 | 1564583404 | 4.200 | bridge=no,tunnel=no,layer=0 | 552221.261, 2321514.339 |
| 1569620618 | 1564583404 | 4.200 | bridge=no,tunnel=no,layer=0 | 552221.261, 2321514.339 |
| 1570306269 | 1289075474 | 4.200 | bridge=no,tunnel=no,layer=0 | 554116.556, 2322061.636 |
| 1570306271 | 1289075474 | 4.200 | bridge=no,tunnel=no,layer=0 | 554116.556, 2322061.636 |
| 1565093191 | 1565093181 | 4.221 | bridge=no,tunnel=no,layer=0 | 553175.668, 2324065.587 |
| 1569620588 | 1569638337 | 4.224 | bridge=no,tunnel=no,layer=0 | 552213.096, 2321522.991 |
| 1569955544 | 1569973205 | 4.231 | bridge=no,tunnel=no,layer=0 | 551829.729, 2321501.249 |
| 1565093189 | 1565093181 | 4.234 | bridge=no,tunnel=no,layer=0 | 553240.266, 2324049.159 |
| 1569975855 | 1569908840 | 4.247 | bridge=no,tunnel=no,layer=0 | 552315.465, 2322156.285 |
| 1570302055 | 1569975855 | 4.247 | bridge=no,tunnel=no,layer=0 | 552311.643, 2322181.873 |
| 1570302056 | 1569975855 | 4.247 | bridge=no,tunnel=no,layer=0 | 552311.643, 2322181.873 |
| 1569906303 | 1569975855 | 4.248 | bridge=no,tunnel=no,layer=0 | 552315.464, 2322169.998 |
| 1569955879 | 1569975855 | 4.248 | bridge=no,tunnel=no,layer=0 | 552315.464, 2322169.998 |
| 1570244491 | 1565093187 | 4.257 | bridge=no,tunnel=no,layer=0 | 553506.516, 2323548.713 |
| 1570248738 | 1565093187 | 4.257 | bridge=no,tunnel=no,layer=0 | 553506.516, 2323548.713 |
| 1569905609 | 1365017479 | 4.259 | bridge=no,tunnel=no,layer=0 | 552059.303, 2321668.081 |
| 1569905610 | 1365017479 | 4.259 | bridge=no,tunnel=no,layer=0 | 552059.303, 2321668.081 |
| 1569998478 | 595787168 | 4.259 | bridge=no,tunnel=no,layer=0 | 552303.766, 2321834.92 |
| 1570237625 | 595787168 | 4.259 | bridge=no,tunnel=no,layer=0 | 552303.766, 2321834.92 |
| 957752517 | 1569975855 | 4.263 | bridge=no,tunnel=no,layer=0 | 552316.429, 2322167.101 |
| 1569955880 | 1569975855 | 4.263 | bridge=no,tunnel=no,layer=0 | 552316.429, 2322167.101 |
| 1569617923 | 1570330109 | 4.269 | bridge=no,tunnel=no,layer=0 | 553238.578, 2323104.19 |
| 1569617926 | 1570330109 | 4.269 | bridge=no,tunnel=no,layer=0 | 553238.578, 2323104.19 |
| 1569648760 | 1569621064 | 4.279 | bridge=no,tunnel=no,layer=0 | 552310.031, 2322159.201 |
| 1569908840 | 1569621064 | 4.279 | bridge=no,tunnel=no,layer=0 | 552310.031, 2322159.201 |
| 1569648760 | 1569975855 | 4.280 | bridge=no,tunnel=no,layer=0 | 552310.031, 2322159.201 |
| 1569908840 | 1569975855 | 4.280 | bridge=no,tunnel=no,layer=0 | 552310.031, 2322159.201 |
| 1569958643 | 1570306271 | 4.286 | bridge=no,tunnel=no,layer=0 | 554122.892, 2322053.3 |
| 1569958644 | 1570306271 | 4.286 | bridge=no,tunnel=no,layer=0 | 554122.892, 2322053.3 |
| 1569959250 | 1289075474 | 4.292 | bridge=no,tunnel=no,layer=0 | 553828.748, 2322085.161 |
| 1570238783 | 1570237617 | 4.313 | bridge=no,tunnel=no,layer=0 | 552432.492, 2321883.78 |
| 1569621063 | 1569905602 | 4.319 | bridge=no,tunnel=no,layer=0 | 551855.723, 2321984.357 |
| 1569621074 | 1569905602 | 4.319 | bridge=no,tunnel=no,layer=0 | 551855.723, 2321984.357 |
| 1570245395 | 1570242137 | 4.321 | bridge=no,tunnel=no,layer=0 | 553270.377, 2322408.121 |
| 1570245398 | 1570242137 | 4.321 | bridge=no,tunnel=no,layer=0 | 553270.377, 2322408.121 |
| 1569958645 | 1216158205 | 4.327 | bridge=no,tunnel=no,layer=0 | 554213.529, 2322093.097 |
| 1565093183 | 1565093187 | 4.341 | bridge=no,tunnel=no,layer=0 | 553249.496, 2323420.021 |
| 1570323467 | 1565093187 | 4.341 | bridge=no,tunnel=no,layer=0 | 553249.496, 2323420.021 |
| 1569628665 | 1318794050 | 4.362 | bridge=yes,tunnel=no,layer=1 | 552885.972, 2322921.609 |
| 1570237629 | 1569998481 | 4.363 | bridge=no,tunnel=no,layer=0 | 552304.524, 2321831.779 |
| 1365017479 | 1569903180 | 4.367 | bridge=no,tunnel=no,layer=0 | 552298.285, 2321852.456 |
| 1570237624 | 1569903180 | 4.367 | bridge=no,tunnel=no,layer=0 | 552298.285, 2321852.456 |
| 1570314316 | 1213862160 | 4.384 | bridge=no,tunnel=no,layer=0 | 553875.814, 2321194.268 |
| 1570280675 | 1570306257 | 4.387 | bridge=no,tunnel=no,layer=0 | 553764.213, 2321337.427 |
| 1570280676 | 1570306257 | 4.387 | bridge=no,tunnel=no,layer=0 | 553764.213, 2321337.427 |
| 1570306257 | 1570280676 | 4.399 | bridge=no,tunnel=no,layer=0 | 553761.546, 2321333.751 |
| 1570306257 | 1570280676 | 4.399 | bridge=no,tunnel=no,layer=0 | 553761.538, 2321333.76 |
| 1570243716 | 1570245907 | 4.409 | bridge=no,tunnel=no,layer=0 | 552928.394, 2321590.94 |
| 1570243723 | 1570245907 | 4.409 | bridge=no,tunnel=no,layer=0 | 552928.394, 2321590.94 |
| 1569903247 | 1569903218 | 4.418 | bridge=no,tunnel=no,layer=0 | 553174.657, 2322690.341 |
| 1569903248 | 1569903218 | 4.418 | bridge=no,tunnel=no,layer=0 | 553174.657, 2322690.341 |
| 1569903250 | 1569903218 | 4.418 | bridge=no,tunnel=no,layer=0 | 553174.657, 2322690.341 |
| 1569906361 | 1569903218 | 4.418 | bridge=no,tunnel=no,layer=0 | 553174.657, 2322690.341 |
| 1569644150 | 1570306264 | 4.424 | bridge=no,tunnel=no,layer=0 | 553411.285, 2321907.914 |
| 1569644151 | 1570306264 | 4.424 | bridge=no,tunnel=no,layer=0 | 553411.285, 2321907.914 |
| 1570280676 | 1570306257 | 4.429 | bridge=no,tunnel=no,layer=0 | 553766.786, 2321334.32 |
| 1570281221 | 1569583356 | 4.429 | bridge=no,tunnel=no,layer=0 | 552446.58, 2321862.275 |
| 1570281224 | 1569583356 | 4.429 | bridge=no,tunnel=no,layer=0 | 552446.58, 2321862.275 |
| 1570281225 | 1569583356 | 4.429 | bridge=no,tunnel=no,layer=0 | 552446.58, 2321862.275 |
| 1569594563 | 1289075478 | 4.430 | bridge=no,tunnel=no,layer=0 | 552516.148, 2321446.394 |
| 1570280676 | 1570306257 | 4.430 | bridge=no,tunnel=no,layer=0 | 553766.794, 2321334.311 |
| 1570238935 | 1570245403 | 4.434 | bridge=no,tunnel=no,layer=0 | 553288.036, 2322333.449 |
| 1569627713 | 1289075474 | 4.437 | bridge=no,tunnel=no,layer=0 | 553390.989, 2321839.329 |
| 1569627714 | 1289075474 | 4.437 | bridge=no,tunnel=no,layer=0 | 553390.989, 2321839.329 |
| 1569638357 | 1569638348 | 4.447 | bridge=no,tunnel=no,layer=0 | 552194.337, 2321532.262 |
| 1569638359 | 1569638348 | 4.447 | bridge=no,tunnel=no,layer=0 | 552194.337, 2321532.262 |
| 1569942995 | 1569941529 | 4.449 | bridge=no,tunnel=no,layer=0 | 553368.569, 2322700.425 |
| 1569942996 | 1569941529 | 4.449 | bridge=no,tunnel=no,layer=0 | 553368.569, 2322700.425 |
| 1570303146 | 1570242507 | 4.454 | bridge=no,tunnel=no,layer=0 | 553247.315, 2322362.758 |
| 1570307097 | 1570242507 | 4.454 | bridge=no,tunnel=no,layer=0 | 553247.315, 2322362.758 |
| 1570238912 | 1570238933 | 4.455 | bridge=no,tunnel=no,layer=0 | 553306.672, 2322394.824 |
| 1569628721 | 1569630623 | 4.458 | bridge=no,tunnel=no,layer=0 | 552972.901, 2322972.775 |
| 1570303181 | 1569630623 | 4.458 | bridge=no,tunnel=no,layer=0 | 552972.901, 2322972.775 |
| 1213862160 | 1570311897 | 4.473 | bridge=no,tunnel=no,layer=0 | 553870.171, 2321189.704 |
| 1213862160 | 1570311898 | 4.479 | bridge=no,tunnel=no,layer=0 | 553847.286, 2321188.984 |
| 1569585192 | 1570243721 | 4.491 | bridge=no,tunnel=no,layer=0 | 552626.693, 2321509.818 |
| 1570242122 | 1570243721 | 4.491 | bridge=no,tunnel=no,layer=0 | 552626.693, 2321509.818 |
| 1570243716 | 1570243721 | 4.491 | bridge=no,tunnel=no,layer=0 | 552626.693, 2321509.818 |
| 1569043947 | 1570238933 | 4.492 | bridge=no,tunnel=no,layer=0 | 553297.286, 2322353.002 |
| 1570303140 | 1570238933 | 4.492 | bridge=no,tunnel=no,layer=0 | 553297.286, 2322353.002 |
| 1569958643 | 1289075474 | 4.520 | bridge=no,tunnel=no,layer=0 | 554125.67, 2322053.566 |
| 1569959255 | 1569655972 | 4.522 | bridge=no,tunnel=no,layer=0 | 551909.166, 2321674.961 |
| 1216158204 | 1570306271 | 4.523 | bridge=no,tunnel=no,layer=0 | 554114.124, 2322052.032 |
| 1564583395 | 1289075476 | 4.523 | bridge=no,tunnel=no,layer=0 | 553004.614, 2322010.56 |
| 1569958644 | 1570306271 | 4.523 | bridge=no,tunnel=no,layer=0 | 554114.124, 2322052.032 |
| 1570326387 | 1289075476 | 4.523 | bridge=no,tunnel=no,layer=0 | 553004.614, 2322010.56 |
| 1289075474 | 1569958643 | 4.527 | bridge=no,tunnel=no,layer=0 | 554124.57, 2322058.008 |
| 1289075474 | 1569958643 | 4.527 | bridge=no,tunnel=no,layer=0 | 554124.58, 2322058.009 |
| 1570318274 | 1570543806 | 4.527 | bridge=no,tunnel=no,layer=0 | 552486.084, 2321905.586 |
| 1570318275 | 1570543806 | 4.527 | bridge=no,tunnel=no,layer=0 | 552486.084, 2321905.586 |
| 1569628665 | 1318794050 | 4.530 | bridge=yes,tunnel=no,layer=1 | 552859.501, 2322908.608 |
| 1216158211 | 1569617628 | 4.542 | bridge=no,tunnel=no,layer=0 | 553349.182, 2322623.819 |
| 1569976264 | 1569617628 | 4.542 | bridge=no,tunnel=no,layer=0 | 553349.182, 2322623.819 |
| 1569909240 | 1569655972 | 4.545 | bridge=no,tunnel=no,layer=0 | 551909.433, 2321676.002 |
| 1569958643 | 1289075474 | 4.546 | bridge=no,tunnel=no,layer=0 | 554122.892, 2322053.3 |
| 1569958644 | 1289075474 | 4.546 | bridge=no,tunnel=no,layer=0 | 554122.892, 2322053.3 |
| 1109241083 | 1318794055 | 4.557 | bridge=no,tunnel=no,layer=0 | 553236.417, 2323084.572 |
| 1570303176 | 1318794055 | 4.557 | bridge=no,tunnel=no,layer=0 | 553236.417, 2323084.572 |
| 1216158203 | 1216158205 | 4.563 | bridge=no,tunnel=no,layer=0 | 554107.299, 2322085.977 |
| 1569958646 | 1216158205 | 4.563 | bridge=no,tunnel=no,layer=0 | 554107.299, 2322085.977 |
| 1569626133 | 1569958280 | 4.570 | bridge=no,tunnel=no,layer=0 | 551863.357, 2321699.775 |
| 1569638348 | 1569638340 | 4.570 | bridge=no,tunnel=no,layer=0 | 552082.461, 2321651.054 |
| 1569652012 | 1569638340 | 4.570 | bridge=no,tunnel=no,layer=0 | 552082.461, 2321651.054 |
| 1569958886 | 1569958280 | 4.570 | bridge=no,tunnel=no,layer=0 | 551863.357, 2321699.775 |
| 1213862160 | 1570311897 | 4.582 | bridge=no,tunnel=no,layer=0 | 553870.054, 2321189.701 |
| 1569043947 | 1570238933 | 4.582 | bridge=no,tunnel=no,layer=0 | 553304.491, 2322384.568 |
| 1570303142 | 1570238933 | 4.582 | bridge=no,tunnel=no,layer=0 | 553304.491, 2322384.568 |
| 1570314316 | 1213862160 | 4.582 | bridge=no,tunnel=no,layer=0 | 553875.647, 2321194.461 |
| 1569956894 | 1569958280 | 4.585 | bridge=no,tunnel=no,layer=0 | 551869.48, 2321699.385 |
| 1318794058 | 1318794055 | 4.603 | bridge=no,tunnel=no,layer=0 | 553233.252, 2323092.862 |
| 1570544382 | 1318794055 | 4.603 | bridge=no,tunnel=no,layer=0 | 553233.252, 2323092.862 |
| 595787193 | 1216158202 | 4.616 | bridge=no,tunnel=no,layer=0 | 553916.288, 2322105.643 |
| 1569592591 | 1216158202 | 4.616 | bridge=no,tunnel=no,layer=0 | 553916.288, 2322105.643 |
| 1569592592 | 1216158202 | 4.616 | bridge=no,tunnel=no,layer=0 | 553916.288, 2322105.643 |
| 1569958282 | 1569958280 | 4.618 | bridge=no,tunnel=no,layer=0 | 551870.366, 2321708.552 |
| 1570318274 | 1570280302 | 4.638 | bridge=no,tunnel=no,layer=0 | 552490.487, 2321906.928 |
| 1570318277 | 1570280302 | 4.638 | bridge=no,tunnel=no,layer=0 | 552490.487, 2321906.928 |
| 1570240542 | 1289075478 | 4.668 | bridge=no,tunnel=no,layer=0 | 553309.667, 2321778.483 |
| 1569903254 | 1569903218 | 4.671 | bridge=no,tunnel=no,layer=0 | 553297.145, 2322659.168 |
| 1570280684 | 640496776 | 4.673 | bridge=no,tunnel=no,layer=0 | 553750.413, 2321339.64 |
| 1570280686 | 640496776 | 4.673 | bridge=no,tunnel=no,layer=0 | 553750.413, 2321339.64 |
| 1569587590 | 1216158205 | 4.676 | bridge=no,tunnel=no,layer=0 | 554104.482, 2322086.255 |
| 1570281215 | 1570306993 | 4.678 | bridge=no,tunnel=no,layer=0 | 552458.731, 2321865.247 |
| 1289075483 | 1569627691 | 4.681 | bridge=no,tunnel=no,layer=0 | 553387.198, 2321793.043 |
| 1569909539 | 1569905602 | 4.681 | bridge=no,tunnel=no,layer=0 | 551869.687, 2321716.098 |
| 1569909541 | 1569905602 | 4.681 | bridge=no,tunnel=no,layer=0 | 551869.687, 2321716.098 |
| 1570237474 | 1569627691 | 4.681 | bridge=no,tunnel=no,layer=0 | 553387.198, 2321793.043 |
| 1570240542 | 1570280685 | 4.681 | bridge=no,tunnel=no,layer=0 | 553723.697, 2321340.826 |
| 1570280663 | 1570280685 | 4.681 | bridge=no,tunnel=no,layer=0 | 553723.697, 2321340.826 |
| 1565093192 | 1565093181 | 4.683 | bridge=no,tunnel=no,layer=0 | 553688.106, 2323943.322 |
| 1569992868 | 1570542844 | 4.686 | bridge=no,tunnel=no,layer=0 | 552434.197, 2322077.957 |
| 1569992869 | 1570542844 | 4.686 | bridge=no,tunnel=no,layer=0 | 552434.197, 2322077.957 |
| 1570280302 | 1173349928 | 4.686 | bridge=no,tunnel=no,layer=0 | 552480.655, 2321903.632 |
| 1570280306 | 1173349928 | 4.686 | bridge=no,tunnel=no,layer=0 | 552480.655, 2321903.632 |
| 1570245407 | 1569968649 | 4.699 | bridge=no,tunnel=no,layer=0 | 553332.839, 2322615.831 |
| 1570284300 | 1569968649 | 4.699 | bridge=no,tunnel=no,layer=0 | 553332.839, 2322615.831 |
| 1570284301 | 1569968649 | 4.699 | bridge=no,tunnel=no,layer=0 | 553332.839, 2322615.831 |
| 1569630626 | 1569617915 | 4.715 | bridge=no,tunnel=no,layer=0 | 553012.265, 2322977.361 |
| 1569630627 | 1569617915 | 4.715 | bridge=no,tunnel=no,layer=0 | 553012.265, 2322977.361 |
| 1570306269 | 1216158205 | 4.716 | bridge=no,tunnel=no,layer=0 | 554113.181, 2322076.688 |
| 1570306270 | 1216158205 | 4.716 | bridge=no,tunnel=no,layer=0 | 554113.181, 2322076.688 |
| 1569903247 | 1569903218 | 4.717 | bridge=no,tunnel=no,layer=0 | 553269.511, 2322412.656 |
| 1570242137 | 1569903218 | 4.717 | bridge=no,tunnel=no,layer=0 | 553269.511, 2322412.656 |
| 1569659652 | 1569628664 | 4.718 | bridge=no,tunnel=no,layer=0 | 552785.721, 2322519.698 |
| 1570306257 | 1570280675 | 4.718 | bridge=no,tunnel=no,layer=0 | 553759.216, 2321336.625 |
| 1570306258 | 1570280675 | 4.718 | bridge=no,tunnel=no,layer=0 | 553759.216, 2321336.625 |
| 1570303190 | 1570238931 | 4.722 | bridge=no,tunnel=no,layer=0 | 553200.424, 2321998.137 |
| 1570303193 | 1570238931 | 4.722 | bridge=no,tunnel=no,layer=0 | 553200.424, 2321998.137 |
| 1569958645 | 1216158205 | 4.727 | bridge=no,tunnel=no,layer=0 | 554116.569, 2322086.339 |
| 1569958646 | 1216158205 | 4.727 | bridge=no,tunnel=no,layer=0 | 554116.569, 2322086.339 |
| 1569898959 | 1216158205 | 4.732 | bridge=no,tunnel=no,layer=0 | 553818.099, 2322391.913 |
| 1569898960 | 1216158205 | 4.732 | bridge=no,tunnel=no,layer=0 | 553818.099, 2322391.913 |
| 1318794062 | 1318794052 | 4.736 | bridge=yes,tunnel=no,layer=1 | 552869.83, 2322955.026 |
| 1570542848 | 1569999329 | 4.737 | bridge=no,tunnel=no,layer=0 | 552405.945, 2322042.352 |
| 1569958645 | 1216158205 | 4.740 | bridge=no,tunnel=no,layer=0 | 554117.535, 2322086.406 |
| 1570303184 | 1570242507 | 4.742 | bridge=no,tunnel=no,layer=0 | 553245.157, 2322355.093 |
| 1570303148 | 1570280392 | 4.760 | bridge=no,tunnel=no,layer=0 | 552960.881, 2322465.957 |
| 1570303155 | 1570280392 | 4.760 | bridge=no,tunnel=no,layer=0 | 552960.881, 2322465.957 |
| 1570240542 | 1289075478 | 4.780 | bridge=no,tunnel=no,layer=0 | 553723.697, 2321340.826 |
| 1570280663 | 1289075478 | 4.780 | bridge=no,tunnel=no,layer=0 | 553723.697, 2321340.826 |
| 1565093171 | 1570248738 | 4.788 | bridge=no,tunnel=no,layer=0 | 553502.423, 2323551.212 |
| 1570246069 | 1570248738 | 4.788 | bridge=no,tunnel=no,layer=0 | 553502.423, 2323551.212 |
| 1570303186 | 1570238933 | 4.793 | bridge=no,tunnel=no,layer=0 | 553295.322, 2322342.924 |
| 1570237502 | 1570237481 | 4.810 | bridge=no,tunnel=no,layer=0 | 553752.868, 2321345.613 |
| 1570306258 | 1570237481 | 4.810 | bridge=no,tunnel=no,layer=0 | 553752.868, 2321345.613 |
| 1570329888 | 1570322051 | 4.810 | bridge=no,tunnel=no,layer=0 | 552862.733, 2322039.836 |
| 1570329890 | 1570322051 | 4.810 | bridge=no,tunnel=no,layer=0 | 552862.733, 2322039.836 |
| 1569905602 | 1569958280 | 4.811 | bridge=no,tunnel=no,layer=0 | 551864.346, 2321709.109 |
| 1569958886 | 1569958280 | 4.811 | bridge=no,tunnel=no,layer=0 | 551864.346, 2321709.109 |
| 1569585877 | 1446456748 | 4.823 | bridge=no,tunnel=no,layer=0 | 554051.416, 2322258.053 |
| 1289075478 | 1570280663 | 4.839 | bridge=no,tunnel=no,layer=0 | 553729.067, 2321341.84 |
| 1570306260 | 1570280663 | 4.839 | bridge=no,tunnel=no,layer=0 | 553729.067, 2321341.84 |
| 1569968650 | 1569903218 | 4.849 | bridge=no,tunnel=no,layer=0 | 553318.148, 2322623.985 |
| 1289075476 | 1564583395 | 4.854 | bridge=no,tunnel=no,layer=0 | 552958.443, 2321593.869 |
| 1570243717 | 1564583395 | 4.854 | bridge=no,tunnel=no,layer=0 | 552958.443, 2321593.869 |
| 1569999329 | 595787163 | 4.855 | bridge=no,tunnel=no,layer=0 | 552411.838, 2322039.094 |
| 1109241086 | 1318794045 | 4.856 | bridge=no,tunnel=no,layer=0 | 553291.73, 2323080.576 |
| 1570303174 | 1318794045 | 4.856 | bridge=no,tunnel=no,layer=0 | 553291.73, 2323080.576 |
| 1569617921 | 1569617919 | 4.868 | bridge=no,tunnel=no,layer=0 | 553252.034, 2323056.355 |
| 1569906392 | 1569617919 | 4.868 | bridge=no,tunnel=no,layer=0 | 553252.034, 2323056.355 |
| 1569959626 | 1569959624 | 4.874 | bridge=no,tunnel=no,layer=0 | 551735.105, 2322529.121 |
| 1569959631 | 1569959624 | 4.874 | bridge=no,tunnel=no,layer=0 | 551735.105, 2322529.121 |
| 1569903247 | 1570242135 | 4.887 | bridge=no,tunnel=no,layer=0 | 553269.511, 2322412.656 |
| 1570242137 | 1570242135 | 4.887 | bridge=no,tunnel=no,layer=0 | 553269.511, 2322412.656 |
| 1570550284 | 1565093182 | 4.890 | bridge=no,tunnel=no,layer=0 | 553465.88, 2323561.996 |
| 1570280307 | 1570284457 | 4.897 | bridge=no,tunnel=no,layer=0 | 552450.456, 2321895.59 |
| 1569974016 | 1569975306 | 4.903 | bridge=no,tunnel=no,layer=0 | 551811.471, 2321466.583 |
| 1569974017 | 1569975306 | 4.903 | bridge=no,tunnel=no,layer=0 | 551811.471, 2321466.583 |
| 1569998496 | 595787168 | 4.930 | bridge=no,tunnel=no,layer=0 | 552329.938, 2321841.278 |
| 1570240085 | 595787168 | 4.930 | bridge=no,tunnel=no,layer=0 | 552329.938, 2321841.278 |
| 1569905620 | 1569655972 | 4.931 | bridge=no,tunnel=no,layer=0 | 552038.755, 2321641.178 |
| 1318794045 | 1318794044 | 4.937 | bridge=no,tunnel=no,layer=0 | 553275.995, 2323106.613 |
| 1318794046 | 1318794044 | 4.937 | bridge=no,tunnel=no,layer=0 | 553275.995, 2323106.613 |
| 1569638340 | 1569652012 | 4.937 | bridge=no,tunnel=no,layer=0 | 552077.686, 2321649.036 |
| 1569652007 | 1569652012 | 4.937 | bridge=no,tunnel=no,layer=0 | 552077.686, 2321649.036 |
| 1569648774 | 1570304042 | 4.941 | bridge=no,tunnel=no,layer=0 | 552299.773, 2322192.228 |
| 1570304043 | 1570304042 | 4.941 | bridge=no,tunnel=no,layer=0 | 552299.773, 2322192.228 |
| 1569648772 | 1569648774 | 4.943 | bridge=no,tunnel=no,layer=0 | 552301.284, 2322187.518 |
| 1570304042 | 1569648774 | 4.943 | bridge=no,tunnel=no,layer=0 | 552301.284, 2322187.518 |
| 1570318300 | 1570318280 | 4.943 | bridge=no,tunnel=no,layer=0 | 552773.722, 2321984.823 |
| 1570318301 | 1570318280 | 4.943 | bridge=no,tunnel=no,layer=0 | 552773.722, 2321984.823 |
| 1570237481 | 1570306258 | 4.944 | bridge=no,tunnel=no,layer=0 | 553758.134, 2321346.726 |
| 1570280675 | 1570306258 | 4.944 | bridge=no,tunnel=no,layer=0 | 553758.134, 2321346.726 |
| 1216158204 | 1289075474 | 4.946 | bridge=no,tunnel=no,layer=0 | 553918.213, 2322088.782 |
| 1569608877 | 1289075474 | 4.946 | bridge=no,tunnel=no,layer=0 | 553918.213, 2322088.782 |
| 1569608878 | 1289075474 | 4.946 | bridge=no,tunnel=no,layer=0 | 553918.213, 2322088.782 |
| 1325575751 | 1570303321 | 4.955 | bridge=no,tunnel=no,layer=0 | 552399.19, 2322187.14 |
| 1570302057 | 1570303321 | 4.955 | bridge=no,tunnel=no,layer=0 | 552399.19, 2322187.14 |
| 1564583405 | 1564583409 | 4.968 | bridge=no,tunnel=no,layer=0 | 552255.811, 2321454.339 |
| 1569620609 | 1564583409 | 4.968 | bridge=no,tunnel=no,layer=0 | 552255.811, 2321454.339 |
| 1569940717 | 1569908839 | 4.969 | bridge=no,tunnel=no,layer=0 | 552459.416, 2322194.845 |
| 1570280423 | 1570280392 | 4.973 | bridge=no,tunnel=no,layer=0 | 552963.509, 2322476.48 |
| 1569968652 | 1569976264 | 4.991 | bridge=no,tunnel=no,layer=0 | 553348.712, 2322615.04 |
| 1216158205 | 1569942995 | 4.992 | bridge=no,tunnel=no,layer=0 | 553365.392, 2322696.054 |
| 1569938411 | 1569942995 | 4.992 | bridge=no,tunnel=no,layer=0 | 553365.392, 2322696.054 |
| 1364735077 | 1569908844 | 4.994 | bridge=no,tunnel=no,layer=0 | 552457.603, 2322199.499 |
| 1569940717 | 1569908844 | 4.994 | bridge=no,tunnel=no,layer=0 | 552457.603, 2322199.499 |

## Giao cắt hình học không có node chung

Cặp way cùng tầng giao nhau nhưng không có node ID chung (không tự tách): **17**.

| Way A | Way B |
|---:|---:|
| 849653237 | 1193924636 |
| 954120041 | 1193924634 |
| 954135784 | 1193924634 |
| 1016759177 | 1193924634 |
| 1109241087 | 1569903248 |
| 1193924626 | 1193924640 |
| 1193924626 | 1569659653 |
| 1193924635 | 1364735070 |
| 1193924635 | 1364735071 |
| 1193924635 | 1565093182 |
| 1193924635 | 1565093193 |
| 1193924635 | 1570242256 |
| 1193924635 | 1570245709 |
| 1193924635 | 1570550133 |
| 1213862160 | 1570281036 |
| 1213862160 | 1570311897 |
| 1213862160 | 1570311898 |

## Barrier node liên quan

Các dòng dưới lấy từ `barriers-inventory.csv`, nằm trên node đầu ra và vẫn `unknown`.

| Node OSM | Barrier | Way liên quan | Quan hệ | Access |
|---:|---|---|---|---|
| 9840864491 | lift_gate | 640496776 | crossing (node trên tuyến) | unknown |
| 12777639278 | bollard | 1569589277 | crossing (node trên tuyến) | unknown |
| 13430306192 | gate | 733919207 | crossing (node trên tuyến) | unknown |
| 13430306193 | gate | 733919209 | crossing (node trên tuyến) | unknown |
| 14292026833 | lift_gate | 1569001133 | crossing (node trên tuyến) | unknown |
| 14292026834 | lift_gate | 1569001131 | crossing (node trên tuyến) | unknown |
| 14292026835 | lift_gate | 1569001132 | crossing (node trên tuyến) | unknown |
| 14292026836 | lift_gate | 1569001134 | crossing (node trên tuyến) | unknown |
| 14302097252 | gate | 1569958280 | crossing (node trên tuyến) | unknown |
| 14305533006 | gate | 897389759 | crossing (node trên tuyến) | unknown |

## Access fail-closed

Access CSV: `5394` unknown, `0` allowed, `0` prohibited, `0` conditional. Topology không dùng decision để đổi tags hay tạo quyền đi; cạnh sau split kế thừa nguyên trạng dữ liệu nguồn.

## Giới hạn

- T-junction near-miss dùng ngưỡng audit 5 m để đưa vào danh sách review; đây không phải dung sai snap.
- Giao cắt không có node chung và giao cắt khác tầng chỉ được ghi nhận; không tạo node/cạnh nối.
- Đường bị cắt theo boundary chỉ được xử lý trong phạm vi GeoJSON đầu vào.

---

## Phân tích chi tiết 56 node OSM dùng chung khác chữ ký tầng (đầu vào sơ bộ)

> Mục này chỉ đọc dữ liệu PBF `data/processed/osm/hoa-lac-bbox-extract.osm.pbf`, `data/processed/hoa-lac-valid.geojson` và bảng 56 node ở trên; **không tự nối node, không thay đổi tọa độ, không sửa code**. Đây là phân loại phục vụ review thủ công, không phải quyết định tự động thêm cạnh. Lưu ý: mục này được bổ sung thủ công sau khi sinh báo cáo; chạy lại `scripts/build_topology.py --report docs/reports/topology-audit.md` sẽ ghi đè mất mục này. Nhãn `level transition (ứng viên kết nối)` / `ambiguous` trong mục này là **phân loại sơ bộ**; kết luận audit sau review (confirmed / candidate / unresolved) nằm ở mục “Kết luận audit sau review 56 node” bên dưới.

### Phạm vi và tiêu chí phân loại

- **Way liên quan để phân loại:** chỉ các way có tag `highway=*` trong PBF (đúng bộ lọc của `PBFCollector` trong `scripts/build_topology.py`). Các way `area:highway=*` cùng tham chiếu node được liệt kê riêng ở phụ lục vì không phải way định tuyến và bị bỏ qua bởi `PBFCollector`.
- **Vai trò node:** `endpoint` nếu node nằm ở vị trí `0` hoặc `n-1` trong danh sách node của way; `interior` nếu nằm giữa (`1..n-2`).
- **Chữ ký tầng:** chuẩn hóa theo `layer_signature()` (`bridge`, `tunnel`, `layer`); một node trong 56 node luôn có đúng 1 way tầng nâng (`bridge=yes` hoặc `layer=1`) và 1 way tầng 0 (`no/no/0`).
- **Góc nối hình học:** góc giữa hai hướng rời node theo EPSG:32648 (độ); `180°` là hai way thẳng hàng nối tiếp, góc nhỏ là đổi hướng mạnh tại node. Hai way dùng chung đúng một OSM node nên khoảng cách tại node = `0 m`.
- **Phân loại:**
  - `grade-separated crossing` (không nối): way tầng nâng chạy xuyên qua node (node là `interior` của way tầng nâng / giao cắt hình học không có tiếp xúc đầu mút), không có bằng chứng nối tầng.
  - `level transition` (ứng viên kết nối): node là `endpoint` của cả way tầng nâng và way tầng 0; một phía có `bridge=yes` + `layer=1`; cùng `highway=*`; góc nối `>= 150°` (liên tục hình học); không phải `highway=construction`.
  - `ambiguous` (chưa đủ bằng chứng): rơi vào một trong các trường hợp: `layer=1` nhưng thiếu `bridge=yes`/`tunnel=yes`; `highway=construction` (chưa phải đường hiện trạng); hoặc góc nối `< 150°` (hình học đổi hướng mạnh, chưa đủ cơ sở khẳng định là đầu cầu nối tiếp).

### Tổng hợp kết quả phân loại sơ bộ (trước review)

| Phân loại | Số node |
|---|---:|
| grade-separated crossing (không nối) | 0 |
| level transition (ứng viên kết nối) | 45 |
| ambiguous (chưa đủ bằng chứng) | 11 |
| **Tổng** | **56** |

Ghi chú: cả 56 node đều là `endpoint` của cả hai way `highway=*` (không có node nào là `interior` của way tầng nâng), nên **không có node nào trong 56 node thuộc dạng grade-separated crossing** theo định nghĩa trên. Trong 56 node: 50 node gắn với way `bridge=yes, layer=1`; 6 node gắn với way chỉ có `layer=1` (không có `bridge`/`tunnel`); 0 node có `tunnel`. Có đúng **28 way tầng nâng**, mỗi way chỉ gồm 2 endpoint trùng với 56 node này (chiều dài 21.7–49.7 m), tức mỗi way tầng nâng nối hai way tầng 0 tại hai đầu — phù hợp mô hình cầu/đoạn chuyển tầng có hai mố, không phải cầu vượt dài chạy xuyên qua nút giao.

### Bảng phân loại 56 node

Mỗi dòng liệt kê đầy đủ raw tags của hai way `highway=*` (nguyên văn từ PBF), vai trò node trong từng way, góc nối và bằng chứng hình học. Way tầng nâng là way có chữ ký khác `no/no/0`; way còn lại là tầng 0.

| # | Node OSM | Way tầng nâng + raw tags | Way tầng 0 + raw tags | Vai trò node (way nâng / way 0) | Góc nối (hướng rời node) | Tọa độ UTM 48N (m) | Phân loại | Lý do / bằng chứng hình học |
|---:|---|---|---|---|---|---|---|---|
| 1 | 5677458631 | way/1188624820 `{"bridge": "yes", "construction": "residential", "highway": "construction", "layer": "1"}` | way/1188624818 `{"construction": "residential", "highway": "construction", "name": "Tuyến số 04"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/2) | 178.0° | 551568.3, 2322007.7 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=construction, bridge=yes, tunnel=—, layer=1; way 0: highway=construction, bridge=—, tunnel=—, layer=—; góc nối 178.0°; way nâng dài 30.1 m, way 0 dài 145.2 m; Lý do ambiguous: highway=construction (chưa phải đường hiện trạng); name: — / Tuyến số 04 |
| 2 | 11037157026 | way/1188624820 `{"bridge": "yes", "construction": "residential", "highway": "construction", "layer": "1"}` | way/1188624810 `{"construction": "residential", "highway": "construction", "name": "Tuyến số 04"}` | nâng: endpoint (0/1); tầng 0: endpoint (2/2) | 179.8° | 551598.3, 2322005.6 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=construction, bridge=yes, tunnel=—, layer=1; way 0: highway=construction, bridge=—, tunnel=—, layer=—; góc nối 179.8°; way nâng dài 30.1 m, way 0 dài 69.5 m; Lý do ambiguous: highway=construction (chưa phải đường hiện trạng); name: — / Tuyến số 04 |
| 3 | 11953474408 | way/1569620585 `{"highway": "cycleway", "layer": "1", "lit": "yes", "surface": "asphalt"}` | way/1289075477 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (9/9) | 169.0° | 552294.2, 2321468.6 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=—, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 169.0°; way nâng dài 21.7 m, way 0 dài 217.9 m; Lý do ambiguous: layer=1 nhưng thiếu bridge=yes/tunnel=yes |
| 4 | 11953474410 | way/1564583410 `{"highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | way/1564583409 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | nâng: endpoint (0/1); tầng 0: endpoint (6/6) | 179.3° | 552265.3, 2321455.9 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=—, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 179.3°; way nâng dài 24.0 m, way 0 dài 106.0 m; Lý do ambiguous: layer=1 nhưng thiếu bridge=yes/tunnel=yes |
| 5 | 12205071415 | way/1318794050 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | way/1569630629 `{"footway": "sidewalk", "highway": "footway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (7/7); tầng 0: endpoint (0/6) | 142.3° | 552888.3, 2322916.7 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 142.3°; way nâng dài 30.6 m, way 0 dài 110.5 m; Lý do ambiguous: góc nối nhọn 142.3° (<150°), hình học không liên tục; surface lệch: paving_stones / asphalt |
| 6 | 14244741925 | way/1564583408 `{"footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1564583401 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (0/1); tầng 0: endpoint (8/8) | 168.7° | 552296.6, 2321471.0 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=—, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 168.7°; way nâng dài 25.8 m, way 0 dài 201.7 m; Lý do ambiguous: layer=1 nhưng thiếu bridge=yes/tunnel=yes |
| 7 | 14244741926 | way/1564583408 `{"footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1564583407 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/2) | 170.2° | 552272.8, 2321481.0 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=—, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 170.2°; way nâng dài 25.8 m, way 0 dài 61.4 m; Lý do ambiguous: layer=1 nhưng thiếu bridge=yes/tunnel=yes |
| 8 | 14244741928 | way/1564583410 `{"highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | way/1289075478 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/47) | 179.5° | 552287.6, 2321447.0 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=—, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 179.5°; way nâng dài 24.0 m, way 0 dài 1762.3 m; Lý do ambiguous: layer=1 nhưng thiếu bridge=yes/tunnel=yes |
| 9 | 14244741945 | way/1569620585 `{"highway": "cycleway", "layer": "1", "lit": "yes", "surface": "asphalt"}` | way/1564583404 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/1) | 171.5° | 552274.3, 2321477.1 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=—, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 171.5°; way nâng dài 21.7 m, way 0 dài 65.3 m; Lý do ambiguous: layer=1 nhưng thiếu bridge=yes/tunnel=yes |
| 10 | 14251160948 | way/1565093198 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1565093196 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/4) | 88.0° | 553040.5, 2324066.1 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 88.0°; way nâng dài 49.7 m, way 0 dài 375.4 m; Lý do ambiguous: góc nối nhọn 88.0° (<150°), hình học không liên tục |
| 11 | 14305720553 | way/1570543810 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1", "lit": "yes"}` | way/1570543806 `{"footway": "sidewalk", "highway": "footway", "lit": "yes"}` | nâng: endpoint (0/1); tầng 0: endpoint (5/5) | 145.2° | 552547.7, 2321917.0 | ambiguous (chưa đủ bằng chứng) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 145.2°; way nâng dài 22.4 m, way 0 dài 205.8 m; Lý do ambiguous: góc nối nhọn 145.2° (<150°), hình học không liên tục |
| 12 | 5677458649 | way/954126412 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 5", "oneway": "yes", "surface": "asphalt"}` | way/954126413 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 5", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (5/5) | 179.9° | 552568.6, 2322914.7 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 179.9°; way nâng dài 25.4 m, way 0 dài 87.1 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Tuyến Số 5 / Tuyến Số 5 |
| 13 | 8830867589 | way/954126415 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 5", "oneway": "yes", "surface": "asphalt"}` | way/954126414 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 5", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (2/2); tầng 0: endpoint (0/5) | 172.6° | 552562.1, 2322903.6 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 172.6°; way nâng dài 25.3 m, way 0 dài 85.2 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Tuyến Số 5 / Tuyến Số 5 |
| 14 | 8830867590 | way/954126415 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 5", "oneway": "yes", "surface": "asphalt"}` | way/954125540 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 5", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/2); tầng 0: endpoint (30/30) | 175.4° | 552538.8, 2322913.4 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 175.4°; way nâng dài 25.3 m, way 0 dài 1458.3 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Tuyến Số 5 / Tuyến Số 5 |
| 15 | 8830877847 | way/954126412 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 5", "oneway": "yes", "surface": "asphalt"}` | way/954125539 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 5", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/30) | 170.3° | 552546.5, 2322927.2 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 170.3°; way nâng dài 25.4 m, way 0 dài 1415.8 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Tuyến Số 5 / Tuyến Số 5 |
| 16 | 9884962546 | way/1078183538 `{"bridge": "yes", "highway": "residential", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "50", "name": "Cầu Số 10", "surface": "asphalt"}` | way/1325575749 `{"highway": "residential", "lanes": "2", "lit": "yes", "maxspeed": "50", "name": "Tuyến Số 9", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (2/2) | 179.0° | 552549.9, 2321906.1 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=residential, bridge=yes, tunnel=—, layer=1; way 0: highway=residential, bridge=—, tunnel=—, layer=—; góc nối 179.0°; way nâng dài 23.2 m, way 0 dài 58.5 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 10 / Tuyến Số 9 |
| 17 | 9884962547 | way/1078183538 `{"bridge": "yes", "highway": "residential", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "50", "name": "Cầu Số 10", "surface": "asphalt"}` | way/1109241088 `{"highway": "residential", "lanes": "2", "lit": "yes", "maxspeed": "50", "name": "Tuyến Số 9", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (6/6) | 179.0° | 552572.4, 2321911.8 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=residential, bridge=yes, tunnel=—, layer=1; way 0: highway=residential, bridge=—, tunnel=—, layer=—; góc nối 179.0°; way nâng dài 23.2 m, way 0 dài 320.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 10 / Tuyến Số 9 |
| 18 | 10902019846 | way/1173349934 `{"bridge": "yes", "highway": "tertiary", "lanes": "4", "layer": "1", "lit": "yes", "maxspeed": "50", "overtaking": "no", "surface": "asphalt"}` | way/1173349938 `{"highway": "tertiary", "lanes": "4", "lit": "yes", "maxspeed": "50", "overtaking": "no", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/11) | 176.4° | 552291.1, 2321458.0 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 176.4°; way nâng dài 23.0 m, way 0 dài 213.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 19 | 10902019861 | way/1173349930 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Cầu Số 9", "oneway": "yes", "surface": "asphalt"}` | way/595787166 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Đường Số 6", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (5/5) | 177.2° | 552541.4, 2321663.0 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 177.2°; way nâng dài 32.9 m, way 0 dài 130.2 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 9 / Đường Số 6 |
| 20 | 10902019884 | way/1173349934 `{"bridge": "yes", "highway": "tertiary", "lanes": "4", "layer": "1", "lit": "yes", "maxspeed": "50", "overtaking": "no", "surface": "asphalt"}` | way/1117982205 `{"highway": "tertiary", "lanes": "4", "lit": "yes", "maxspeed": "50", "overtaking": "no", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (7/7) | 175.7° | 552270.0, 2321467.1 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 175.7°; way nâng dài 23.0 m, way 0 dài 263.0 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 21 | 10902056408 | way/1173349930 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Cầu Số 9", "oneway": "yes", "surface": "asphalt"}` | way/1325575750 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Đường Số 6", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/1) | 179.0° | 552533.3, 2321694.9 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 179.0°; way nâng dài 32.9 m, way 0 dài 171.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 9 / Đường Số 6 |
| 22 | 10902056412 | way/1173349933 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Cầu Số 9", "oneway": "yes", "surface": "asphalt"}` | way/1173349929 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Đường Số 6", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/2) | 177.1° | 552512.6, 2321643.5 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 177.1°; way nâng dài 31.1 m, way 0 dài 76.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 9 / Đường Số 6 |
| 23 | 10902056414 | way/1173349933 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Cầu Số 9", "oneway": "yes", "surface": "asphalt"}` | way/1325575760 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Đường Số 6", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (1/1) | 177.0° | 552506.0, 2321673.8 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 177.0°; way nâng dài 31.1 m, way 0 dài 195.1 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 9 / Đường Số 6 |
| 24 | 11037157028 | way/1188624814 `{"bridge": "yes", "highway": "tertiary", "lanes": "4", "layer": "1", "maxspeed": "50", "name": "Tuyến Số 1", "overtaking": "no", "surface": "asphalt"}` | way/1569959959 `{"highway": "tertiary", "lanes": "4", "maxspeed": "50", "name": "Tuyến Số 1", "overtaking": "no", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (1/1) | 179.7° | 551825.8, 2322181.6 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 179.7°; way nâng dài 30.8 m, way 0 dài 280.0 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Tuyến Số 1 / Tuyến Số 1 |
| 25 | 11037157042 | way/1188624814 `{"bridge": "yes", "highway": "tertiary", "lanes": "4", "layer": "1", "maxspeed": "50", "name": "Tuyến Số 1", "overtaking": "no", "surface": "asphalt"}` | way/1188624812 `{"highway": "tertiary", "lanes": "4", "maxspeed": "50", "name": "Tuyến Số 1", "overtaking": "no", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/2) | 179.6° | 551833.9, 2322152.0 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 179.6°; way nâng dài 30.8 m, way 0 dài 32.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Tuyến Số 1 / Tuyến Số 1 |
| 26 | 11082971959 | way/1318794022 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Cầu Số 2", "oneway": "yes", "surface": "asphalt"}` | way/1318794021 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 2", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (3/3) | 177.0° | 552855.9, 2322915.9 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 177.0°; way nâng dài 29.5 m, way 0 dài 139.0 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 2 / Tuyến Số 2 |
| 27 | 12205038770 | way/1318794020 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Cầu Số 2", "oneway": "yes", "surface": "asphalt"}` | way/1569620564 `{"highway": "tertiary", "lanes": "3", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 2", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (1/1) | 177.8° | 552873.6, 2322946.9 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 177.8°; way nâng dài 29.4 m, way 0 dài 102.8 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 2 / Tuyến Số 2; lanes lệch: 2 / 3 |
| 28 | 12205038771 | way/1318794020 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Cầu Số 2", "oneway": "yes", "surface": "asphalt"}` | way/1318794019 `{"highway": "tertiary", "lanes": "2", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 2", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/3) | 177.2° | 552847.5, 2322933.6 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 177.2°; way nâng dài 29.4 m, way 0 dài 141.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 2 / Tuyến Số 2 |
| 29 | 12205038772 | way/1318794022 `{"bridge": "yes", "highway": "tertiary", "lanes": "2", "layer": "1", "lit": "yes", "maxspeed": "60", "name": "Cầu Số 2", "oneway": "yes", "surface": "asphalt"}` | way/1569628720 `{"highway": "tertiary", "lanes": "3", "lit": "yes", "maxspeed": "60", "name": "Tuyến Số 2", "oneway": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/2) | 179.8° | 552882.3, 2322929.1 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=tertiary, bridge=yes, tunnel=—, layer=1; way 0: highway=tertiary, bridge=—, tunnel=—, layer=—; góc nối 179.8°; way nâng dài 29.5 m, way 0 dài 63.9 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 2 / Tuyến Số 2; lanes lệch: 2 / 3 |
| 30 | 12205071325 | way/1318794029 `{"bridge": "yes", "highway": "residential", "lanes": "4", "layer": "1", "maxspeed": "50", "name": "Cầu số 2", "surface": "asphalt"}` | way/1569047694 `{"highway": "residential", "lanes": "4", "maxspeed": "50"}` | nâng: endpoint (0/1); tầng 0: endpoint (2/2) | 179.1° | 553083.5, 2324071.8 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=residential, bridge=yes, tunnel=—, layer=1; way 0: highway=residential, bridge=—, tunnel=—, layer=—; góc nối 179.1°; way nâng dài 42.9 m, way 0 dài 115.5 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu số 2 / —; surface lệch: asphalt / — |
| 31 | 12205071326 | way/1318794029 `{"bridge": "yes", "highway": "residential", "lanes": "4", "layer": "1", "maxspeed": "50", "name": "Cầu số 2", "surface": "asphalt"}` | way/1318794030 `{"highway": "residential", "lanes": "4", "maxspeed": "50"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/1) | 180.0° | 553041.8, 2324081.8 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=residential, bridge=yes, tunnel=—, layer=1; way 0: highway=residential, bridge=—, tunnel=—, layer=—; góc nối 180.0°; way nâng dài 42.9 m, way 0 dài 392.5 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu số 2 / —; surface lệch: asphalt / — |
| 32 | 12205071371 | way/1318794052 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | way/1318794051 `{"footway": "sidewalk", "highway": "footway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/7); tầng 0: endpoint (0/18) | 176.0° | 552841.4, 2322946.9 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 176.0°; way nâng dài 29.5 m, way 0 dài 304.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; surface lệch: paving_stones / asphalt |
| 33 | 12205071373 | way/1318794052 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | way/1318794059 `{"footway": "sidewalk", "highway": "footway", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | nâng: endpoint (7/7); tầng 0: endpoint (0/6) | 162.7° | 552867.6, 2322959.7 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 162.7°; way nâng dài 29.5 m, way 0 dài 112.3 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 34 | 12205071417 | way/1318794050 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | way/1318794049 `{"footway": "sidewalk", "highway": "footway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/7); tầng 0: endpoint (10/10) | 167.8° | 552862.2, 2322903.6 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 167.8°; way nâng dài 30.6 m, way 0 dài 198.5 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; surface lệch: paving_stones / asphalt |
| 35 | 12205071442 | way/1318794062 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1318794061 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (8/8) | 178.4° | 552869.8, 2322955.0 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 178.4°; way nâng dài 29.1 m, way 0 dài 118.8 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 36 | 12205071443 | way/1318794062 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1318794063 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/21) | 177.4° | 552843.9, 2322941.9 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 177.4°; way nâng dài 29.1 m, way 0 dài 310.6 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 37 | 14251159187 | way/1565093167 `{"bridge": "yes", "highway": "residential", "lanes": "2", "layer": "1", "maxspeed": "60", "name": "Cầu Số 11 - Tuyến 7", "oneway": "yes", "surface": "asphalt"}` | way/1565093166 `{"highway": "residential", "lanes": "2", "maxspeed": "60", "oneway": "yes", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/1) | 176.3° | 552782.7, 2322505.3 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=residential, bridge=yes, tunnel=—, layer=1; way 0: highway=residential, bridge=—, tunnel=—, layer=—; góc nối 176.3°; way nâng dài 36.9 m, way 0 dài 17.5 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 11 - Tuyến 7 / — |
| 38 | 14251159188 | way/1565093167 `{"bridge": "yes", "highway": "residential", "lanes": "2", "layer": "1", "maxspeed": "60", "name": "Cầu Số 11 - Tuyến 7", "oneway": "yes", "surface": "asphalt"}` | way/1570303148 `{"highway": "residential", "lanes": "2", "maxspeed": "60", "oneway": "yes", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (1/1) | 179.9° | 552818.8, 2322497.4 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=residential, bridge=yes, tunnel=—, layer=1; way 0: highway=residential, bridge=—, tunnel=—, layer=—; góc nối 179.9°; way nâng dài 36.9 m, way 0 dài 145.5 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 11 - Tuyến 7 / — |
| 39 | 14251159189 | way/1565093168 `{"bridge": "yes", "highway": "residential", "lanes": "2", "layer": "1", "maxspeed": "60", "name": "Cầu Số 11 - Tuyến 7", "oneway": "yes", "surface": "asphalt"}` | way/1570303150 `{"highway": "residential", "lanes": "2", "maxspeed": "60", "oneway": "yes", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/1) | 179.7° | 552812.6, 2322466.0 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=residential, bridge=yes, tunnel=—, layer=1; way 0: highway=residential, bridge=—, tunnel=—, layer=—; góc nối 179.7°; way nâng dài 37.9 m, way 0 dài 143.9 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 11 - Tuyến 7 / — |
| 40 | 14251159190 | way/1565093168 `{"bridge": "yes", "highway": "residential", "lanes": "2", "layer": "1", "maxspeed": "60", "name": "Cầu Số 11 - Tuyến 7", "oneway": "yes", "surface": "asphalt"}` | way/1565093169 `{"highway": "residential", "lanes": "2", "maxspeed": "60", "oneway": "yes", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (1/1) | 179.7° | 552775.8, 2322474.9 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=residential, bridge=yes, tunnel=—, layer=1; way 0: highway=residential, bridge=—, tunnel=—, layer=—; góc nối 179.7°; way nâng dài 37.9 m, way 0 dài 18.6 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; name: Cầu Số 11 - Tuyến 7 / — |
| 41 | 14251160758 | way/1565093200 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1565093199 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (2/2) | 165.1° | 553040.3, 2324068.9 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 165.1°; way nâng dài 49.3 m, way 0 dài 374.1 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 42 | 14251160953 | way/1565093198 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1565093197 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (0/1); tầng 0: endpoint (4/4) | 179.2° | 553088.5, 2324053.4 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 179.2°; way nâng dài 49.7 m, way 0 dài 127.3 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 43 | 14251160954 | way/1565093200 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1565093201 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/7) | 180.0° | 553087.9, 2324056.4 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 180.0°; way nâng dài 49.3 m, way 0 dài 130.5 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 44 | 14298767281 | way/1569628665 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1569628663 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (5/5) | 179.0° | 552886.0, 2322921.6 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 179.0°; way nâng dài 29.5 m, way 0 dài 116.9 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 45 | 14298767282 | way/1569628665 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1569628664 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (26/26) | 176.3° | 552859.5, 2322908.6 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 176.3°; way nâng dài 29.5 m, way 0 dài 478.2 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 46 | 14299078016 | way/1570538089 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1569659652 `{"footway": "sidewalk", "highway": "footway", "lit": "yes", "smoothness": "excellent", "surface": "paving_stones"}` | nâng: endpoint (0/1); tầng 0: endpoint (11/11) | 154.3° | 552785.7, 2322519.7 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 154.3°; way nâng dài 36.6 m, way 0 dài 264.1 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; surface lệch: — / paving_stones |
| 47 | 14301481090 | way/1570538095 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1569908844 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (0/1); tầng 0: endpoint (27/27) | 180.0° | 552772.3, 2322459.6 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 180.0°; way nâng dài 37.7 m, way 0 dài 501.8 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 48 | 14305179545 | way/1570538089 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1570248957 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/6) | 179.8° | 552821.5, 2322512.0 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 179.8°; way nâng dài 36.6 m, way 0 dài 170.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 49 | 14305648508 | way/1570308550 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1570281217 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (0/1); tầng 0: endpoint (5/5) | 179.9° | 552551.7, 2321897.0 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 179.9°; way nâng dài 23.9 m, way 0 dài 68.9 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 50 | 14305648510 | way/1570308550 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1570330646 `{"highway": "cycleway", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/12) | 179.4° | 552574.8, 2321903.3 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 179.4°; way nâng dài 23.9 m, way 0 dài 327.8 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 51 | 14305648514 | way/1570543794 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1570543792 `{"highway": "cycleway"}` | nâng: endpoint (0/1); tầng 0: endpoint (1/1) | 167.1° | 552548.2, 2321914.7 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 167.1°; way nâng dài 22.6 m, way 0 dài 4.4 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; surface lệch: asphalt / — |
| 52 | 14305648515 | way/1570543794 `{"bridge": "yes", "highway": "cycleway", "layer": "1", "lit": "yes", "smoothness": "excellent", "surface": "asphalt"}` | way/1570308562 `{"highway": "cycleway"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/1) | 178.4° | 552570.1, 2321920.3 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=cycleway, bridge=yes, tunnel=—, layer=1; way 0: highway=cycleway, bridge=—, tunnel=—, layer=—; góc nối 178.4°; way nâng dài 22.6 m, way 0 dài 202.5 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0; surface lệch: asphalt / — |
| 53 | 14307830860 | way/1570538095 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1570280391 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/5) | 180.0° | 552809.0, 2322451.2 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 180.0°; way nâng dài 37.7 m, way 0 dài 163.2 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 54 | 14307879323 | way/1570543803 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1569585196 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (0/1); tầng 0: endpoint (9/9) | 179.7° | 552552.2, 2321894.8 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 179.7°; way nâng dài 24.1 m, way 0 dài 362.8 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 55 | 14307879325 | way/1570543803 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1"}` | way/1570543801 `{"footway": "sidewalk", "highway": "footway"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/7) | 179.9° | 552575.5, 2321900.8 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 179.9°; way nâng dài 24.1 m, way 0 dài 331.7 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |
| 56 | 14307879327 | way/1570543810 `{"bridge": "yes", "footway": "sidewalk", "highway": "footway", "layer": "1", "lit": "yes"}` | way/1365017480 `{"footway": "sidewalk", "highway": "footway", "lit": "yes"}` | nâng: endpoint (1/1); tầng 0: endpoint (0/3) | 180.0° | 552569.4, 2321922.7 | level transition (ứng viên kết nối) | cùng node OSM (cách 0 m), cả hai đều endpoint; way nâng: highway=footway, bridge=yes, tunnel=—, layer=1; way 0: highway=footway, bridge=—, tunnel=—, layer=—; góc nối 180.0°; way nâng dài 22.4 m, way 0 dài 203.2 m; đủ bằng chứng đầu cầu/đoạn chuyển tầng: way nâng kết thúc đúng tại node nối tiếp way 0 |

### Danh sách cần review thủ công (đầu vào review)

Có **11 node ambiguous** cần kiểm chứng thủ công trước khi quyết định có nối hay không (không tự nối ở bước này):

- **Ưu tiên loại khỏi graph hiện trạng:** `5677458631`, `11037157026` (`highway=construction`; không chỉ chờ nối mà phải kiểm tra bộ lọc construction của pipeline).
- **Ưu tiên kiểm chứng cấu trúc:** 6 node `layer=1` thiếu `bridge/tunnel` (`11953474408`, `11953474410`, `14244741925`, `14244741926`, `14244741928`, `14244741945`).
- **Ưu tiên kiểm chứng hình học:** 3 node góc nối nhọn (`12205071415`, `14251160948`, `14305720553`).

| Node OSM | Way tầng nâng / way tầng 0 | Nhóm vấn đề | Câu hỏi cần kiểm chứng |
|---:|---|---|---|
| 5677458631 | way/1188624820 / way/1188624818 | highway=construction | Đường/cầu còn đang xây dựng; xác nhận không đưa vào đồ thị hiện trạng cho đến khi có bằng chứng hoàn thành. |
| 11037157026 | way/1188624820 / way/1188624810 | highway=construction | Đường/cầu còn đang xây dựng; xác nhận không đưa vào đồ thị hiện trạng cho đến khi có bằng chứng hoàn thành. |
| 11953474408 | way/1569620585 / way/1289075477 | layer=1 thiếu bridge/tunnel | Kiểm tra thực địa/ảnh vệ tinh xem đoạn đường layer=1 có phải cầu/cầu vượt có mố nối xuống mặt đất hay chỉ là nền cao/đường riêng tầng; bổ sung tag bridge/tunnel nếu đủ bằng chứng. |
| 11953474410 | way/1564583410 / way/1564583409 | layer=1 thiếu bridge/tunnel | Kiểm tra thực địa/ảnh vệ tinh xem đoạn đường layer=1 có phải cầu/cầu vượt có mố nối xuống mặt đất hay chỉ là nền cao/đường riêng tầng; bổ sung tag bridge/tunnel nếu đủ bằng chứng. |
| 12205071415 | way/1318794050 / way/1569630629 | góc nối nhọn (142.3°) | Kiểm tra hình học thực tế tại đầu cầu/đoạn nối: có phải đường đi bộ chuyển hướng gắt tại mố cầu hay là hai tuyến khác nhau chỉ trùng node; cần ảnh/khảo sát trước khi nối. |
| 14244741925 | way/1564583408 / way/1564583401 | layer=1 thiếu bridge/tunnel | Kiểm tra thực địa/ảnh vệ tinh xem đoạn đường layer=1 có phải cầu/cầu vượt có mố nối xuống mặt đất hay chỉ là nền cao/đường riêng tầng; bổ sung tag bridge/tunnel nếu đủ bằng chứng. |
| 14244741926 | way/1564583408 / way/1564583407 | layer=1 thiếu bridge/tunnel | Kiểm tra thực địa/ảnh vệ tinh xem đoạn đường layer=1 có phải cầu/cầu vượt có mố nối xuống mặt đất hay chỉ là nền cao/đường riêng tầng; bổ sung tag bridge/tunnel nếu đủ bằng chứng. |
| 14244741928 | way/1564583410 / way/1289075478 | layer=1 thiếu bridge/tunnel | Kiểm tra thực địa/ảnh vệ tinh xem đoạn đường layer=1 có phải cầu/cầu vượt có mố nối xuống mặt đất hay chỉ là nền cao/đường riêng tầng; bổ sung tag bridge/tunnel nếu đủ bằng chứng. |
| 14244741945 | way/1569620585 / way/1564583404 | layer=1 thiếu bridge/tunnel | Kiểm tra thực địa/ảnh vệ tinh xem đoạn đường layer=1 có phải cầu/cầu vượt có mố nối xuống mặt đất hay chỉ là nền cao/đường riêng tầng; bổ sung tag bridge/tunnel nếu đủ bằng chứng. |
| 14251160948 | way/1565093198 / way/1565093196 | góc nối nhọn (88.0°) | Kiểm tra hình học thực tế tại đầu cầu/đoạn nối: có phải đường đi bộ chuyển hướng gắt tại mố cầu hay là hai tuyến khác nhau chỉ trùng node; cần ảnh/khảo sát trước khi nối. |
| 14305720553 | way/1570543810 / way/1570543806 | góc nối nhọn (145.2°) | Kiểm tra hình học thực tế tại đầu cầu/đoạn nối: có phải đường đi bộ chuyển hướng gắt tại mố cầu hay là hai tuyến khác nhau chỉ trùng node; cần ảnh/khảo sát trước khi nối. |

**Theo dõi thêm (không xếp ambiguous nhưng nên xem khi review):**
- `14299078016` (way/1570538089 – way/1569659652, footway): góc nối `154.3°` (lệch `25.7°`), vẫn là level transition nhưng là ca sát ngưỡng hình học.
- `12205038770`, `12205038772` (Cầu Số 2 – Tuyến Số 2): `lanes` way nâng `2` lệch way 0 `3`, cần xác nhận thu hẹp làn tại cầu có chủ đích.
- Các node có `surface` lệch giữa hai way: `12205071325`, `12205071326`, `12205071417`, `12205071415`, `12205071371`, `14299078016`, `14305648515`, `14305648514`; không làm thay đổi phân loại tầng nhưng nên đối chiếu khi làm sạch dữ liệu.

Lưu ý: các node `level_transition` **chưa được nối trong dữ liệu**; `scripts/build_topology.py` vẫn giữ tách theo chữ ký tầng. Nếu muốn nối, cần quyết định riêng ở tầng pipeline (và xử lý giới hạn downstream của `build_graph_from_geojson.py` đã nêu ở trên) sau khi review.

### Kết luận audit sau review 56 node

> Phạm vi: chỉ đọc lại PBF `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` và các way/node liên quan của 56 node; **không sửa code, không đổi tọa độ, không sửa topology output, không tự nối node**. “Confirmed” ở đây là **confirmed ở cấp dữ liệu OSM** (đủ chuỗi bằng chứng độc lập, không còn xung đột dữ liệu), không phải xác nhận khảo sát thực địa và không phải lệnh nối node.

#### Tiêu chí phân biệt confirmed / candidate / unresolved

- **confirmed:** way tầng nâng là đường hiện hành (`highway=*`, không phải `construction`), có `bridge=yes` + `layer=1`; node là endpoint của cả hai way cùng `highway` class; way tầng nâng có cả hai đầu nối hai way tầng 0 (là cầu/đoạn chuyển tầng nối tiếp, không phải cầu chạy xuyên qua node); hình học và hướng một chiều tương thích; không có xung đột thuộc tính chính (ví dụ `lanes`); có ít nhất một bằng chứng độc lập ngoài `bridge/layer` và góc nối: cặp polygon `area:highway` tầng 1/tầng 0 **hoặc** quan hệ tuyến đường chứa liên tiếp way nâng và way tầng 0.
- **candidate:** có dấu hiệu là điểm chuyển tầng (endpoint chung, cùng class, hình học tương đối liên tục) nhưng thiếu ít nhất một mắt bằng chứng: thiếu `bridge/tunnel`, lệch `lanes`, góc sát ngưỡng, đoạn tiếp cận quá ngắn, hoặc không có footprint/tuyến đường độc lập để đối chứng.
- **unresolved:** chưa đủ cơ sở hoặc không thuộc mạng hiện trạng; phải giữ tách và kiểm tra thủ công trước mọi quyết định.

#### Tổng hợp kết quả cuối

| Nhóm đầu vào | confirmed | candidate | unresolved | Tổng |
|---|---:|---:|---:|---:|
| 45 node level-transition candidates | 35 | 10 | 0 | 45 |
| 11 ambiguous — `highway=construction` | 0 | 0 | 2 | 2 |
| 11 ambiguous — `layer=1` thiếu `bridge/tunnel` | 0 | 6 | 0 | 6 |
| 11 ambiguous — góc nối `< 150°` | 0 | 3 | 0 | 3 |
| **Tổng** | **35** | **19** | **2** | **56** |

#### Bằng chứng đa nguồn đã đối chiếu

- **Cấu trúc PBF:** cả 56 node đều được tham chiếu bởi đúng hai way `highway=*`; cả hai đều là endpoint (không node nào là interior của way tầng nâng). Có 28 way tầng nâng, mỗi way có đúng hai endpoint nằm trong 56 node; không có cầu nào chỉ chạm node ở giữa.
- **Footprint `area:highway`:** 40 node có cặp polygon `area:highway` tầng 1 + tầng 0 cùng class; 4 node chỉ có polygon tầng 0 (`5677458649`, `8830867589`, `14305720553`, `14307879327`); 12 node không có polygon `area:highway` nào. Đây là bằng chứng hình học độc lập, không dùng riêng `layer`.
- **Quan hệ tuyến đường:** 6 node có cả way nâng và way tầng 0 nằm liên tiếp trong quan hệ xe buýt 71 (`18179668`/`18179669`): `5677458649`, `8830867589`, `8830867590`, `8830877847`, `9884962546`, `9884962547`. Thứ tự member xác nhận đi thẳng qua cầu/đoạn chuyển tầng.
- **Hướng một chiều:** 16 node có cả hai way `oneway=yes`; cả 16 đều có chiều vào/ra tại node tương thích (một way đi vào, một way đi ra), không có xung đột hướng. 40 node còn lại là hai chiều/không gắn `oneway`.
- **Cảnh báo thuộc tính:** lệch `lanes` 2/3 tại `12205038770`, `12205038772`; lệch `surface` tại `12205071415`, `12205071371`, `12205071417`, `14299078016`, `14305648514`, `14305648515` và một số node thiếu tag ở một phía; đoạn tầng 0 của `14305648514` chỉ dài 4.4 m (nhưng còn nối tiếp way `1570280303` tại node `14305421329`).

#### 35 node confirmed (cấp dữ liệu OSM)

- **31 node có cặp polygon `area:highway` tầng 1 + tầng 0:** `9884962546`, `9884962547`, `10902019846`, `10902019861`, `10902019884`, `10902056408`, `10902056412`, `10902056414`, `11037157028`, `11037157042`, `11082971959`, `12205038771`, `12205071371`, `12205071373`, `12205071417`, `12205071442`, `12205071443`, `14251159187`, `14251159188`, `14251159189`, `14251159190`, `14298767281`, `14298767282`, `14301481090`, `14305179545`, `14305648508`, `14305648510`, `14305648515`, `14307830860`, `14307879323`, `14307879325`.
- **4 node không có cặp polygon tầng 1 nhưng được quan hệ xe buýt 71 xác nhận liên tiếp:** `5677458649`, `8830867589`, `8830867590`, `8830877847` (thêm cùng tên `Tuyến Số 5` và hướng một chiều tương thích).
- Tất cả 35 node: way nâng hiện hành có `bridge=yes` + `layer=1`, cùng class với way tầng 0, không phải `construction`, góc nối theo báo cáo từ `162.6°` trở lên; không node nào có xung đột hướng. **Bằng chứng còn thiếu chung:** chưa có ảnh vệ tinh/khảo sát thực địa/changeset discussion để xác nhận ngoài OSM; 4 node chỉ dựa vào quan hệ tuyến đường, không có footprint tầng 1.

#### 19 node candidate và 2 node unresolved — cần kiểm tra thủ công

| Node OSM | Nhóm ban đầu | Kết luận | Bằng chứng ủng hộ (ngoài bridge/layer và góc nối) | Bằng chứng còn thiếu / cần kiểm tra thủ công |
|---:|---|---|---|---|
| 5677458631 | construction | **unresolved** | Cùng node với `way/1188624820` và `way/1188624818`, cả hai đều `highway=construction` + `construction=residential` | Không phải đường hiện trạng; loại khỏi graph hiện trạng đến khi có bằng chứng hoàn thành/OSM cập nhật |
| 11037157026 | construction | **unresolved** | Cùng node với `way/1188624820` và `way/1188624810`, cả hai đều `highway=construction` + `construction=residential` | Không phải đường hiện trạng; loại khỏi graph hiện trạng đến khi có bằng chứng hoàn thành/OSM cập nhật |
| 11953474408 | layer=1 thiếu bridge/tunnel | **candidate** | endpoint cycleway cùng class; cặp polygon tầng 1/tầng 0; cùng bridge way `1569620585` với `14244741945` | Thiếu `bridge=yes`/`tunnel=yes`; cần ảnh/khảo sát xác nhận là cầu/ramp, không phải gán `layer` nhầm |
| 11953474410 | layer=1 thiếu bridge/tunnel | **candidate** | endpoint cycleway cùng class; cặp polygon tầng 1/tầng 0; cùng bridge way `1564583410` với `14244741928` | Thiếu `bridge=yes`/`tunnel=yes`; cần xác nhận cấu trúc nâng tầng |
| 14244741925 | layer=1 thiếu bridge/tunnel | **candidate** | endpoint footway cùng class; cùng bridge way `1564583408` với `14244741926`; hình học liên tục | Thiếu `bridge/tunnel` **và** không có polygon `area:highway`; ưu tiên kiểm tra thực địa |
| 14244741926 | layer=1 thiếu bridge/tunnel | **candidate** | endpoint footway cùng class; cùng bridge way `1564583408` với `14244741925`; hình học liên tục | Thiếu `bridge/tunnel` **và** không có polygon `area:highway`; ưu tiên kiểm tra thực địa |
| 14244741928 | layer=1 thiếu bridge/tunnel | **candidate** | endpoint cycleway cùng class; cặp polygon tầng 1/tầng 0; nối vào tuyến cycleway dài 1762 m | Thiếu `bridge=yes`/`tunnel=yes`; cần xác nhận cấu trúc nâng tầng |
| 14244741945 | layer=1 thiếu bridge/tunnel | **candidate** | endpoint cycleway cùng class; cặp polygon tầng 1/tầng 0; cùng bridge way `1569620585` với `11953474408` | Thiếu `bridge=yes`/`tunnel=yes`; cần xác nhận cấu trúc nâng tầng |
| 12205071415 | góc nối nhọn | **candidate** | endpoint footway; cặp polygon tầng 1/tầng 0; cùng bridge way `1318794050` có đầu kia `12205071417` đã confirmed | Góc nối 142.3°; lệch `surface` paving_stones/asphalt; cần kiểm tra đoạn gấp tại mố và mặt đường |
| 14251160948 | góc nối nhọn | **candidate** | endpoint footway cùng class; cùng bridge way `1565093198` với `14251160953` | Góc nối 88.0°; không có polygon `area:highway`; ưu tiên kiểm tra xem là mố cầu gấp khúc hay hai tuyến chỉ trùng node |
| 14305720553 | góc nối nhọn | **candidate** | endpoint footway cùng class; cùng bridge way `1570543810` với `14307879327`; có polygon ground-only | Góc nối 145.2°; không có polygon tầng 1; cần kiểm tra đoạn gấp tại mố và footprint cầu |
| 12205038770 | level_transition | **candidate** | endpoint tertiary; `bridge=yes` + `layer=1`; cặp polygon tầng 1/tầng 0; `oneway` tương thích; tên Cầu Số 2/Tuyến Số 2 | `lanes` 2 ở cầu lệch 3 ở way tầng 0; cần xác nhận thu hẹp làn có chủ đích |
| 12205038772 | level_transition | **candidate** | endpoint tertiary; `bridge=yes` + `layer=1`; cặp polygon tầng 1/tầng 0; `oneway` tương thích; tên Cầu Số 2/Tuyến Số 2 | `lanes` 2 ở cầu lệch 3 ở way tầng 0; cần xác nhận thu hẹp làn có chủ đích |
| 14299078016 | level_transition | **candidate** | endpoint footway; cặp polygon tầng 1/tầng 0; cùng bridge way `1570538089` có đầu kia `14305179545` confirmed | Góc nối 154.3° sát ngưỡng; way nâng thiếu `surface/smoothness/lit` so với way tầng 0; cần kiểm tra đoạn gấp và tag |
| 14305648514 | level_transition | **candidate** | endpoint cycleway; cặp polygon tầng 1/tầng 0; cùng bridge way `1570543794` với `14305648515`; way tầng 0 còn nối tiếp `1570280303` | Way tầng 0 chỉ dài 4.4 m và thiếu `surface/smoothness/lit`; cần kiểm tra đoạn nối ngắn/stub |
| 12205071325 | level_transition | **candidate** | endpoint residential; `bridge=yes` + `layer=1`; cùng `lanes=4`, `maxspeed=50`; hình học thẳng | Không có polygon `area:highway`; way tầng 0 thiếu `name/surface`; cần đối chứng imagery/footprint |
| 12205071326 | level_transition | **candidate** | endpoint residential; `bridge=yes` + `layer=1`; cùng `lanes=4`, `maxspeed=50`; hình học thẳng | Không có polygon `area:highway`; way tầng 0 thiếu `name/surface`; cần đối chứng imagery/footprint |
| 14251160758 | level_transition | **candidate** | endpoint cycleway; `bridge=yes` + `layer=1`; tag cycleway khớp hoàn toàn; cùng bridge way `1565093200` với `14251160954` | Không có polygon `area:highway`/tên/tuyến đường; cần xác nhận footprint cấu trúc |
| 14251160953 | level_transition | **candidate** | endpoint footway; `bridge=yes` + `layer=1`; cùng bridge way `1565093198`; đầu kia `14251160948` cũng là candidate | Không có polygon `area:highway`; đầu kia góc 88°; cần kiểm tra cấu trúc và mố cầu |
| 14251160954 | level_transition | **candidate** | endpoint cycleway; `bridge=yes` + `layer=1`; tag cycleway khớp hoàn toàn; cùng bridge way `1565093200` với `14251160758` | Không có polygon `area:highway`/tên/tuyến đường; cần xác nhận footprint cấu trúc |
| 14307879327 | level_transition | **candidate** | endpoint footway; `bridge=yes` + `layer=1`; cùng tag footway; cùng bridge way `1570543810` với `14305720553` | Không có polygon `area:highway` tầng 1 (chỉ có 2 polygon tầng 0); đầu kia góc 145.2°; cần kiểm tra footprint/mố cầu |

#### Ưu tiên kiểm tra thủ công và giới hạn còn lại

- **Ưu tiên 1 — loại khỏi mạng hiện trạng:** `5677458631`, `11037157026` (`highway=construction`; unresolved, không chờ nối).
- **Ưu tiên 2 — xác minh cấu trúc:** 6 node `layer=1` thiếu `bridge/tunnel`; đặc biệt `14244741925`, `14244741926` không có cả footprint.
- **Ưu tiên 3 — xác minh hình học/mố cầu:** `14251160948` (88.0°), `12205071415` (142.3°), `14305720553` (145.2°) và `14299078016` (154.3° sát ngưỡng).
- **Ưu tiên 4 — đối chiếu thuộc tính/footprint:** lệch `lanes` tại `12205038770`, `12205038772`; stub 4.4 m tại `14305648514`; 5 node không có footprint tầng 1 (`12205071325`, `12205071326`, `14251160758`, `14251160953`, `14251160954`) và `14307879327` chỉ có footprint tầng 0.
- **Bằng chứng còn thiếu cho toàn bộ 56 node:** không có khảo sát thực địa, ảnh vệ tinh độc lập, dữ liệu hoàn công/độ cao hoặc thảo luận changeset trong repo; các tag cầu và polygon `area:highway` đều là dữ liệu OSM, có thể cùng sai. Vì vậy 35 node confirmed mới chỉ đủ cơ sở ở tầng dữ liệu để review tiếp, chưa thay thế xác minh thực địa.
- **Không thay đổi topology:** cả 56 node vẫn đang được giữ tách theo chữ ký tầng; nếu muốn nối phải có quyết định riêng ở tầng pipeline sau review, đồng thời xử lý giới hạn ghép node theo tọa độ của `build_graph_from_geojson.py` đã nêu ở trên.

### Phụ lục: way `area:highway=*` cùng tham chiếu node (không routable)

Có **44 node** cùng tham chiếu **86 way `area:highway`** (không có key `highway`, nên `PBFCollector` bỏ qua). Các way này không được dùng để phân loại tầng ở bảng trên; liệt kê để đủ danh sách OSM way liên quan.

| Node OSM | Way `area:highway` + raw tags |
|---:|---|
| 5677458649 | way/1570280107 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}` |
| 8830867589 | way/1570280106 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}` |
| 9884962546 | way/1582893579 `{"area:highway": "residential", "lit": "yes", "surface": "asphalt"}`; way/1582893581 `{"area:highway": "residential", "layer": "1", "lit": "yes", "surface": "asphalt"}` |
| 9884962547 | way/1570322052 `{"area:highway": "residential", "lit": "yes", "surface": "asphalt"}`; way/1582893581 `{"area:highway": "residential", "layer": "1", "lit": "yes", "surface": "asphalt"}` |
| 10902019846 | way/1582894033 `{"area:highway": "tertiary", "layer": "1", "lit": "yes", "surface": "asphalt"}`; way/1582894091 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}` |
| 10902019861 | way/1582894161 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}`; way/1582894162 `{"area:highway": "tertiary", "layer": "1", "lit": "yes", "surface": "asphalt"}` |
| 10902019884 | way/1582893987 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}`; way/1582894033 `{"area:highway": "tertiary", "layer": "1", "lit": "yes", "surface": "asphalt"}` |
| 10902056408 | way/1582894149 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}`; way/1582894162 `{"area:highway": "tertiary", "layer": "1", "lit": "yes", "surface": "asphalt"}` |
| 10902056412 | way/1582894171 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}`; way/1582894172 `{"area:highway": "tertiary", "layer": "1", "lit": "yes", "surface": "asphalt"}` |
| 10902056414 | way/1582894148 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}`; way/1582894172 `{"area:highway": "tertiary", "layer": "1", "lit": "yes", "surface": "asphalt"}` |
| 11037157028 | way/1582894022 `{"area:highway": "residential", "overtaking": "no", "surface": "asphalt"}`; way/1582894023 `{"area:highway": "residential", "layer": "1", "overtaking": "no", "surface": "asphalt"}` |
| 11037157042 | way/1569621076 `{"area:highway": "residential", "overtaking": "no", "surface": "asphalt"}`; way/1582894023 `{"area:highway": "residential", "layer": "1", "overtaking": "no", "surface": "asphalt"}` |
| 11082971959 | way/1570259124 `{"area:highway": "tertiary", "layer": "1", "lit": "yes"}`; way/1582893648 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}` |
| 11953474408 | way/1582893603 `{"area:highway": "cycleway", "layer": "1", "surface": "asphalt"}`; way/1582894142 `{"area:highway": "cycleway", "lit": "yes", "surface": "asphalt"}` |
| 11953474410 | way/1582893604 `{"area:highway": "cycleway", "layer": "1"}`; way/1582894117 `{"area:highway": "cycleway", "lit": "yes", "surface": "paving_stones"}` |
| 12205038770 | way/1570259123 `{"area:highway": "tertiary", "layer": "1", "lit": "yes"}`; way/1582893995 `{"area:highway": "tertiary", "surface": "asphalt"}` |
| 12205038771 | way/1570259123 `{"area:highway": "tertiary", "layer": "1", "lit": "yes"}`; way/1582893649 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}` |
| 12205038772 | way/1570259124 `{"area:highway": "tertiary", "layer": "1", "lit": "yes"}`; way/1582893996 `{"area:highway": "tertiary", "surface": "asphalt"}` |
| 12205071371 | way/1570259090 `{"area:highway": "footway", "layer": "1"}`; way/1582893658 `{"area:highway": "footway"}` |
| 12205071373 | way/1569628641 `{"area:highway": "footway", "surface": "paving_stones"}`; way/1570259090 `{"area:highway": "footway", "layer": "1"}` |
| 12205071415 | way/1569628635 `{"area:highway": "footway"}`; way/1570245054 `{"area:highway": "footway", "layer": "1"}` |
| 12205071417 | way/1570245054 `{"area:highway": "footway", "layer": "1"}`; way/1582893706 `{"area:highway": "footway"}` |
| 12205071442 | way/1582893483 `{"area:highway": "cycleway", "surface": "asphalt"}`; way/1582893651 `{"area:highway": "cycleway", "layer": "1"}` |
| 12205071443 | way/1570259120 `{"area:highway": "cycleway", "surface": "asphalt"}`; way/1582893651 `{"area:highway": "cycleway", "layer": "1"}` |
| 14244741928 | way/1582893604 `{"area:highway": "cycleway", "layer": "1"}`; way/1582894118 `{"area:highway": "cycleway", "lit": "yes", "surface": "paving_stones"}` |
| 14244741945 | way/1582893603 `{"area:highway": "cycleway", "layer": "1", "surface": "asphalt"}`; way/1582894143 `{"area:highway": "cycleway", "lit": "yes", "surface": "asphalt"}` |
| 14251159187 | way/1582893618 `{"area:highway": "residential", "layer": "1", "surface": "asphalt"}`; way/1582893886 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}` |
| 14251159188 | way/1582893618 `{"area:highway": "residential", "layer": "1", "surface": "asphalt"}`; way/1582893621 `{"area:highway": "residential", "surface": "asphalt"}` |
| 14251159189 | way/1582893619 `{"area:highway": "residential", "layer": "1", "surface": "asphalt"}`; way/1582893620 `{"area:highway": "residential", "surface": "asphalt"}` |
| 14251159190 | way/1582893619 `{"area:highway": "residential", "layer": "1", "surface": "asphalt"}`; way/1582893886 `{"area:highway": "tertiary", "lit": "yes", "surface": "asphalt"}` |
| 14298767281 | way/1582893482 `{"area:highway": "cycleway", "surface": "asphalt"}`; way/1582893650 `{"area:highway": "cycleway", "layer": "1"}` |
| 14298767282 | way/1582893650 `{"area:highway": "cycleway", "layer": "1"}`; way/1582893701 `{"area:highway": "cycleway", "surface": "asphalt"}` |
| 14299078016 | way/1570538087 `{"area:highway": "footway", "layer": "1"}`; way/1582893706 `{"area:highway": "footway"}` |
| 14301481090 | way/1569908851 `{"area:highway": "footway"}`; way/1570538093 `{"area:highway": "footway", "layer": "1", "surface": "paving_stones"}` |
| 14305179545 | way/1570248952 `{"area:highway": "footway", "surface": "paving_stones"}`; way/1570538087 `{"area:highway": "footway", "layer": "1"}` |
| 14305648508 | way/1582893582 `{"area:highway": "cycleway", "layer": "1", "lit": "yes", "surface": "asphalt"}`; way/1582893608 `{"area:highway": "cycleway", "lit": "yes", "surface": "asphalt"}` |
| 14305648510 | way/1582893563 `{"area:highway": "cycleway", "lit": "yes", "surface": "asphalt"}`; way/1582893582 `{"area:highway": "cycleway", "layer": "1", "lit": "yes", "surface": "asphalt"}` |
| 14305648514 | way/1582893580 `{"area:highway": "cycleway", "layer": "1", "lit": "yes", "surface": "asphalt"}`; way/1582893624 `{"area:highway": "cycleway"}` |
| 14305648515 | way/1582893580 `{"area:highway": "cycleway", "layer": "1", "lit": "yes", "surface": "asphalt"}`; way/1582893623 `{"area:highway": "cycleway"}` |
| 14305720553 | way/1570543805 `{"area:highway": "footway"}`; way/1582893511 `{"area:highway": "yes"}` |
| 14307830860 | way/1570280385 `{"area:highway": "footway"}`; way/1570538093 `{"area:highway": "footway", "layer": "1", "surface": "paving_stones"}` |
| 14307879323 | way/1569585195 `{"area:highway": "footway"}`; way/1570543799 `{"area:highway": "footway", "layer": "1"}` |
| 14307879325 | way/1570308523 `{"area:highway": "footway"}`; way/1570543799 `{"area:highway": "footway", "layer": "1"}` |
| 14307879327 | way/1570308532 `{"area:highway": "footway"}`; way/1582893511 `{"area:highway": "yes"}` |

