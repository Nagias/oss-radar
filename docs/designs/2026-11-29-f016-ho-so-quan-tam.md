# Thiết kế: Hồ sơ quan tâm — tự chọn mảng cần quét và cần xem (F-016)

Trạng thái: **chủ dự án đã duyệt 2026-11-29**, kể cả 5 đề xuất ở mục 3. Làm theo thứ tự gói A → B → C → D. Bản này đã được
một trợ lý độc lập rà (10 điểm, mọi số liệu đếm trên CSDL thật 46.335 repo); cách xử lý từng điểm nằm ngay trong các
mục dưới và tóm tắt ở mục 7.

## 1. Bối cảnh — vì sao làm

Chủ dự án hỏi (2026-11-28): mục quan tâm hiện cố định ở 6 nhóm "Dành cho ai" (Lập trình viên, Marketer, Kinh doanh &
doanh nghiệp một người, Nhà sáng tạo nội dung, Làm game, Nghiên cứu & dữ liệu) và 15 nhóm "Làm được gì". Muốn:

1. Bỏ mảng mình không cần (ví dụ người chỉ làm marketing thì bỏ lập trình) và quét sâu hơn mảng mình cần.
2. Thêm mảng riêng của mình mà bộ nhóm có sẵn chưa có.
3. Cho người khác dùng tool với mục quan tâm khác mình.

Hiện trạng (đo 2026-11-29):

| Phần | Đang nằm ở đâu | Đổi bằng cách nào |
|---|---|---|
| Tìm gì trên GitHub | 26 truy vấn theo dõi (`WatchQuery`), mỗi truy vấn có nhãn "Mảng" là chữ tự do | Trang `/rising/watch/`: thêm, sửa, tắt được rồi |
| Dán nhãn gì | `categories.toml` (6 + 15 nhóm, cũng là nội dung gửi AI) và `keywords.toml` (từ khoá của luật) | Sửa file tay, khởi động lại app |
| Ai dán nhãn | 40.138 repo do AI, 4.976 repo do luật (gói 1b), còn lại chưa có nhãn | Luật không bao giờ đụng repo có nhãn AI |
| Lọc theo nhóm | Ô "Dành cho ai" / "Làm được gì" ở trang Khám phá và trang chi tiết lượt rising | Không đổi được |

Vướng mắc chính: truy vấn theo dõi và nhóm nhãn **không gắn với nhau**. Cả 26 truy vấn không có truy vấn nào thuộc
nhóm "Lập trình viên", nên tắt nhóm này **không** bớt được lượt quét nào — chỉ đổi được phần hiển thị.

Thước đo thành công: **tìm đúng** (chỉ thấy mảng mình cần) và **tìm đủ** (mảng mình cần được quét sâu hơn).

## 2. Đề xuất

### 2.1 Một "Hồ sơ quan tâm" cho mỗi bản cài

- Mỗi người chạy một bản trên máy mình với token GitHub riêng (như hiện nay). **Không** làm tài khoản nhiều người
  dùng chung một bản: việc đó cần đăng nhập, phân quyền, mở app ra mạng (phải trả nợ D-001), tốn nhiều lần công hơn.
- Thư mục tính năng mới `features/interests/` sở hữu mọi bảng của hồ sơ. Tính năng khác chỉ gọi
  `interests/services.py` (nguyên tắc 5). Ghi QĐ mới trong `docs/ARCHITECTURE.md` cho quan hệ chéo giữa
  `interests` và `rising.WatchQuery` (mục 2.4).

### 2.2 Bộ nhóm gửi AI giữ nguyên, hồ sơ là một lớp riêng

- `categories.toml` và `load_taxonomy()` **không đổi**: vẫn chỉ đọc file, vẫn là thứ gửi AI và thứ bước kiểm lúc mở
  app đọc. Nhóm riêng **không bao giờ** gửi cho AI và không làm `version` đổi — nếu không, `classify --reclassify` sẽ
  coi 40.138 nhãn AI là cũ (khoảng 810 lượt gọi AI).
- Hàm mới `interests.services.profile()` đọc hồ sơ **một câu truy vấn mỗi lần mở trang** (không dùng bộ nhớ đệm cả tiến
  trình như `load_taxonomy`, để luồng nền thấy ngay thay đổi). Trang Khám phá đã có test trần số câu truy vấn (12, 30,
  40 câu): hồ sơ phải nằm trong trần đó, có test riêng.

### 2.3 Trang "Mục quan tâm" (`/interests/`): bật / tắt nhóm

- Mỗi nhóm là một dòng có công tắc **Bật / Tắt**, kèm số repo đang có nhãn đó và số truy vấn theo dõi gắn với nó.
  Nhóm "Khác" (`khac`) không tắt được (bắt buộc có, chỉ AI gắn, 895 repo).
- **Tắt một nhóm thì ẩn gì — xét theo từng lớp:** repo bị ẩn mặc định khi, **trong lớp của nhóm đó**, mọi nhãn của nó
  đều thuộc nhóm đã tắt. Repo không có nhãn nào ở lớp đó thì luôn hiện.
  - Số đo để chủ dự án cân nhắc: tắt "Lập trình viên" theo cách này **ẩn 25.940 repo (56% kho)**. Nếu xét gộp cả hai
    lớp thì ẩn 0 repo (repo nào đã phân loại cũng có nhãn "Làm được gì"), tức là tắt mà như không.
  - Có nút "Hiện cả repo của nhóm đã tắt" (như cách ẩn repo nghi star giả). Tham số này thêm **sau `window`** trong
    chuỗi bộ lọc và chỉ ghi khi bật, để góc nhìn đã lưu giữ nguyên chuỗi.
- **Góc nhìn đã lưu chứa nhóm đã tắt:** form vẫn giữ mọi mã nhóm (kể cả nhóm đang tắt) trong danh sách hợp lệ, chỉ ẩn
  ô tick ở trang. Nếu bỏ mã khỏi form, Django báo lỗi cả ô và góc nhìn `developer + marketer` sẽ mất luôn `marketer`,
  rồi trang mời bấm "Cập nhật" và góc nhìn bị cắt vĩnh viễn.
- Áp cho cả trang Khám phá và bộ lọc nhóm ở trang chi tiết lượt rising.
- **Không xoá dữ liệu:** bật lại là thấy lại ngay.

### 2.4 Gắn truy vấn theo dõi với nhóm

- Quan hệ nhiều - nhiều giữa truy vấn và nhóm, ở cả hai lớp. Truy vấn **không gắn nhóm nào** thì luôn chạy.
- **Không ghi vào `WatchQuery.enabled`** (đó là công tắc của người dùng; ghi đè thì lúc bật lại không biết truy vấn
  nào người dùng đã tự tắt). Lượt hằng ngày tính "có chạy không" ngay lúc chạy: truy vấn đang bật **và** (không gắn
  nhóm nào **hoặc** có ít nhất một nhóm đang bật). Trang `/rising/watch/` hiện lý do "đang nghỉ vì nhóm X tắt".
- Bảng gắn sẵn 26 truy vấn hiện có — **chủ dự án duyệt bảng này** (đề xuất của Claude):

| Nhãn "Mảng" hiện tại | Số truy vấn | Gắn với nhóm |
|---|---|---|
| AI Agent | 4 | `agent` |
| Vibe code | 2 | `devtools`, `developer` |
| Video AI | 3 | `video`, `creator` |
| Ảnh AI | 2 | `image`, `creator` |
| Marketing | 3 | `marketer` |
| Doanh nghiệp một người | 2 | `business` |
| Trung Quốc · AI Agent | 5 | `agent` |
| Trung Quốc · Video AI | 2 | `video`, `creator` |
| Trung Quốc · Marketing | 2 | `marketer`, `social` |
| Trung Quốc · Công cụ làm việc | 1 | `productivity` |

### 2.5 Quét sâu hơn một nhóm

- Nút "Tăng mức quét" nâng mỗi truy vấn của nhóm lên **bậc kế tiếp** của thang có sẵn (1 → 50 → 300 → 1.000 lượt gọi):
  10 truy vấn tiếng Trung đang ở 50 thì lên 300; 16 truy vấn còn lại đang ở 300 thì lên 1.000.
- Mức quét chỉ là **trần**: truy vấn có ít kết quả thì nâng mức cũng không tốn thêm và không quét sâu hơn.
- Ước tính hiện trước khi lưu, ghi rõ là **tối đa**: tổng mức quét của các truy vấn sẽ chạy, cộng ngân sách cố định
  (xác minh 300, trending 300, hồ sơ chủ repo), nhân khoảng 2,1 giây mỗi lượt gọi. Không dùng `daily_estimate` (hàm đó
  chỉ đọc lượt đã chạy, không tính được thay đổi chưa lưu).
- Ngân sách xác minh vẫn cố định 300 lượt mỗi ngày: tắt nhóm **không** dồn thêm hạn mức xác minh cho nhóm còn bật.

### 2.6 Thêm nhóm riêng (chỉ lớp "Làm được gì" ở đợt này)

- Chỉ cho thêm ở lớp "Làm được gì": luật cần ít nhất 3 điểm cho lớp "Dành cho ai" (một từ mạnh chỉ được 2), nên nhóm
  riêng ở lớp đó gần như không bao giờ được gắn nếu không có thêm ngưỡng và bảng suy riêng.
- Form: tên nhóm, từ khoá mạnh, từ khoá yếu, truy vấn theo dõi (gợi ý `topic:<từ khoá mạnh>`). Mã nhóm **tự sinh**
  dạng `u_<số>` (cố định, không suy từ tên tiếng Việt hay chữ Hán); tên không được trùng tên nhóm gốc ở cả hai lớp.
- **Nhãn của nhóm riêng có nguồn riêng, cộng thêm, chạy trên mọi repo** (kể cả 40.138 repo có nhãn AI):
  - mỗi `RepoLabel` có cột nguồn; nhãn nhóm riêng có nguồn "nhóm riêng";
  - khi AI hoặc luật gốc gắn lại nhãn, chỉ xoá nhãn **không phải** nhóm riêng (hiện `_save` xoá hết nhãn của repo);
  - một lượt "gắn nhóm riêng" tách khỏi `apply_rule_labels`, không bị giới hạn 3 nhóm "Làm được gì" của luật gốc
    (nhóm thêm cuối thường thua khi bằng điểm), xét lại khi dấu băm bộ từ khoá nhóm riêng đổi.
- **Xem trước** "nhóm này sẽ gắn cho N repo, ví dụ …" chạy đúng hàm gắn thật, trên tối đa vài nghìn repo mẫu để trang
  không treo (cả kho mất khoảng 12 giây).
- Lưu xong **không chạy ngay** trong lúc bấm (việc nền chỉ có một luồng, lượt hằng ngày giữ luồng hàng chục phút): chỉ
  đánh dấu "cần gắn lại nhóm riêng"; bộ nhịp 5 phút hoặc bước phân loại của lượt hằng ngày nhặt việc này; trang hiện
  "đang chờ gắn nhãn".
- **Xoá nhóm riêng** thì xoá mọi `RepoLabel` của mã đó trong cùng một transaction (không để nhãn mồ côi làm sai số
  đếm). Đổi tên chỉ đổi tên hiển thị.

### 2.7 Hồ sơ mẫu, xuất / nhập (đợt 2)

- Lần đầu mở app (kho trống): chọn một hồ sơ mẫu — "Đủ cả", "Chỉ marketing", "Sáng tạo nội dung", "Lập trình và AI
  Agent", "Doanh nghiệp một người"; chọn xong vẫn sửa được.
- File nhập là dữ liệu không tin cậy: đi qua Django Form, kiểm từng truy vấn và mức quét; trước khi bật các truy vấn
  nhập vào thì hiện ước tính lượt gọi (mục 2.5).

## 3. Điểm chủ dự án cần quyết

| # | Câu hỏi | Đề xuất của Claude | Vì sao |
|---|---|---|---|
| 1 | Tắt "Lập trình viên" ẩn 56% kho có chấp nhận được không | Chấp nhận, kèm nút hiện lại và số "đã ẩn N repo" | Đúng ý "bỏ lập trình đi"; không mất dữ liệu |
| 2 | Bảng gắn 26 truy vấn với nhóm (mục 2.4) | Duyệt như bảng | Tắt nhóm mới bớt được lượt quét |
| 3 | Nhóm riêng chỉ ở lớp "Làm được gì" đợt này | Đồng ý | Lớp "Dành cho ai" cần thêm ngưỡng riêng |
| 4 | Điểm "mảng ưu tiên" của điểm gợi ý F-015 lấy theo nhóm đang bật | Đồng ý | Mỗi người có điểm gợi ý theo mảng của mình |
| 5 | Hồ sơ mẫu, xuất / nhập làm đợt 2 | Đồng ý | Đợt 1 phục vụ chính chủ dự án trước |

## 4. Cách làm — chia gói

| Gói | Nội dung | Tốn (ước lượng) |
|---|---|---|
| A | `features/interests/`, bảng nhóm bật / tắt, `profile()`, trang Mục quan tâm; ẩn theo từng lớp ở trang Khám phá và trang chi tiết lượt; nút hiện lại | 1 buổi |
| B | Gắn truy vấn với nhóm (bảng ở mục 2.4), lượt hằng ngày bỏ qua truy vấn của nhóm tắt, nút tăng mức quét kèm ước tính tối đa | 1 buổi |
| C | Cột nguồn trên `RepoLabel`, nhóm riêng lớp "Làm được gì", lượt gắn cộng thêm, xem trước, việc chờ chạy nền | 1–1,5 buổi |
| D | Hồ sơ mẫu, xuất / nhập | nửa buổi đến 1 buổi |

Không thêm thư viện, không tốn tiền, không tốn lượt gọi AI. Lượt gọi GitHub mỗi ngày tăng hay giảm tuỳ số truy vấn
được bật; trang luôn hiện ước tính tối đa trước khi lưu.

## 5. Rủi ro

- Nhóm riêng chỉ tốt bằng bộ từ khoá người dùng nhập: từ khoá quá rộng thì bắt nhầm. Cách giảm: xem trước ở 2.6.
- Tắt "Lập trình viên" ẩn cả repo công cụ mà marketer vẫn dùng được nếu repo đó chỉ mang nhãn "Lập trình viên" ở lớp
  "Dành cho ai". Cách giảm: số "đã ẩn N repo" và nút hiện lại.
- Đổi hồ sơ làm số liệu so sánh cũ (`--compare-rules`) không còn khớp: ghi dấu băm hồ sơ vào mỗi lần đo.

## 6. Kiểm chứng (khi làm)

- Mỗi gói: `uv run poe check` xanh; CI xanh; test trần số câu truy vấn trang Khám phá vẫn qua.
- Gói A: tắt "Lập trình viên" trên kho thật, số repo bị ẩn phải khớp **25.940** (số đo 2026-11-29, sai lệch theo số
  repo mới); mở một góc nhìn có `developer + marketer`, góc nhìn không bị cắt.
- Gói B: tắt một nhóm có truy vấn, chạy `manage.py daily` trên **bản sao** CSDL **trước 7 giờ sáng hoặc khi app thật
  tắt** (bản thử có bộ hẹn giờ), đếm số lượt gọi GitHub trước / sau.
- Gói C: thêm nhóm thử "Thương mại điện tử Trung Quốc" (淘宝, 拼多多, shopify), đọc tay 20 repo được gắn, kiểm nhãn vẫn
  còn sau khi AI phân loại lại repo đó.
- Phần không tự kiểm được: "đúng mảng mình cần chưa" chỉ chủ dự án đánh giá được sau khi dùng thử.

## 7. Kết quả rà soát độc lập (2026-11-29) và cách xử lý

| # | Vấn đề trợ lý tìm ra | Xử lý trong bản này |
|---|---|---|
| 1 | Luật gốc không đụng repo có nhãn AI (87% kho); AI gắn lại thì xoá hết nhãn | Nhãn nhóm riêng có nguồn riêng, lượt gắn cộng thêm (2.6) |
| 2 | "Chỉ mang nhãn nhóm tắt" chưa định nghĩa: 56% hay 0% | Xét theo từng lớp, ghi số đo (2.3) |
| 3 | Tắt "Lập trình viên" không bớt lượt quét; nhãn "Mảng" không khớp nhóm | Bảng gắn 26 truy vấn để duyệt (2.4) |
| 4 | Ghi đè `enabled` làm mất công tắc của người dùng | Tính lúc chạy, không ghi `enabled` (2.4) |
| 5 | Bỏ mã khỏi form làm cắt góc nhìn đã lưu; quên trang rising | Giữ mã trong form, chỉ ẩn ở trang; thêm trang rising (2.3) |
| 6 | Bộ nhớ đệm, bước kiểm lúc mở app, nội dung gửi AI, trần câu truy vấn | `load_taxonomy` giữ nguyên; `profile()` riêng (2.2) |
| 7 | Ước tính lượt gọi sai thang và sai hàm | Bậc kế tiếp của thang, ước tính tối đa (2.5) |
| 8 | Nhóm riêng lớp "Dành cho ai" gần như không được gắn | Chỉ lớp "Làm được gì" đợt này (2.6) |
| 9 | Mã nhóm riêng trùng, mồ côi khi xoá, nhóm `khac` | Mã `u_<số>`, xoá trong transaction, không tắt `khac` (2.3, 2.6) |
| 10 | Việc nền một luồng, file nhập không tin cậy, chưa có QĐ | Đánh dấu chờ chạy nền, Django Form, QĐ mới (2.1, 2.6, 2.7) |
