# Thiết kế hoàn thiện bài tập lớn ABM về quy mô DAO

Ngày lập 27/11/2026. Đã được người dùng duyệt. Người dùng yêu cầu làm slide riêng ở đợt sau.

## Mục tiêu

Hoàn thành một nghiên cứu gọn, tái lập được và sinh viên giải thích được. Mỗi công thức phải có diễn giải thông thường, ví dụ số và liên kết tới mã. Thành công được đánh giá bằng việc trả lời câu hỏi nghiên cứu trên bằng chứng, kể cả khi kết quả cho thấy trung bình gần như không đổi.

## Cách tiếp cận được đề xuất

1. ABM lý thuyết với tham số giả định có thể hoàn thành nhanh và dễ kiểm soát, nhưng khả năng đối chiếu thực tế hạn chế.
2. Hoàn thiện M0/M1 hiện có, hiệu chỉnh trên một DAO, kiểm định theo thời gian và phân tích quy mô. Tận dụng phần đã làm, giữ số khái niệm phải học vừa sức. Đây là lựa chọn do người lập kế hoạch đề xuất theo yêu cầu người dùng.
3. Thêm mạng xã hội, chiến lược, học thích nghi và tokenomics mở rộng phạm vi đáng kể và tăng dữ liệu phải có. Chỉ cân nhắc từng cơ chế khi kết quả cho thấy một thiếu sót cụ thể.

## Câu hỏi và cách hiểu

- Khi tăng N và giữ phân bố hoạt động cùng luật hành vi cố định, tỷ lệ tham gia trung bình và độ dao động thay đổi thế nào?
- Xác suất đạt ngưỡng tham gia 10%, 20%, 30% thay đổi thế nào?
- Tín hiệu tỷ lệ đã tham gia ở kỳ trước giúp dự báo tốt hơn bao nhiêu so với mô hình độc lập?

Một tác nhân đại diện một địa chỉ từng hoạt động. Đây là phạm vi tập lịch sử H, cần báo tỷ lệ phiếu ngoài H. Chỉ số ngưỡng theo số địa chỉ là ngưỡng nghiên cứu do nhóm quy định. Quy tắc quản trị có trọng số của DAO cần được mô tả riêng.

## Mô hình đủ để bảo vệ

Giữ M0 và M1. M0 dùng thời gian và hoạt động quá khứ. M1 thêm tỷ lệ tích lũy cuối kỳ trước. Cập nhật đồng thời, một tác nhân tham gia tối đa một lần, chạy hết thời hạn. Tín hiệu tập thể có ý nghĩa dự báo, giới hạn về nhân quả phải được trình bày.

N chưa làm thay đổi động cơ cá nhân trong mô hình. Kết quả chủ yếu khảo sát hiệu ứng quy mô hữu hạn với luật cố định. Phần thảo luận phải nói rõ giới hạn này. Tránh thêm hệ số suy giảm theo N chỉ để tạo xu hướng mong muốn.

Với M0, xác suất cuối kỳ của hồ sơ a là p(a) = 1 − tích theo t của [1 − h(t,a)]. Khi hồ sơ được lấy độc lập từ một phân bố cố định, trung bình tỷ lệ là E[p(a)], phương sai tỷ lệ là E[p(a)](1−E[p(a)])/N. Đây là đối chứng giải tích cho cả mô phỏng và cách diễn giải quy mô. Khi cố định một danh sách hồ sơ, phương sai phải tính bằng tổng p_i(1−p_i)/N².

Thêm baseline dự báo đơn giản lấy tỷ lệ tham gia trung bình của đề xuất train. Baseline giúp đánh giá lợi ích của M0/M1. Mô hình dự báo và mô hình mô phỏng được giải thích theo đúng vai trò.

## Dữ liệu và quyết định trước khi fit

Lượt đọc metadata ngày 27/11 thành công cho cả ba space. Số đề xuất có start trong 2025 lần lượt là ENS 13, Arbitrum 55, GnosisDAO 37. Đây là đếm metadata API trước kiểm chất lượng phiếu. Hồ sơ gốc ở data/runs/planning-preflight-20261127.

Ưu tiên kiểm GnosisDAO trước vì khối lượng vừa sức và nhiều đề xuất hơn ENS. Chỉ chốt sau khi tải đủ phiếu, kiểm nguồn công khai, độ phủ tháng, loại phiếu, lịch sử cho H và chia thời gian sau purge. Mục tiêu vận hành do người lập kế hoạch đề xuất là ít nhất 15 proposal train, 5 validation và 5 test, có event/non-event để fit. Đây là mức sàng lọc thực dụng của bài, cần công khai giới hạn mẫu nhỏ. Nếu không đủ thì xét Arbitrum theo cùng tiêu chí trước khi xem điểm dự báo. Số lượng đề xuất mỗi tập và độ rộng khoảng bất định phải được công khai.

Giữ kỳ nghiên cứu 2025 và lịch sử 2024. Thay đổi kỳ chỉ khi dữ liệu không hỗ trợ thiết kế, ghi lý do trước khi xem kết quả test. Đề xuất có H rỗng được giữ trong mô tả và loại khỏi phép tính tỷ lệ.

Kiểm ý nghĩa vote.created và khả năng truy xuất phiếu sửa. Chỉ diễn giải thời gian tham gia lần đầu khi tái dựng được lịch sử phù hợp. Nếu chỉ có phiếu cuối còn lưu, có thể fit/dự báo quỹ đạo của bản ghi còn lưu với nhãn tương ứng, nhưng chỉ số thời gian giữ vai trò phụ. Tỷ lệ cuối kỳ và xác suất ngưỡng là kết quả chính. Nếu cơ sở thời gian quá yếu, chuyển hướng ABM lý thuyết có đối chiếu tỷ lệ cuối kỳ, ghi rõ thay đổi phạm vi và báo cho người dùng.

## Thực nghiệm vừa sức

- N = 20, 50, 100, 250, 500, 1000. B chính = 12, W chính = 90 ngày.
- q = 10%, 20%, 30%. Dùng cùng một quỹ đạo để tính cả ba ngưỡng.
- Lượt chính dùng 1000 lần lặp cố định mỗi tổ hợp để đơn giản hóa giải thích sai số. Với tỷ lệ nhị phân, MCSE lớn nhất xấp xỉ 0,016. Khoảng Wilson báo độ chính xác của xác suất ước lượng.
- Độ nhạy một yếu tố mỗi lượt gồm W = 60/180 với B = 12 và B = 6/24 với W = 90. Giữ quy tắc lấy hồ sơ và seed được công bố. Không nhân toàn bộ mọi cấu hình thành một lưới lớn.
- L2 chính giữ 1.0. Chỉ thêm kiểm độ nhạy L2 khi fit bất ổn hoặc đổi số bin làm kết luận thay đổi đáng kể, ghi quyết định trước khi mở test của thiết kế thay đổi.
- Giữ phân bố lấy mẫu cặp địa chỉ–đề xuất hiện có, giải thích trọng số ngầm. Chạy thêm kiểm cân bằng theo đề xuất tại W=90, B=12 để xem kết luận có phụ thuộc cách lấy hồ sơ.

Chọn M0/M1 trên validation bằng MAE tỷ lệ cuối kỳ trước, Brier ngưỡng 20% sau, hòa chọn M0. Baseline chỉ so bằng MAE tỷ lệ cuối kỳ. MAE quỹ đạo và Brier cả ba ngưỡng dùng cho M0/M1. Chốt quy tắc trước khi fit. Nếu M1 không cải thiện thì dùng M0 làm kết quả chính, vẫn trình bày M1 như kiểm tra cơ chế phản hồi.

Giữ mốc chia thời gian của W=90 khi thay W. So sánh độ nhạy trực tiếp trên giao ID proposal hợp lệ, ghi số bị loại và metric trên tập giao. Báo min/median/max quy mô train. N nằm ngoài khoảng quan sát được phải có nhãn kịch bản ngoại suy.

Giữ test để đánh giá lần cuối theo từng thiết kế đã chốt. Kết quả độ nhạy trên test chỉ mô tả độ bền, mọi chỉnh mô hình sau khi nhìn test phải ghi nhận là thăm dò.

Khoảng phân vị mô phỏng, MCSE và bất định ước lượng hệ số phải được giải thích riêng. Phần chính báo sai số từng proposal, trung bình và độ nhạy. Nếu test có ít nhất 10 proposal thì phụ lục có thể thêm bootstrap 500 lần theo proposal cho sai số dự báo, ghi giới hạn phụ thuộc thời gian. Đây là quyết định thực dụng của kế hoạch. Các CI mô phỏng được gắn nhãn có điều kiện trên hệ số đã fit. Bất định tham số đầy đủ là giới hạn cần công khai.

## Blockchain và demo

Giữ hợp đồng local một địa chỉ một phiếu. Thêm một lượt phát lại vector tham gia do ABM sinh ra, chọn N=20 và seed cố định. Thời điểm phiếu ánh xạ vào trước deadline, lựa chọn yes/no là kịch bản được ghi nhãn vì ABM chưa sinh sở thích. So sánh số phiếu và quorum với Python, đối chiếu đa số chỉ đối với vector lựa chọn được chỉ định.

Tổng thời lượng slide mục tiêu 4 phút, khoảng 6–7 slide. Demo riêng mục tiêu 1–2 phút, có bản dữ liệu kết quả lưu sẵn và chế độ chạy nhỏ. Khi giảng viên yêu cầu gộp demo vào 3–5 phút thì chuẩn bị lời thoại rút gọn có bấm giờ.

## Sản phẩm cuối

- Báo cáo bốn phần theo đề, kèm tham số, ODD, kiểm chất lượng dữ liệu, kiểm định, kết quả quy mô, giới hạn và kết luận.
- Khoảng sáu hình chính gồm chất lượng dữ liệu/cohort, kiểm định dự báo, tỷ lệ theo N, xác suất ngưỡng theo N, độ phân tán theo N và Gas. Thời gian được thêm khi chất lượng timestamp hỗ trợ.
- Slide, lệnh demo, tài liệu giải thích từng bước và câu hỏi bảo vệ, cùng một manifest kết quả được trích dẫn thống nhất.
- Nhật ký AI và đóng góp thực tế có người làm, lý do sửa, kết quả kiểm và commit thật. Drive chỉ xác nhận khi đã kiểm liên kết/quyền xem.

## Nguồn hỗ trợ đã kiểm

- Mesa v3.3.1, commit 2b27a10a554d7ad2c7a450ee5a7be03448fc5440, Apache-2.0. Bản tham khảo tại .tools/references/mesa. Dùng để đối chiếu Model, Agent và quản lý ngẫu nhiên.
- Grasia/dao-ecosystem-census, commit cd624b2588a1603646b56c3af1850317ba1103f1, MIT. Bản tham khảo tại .tools/references/dao-ecosystem-census. Dùng để học thu thập và kiểm dữ liệu. Dataset đợt 2023 khác kỳ nghiên cứu hiện tại.
- API Snapshot https://docs.snapshot.box/tools/api. Đọc trực tiếp ngày 27/11, tài liệu hiện ghi 100 request/phút. Tốc độ công cụ hiện khoảng 1 request/1,1 giây là phù hợp.
- ODD https://www.jasss.org/23/2/7/S7-ODD.pdf để tổ chức hiệu chỉnh, thí nghiệm và phân tích.
- Đã thử tra danh mục skill chính thức bằng skill-installer, bị HTTP 403. Các skill sẵn có đủ phục vụ lập kế hoạch, thực thi, kiểm thử và tạo tài liệu.

## Tiêu chí người học hiểu

Nhóm giải thích được bằng một ví dụ 5 tác nhân về H, a(i), xác suất, tín hiệu trễ và cập nhật đồng thời. Nhóm đọc được một biểu đồ về trung bình và độ phân tán, phân biệt ngưỡng nghiên cứu với quorum DAO, và nêu được điều kết quả chưa hỗ trợ. Mỗi giai đoạn có phần giải thích ngắn và câu hỏi tự kiểm.

## Tiêu chí hoàn thành

Có dữ liệu và nguồn kiểm được, mô hình khớp đặc tả, baseline và test độc lập, thí nghiệm N hoàn tất, kết luận có số liệu và phạm vi, bản nộp đồng nhất, demo chạy được. Kết quả không có chiều thay đổi như kỳ vọng vẫn được chấp nhận khi kiểm tra đã đúng.


## Điều chỉnh sau rà soát độc lập

Rà soát đã phát hiện 14/37 tiêu đề quảng bá lặp lại trong mẫu Gnosis. Đổi mẫu chính sang ID Snapshot được kho tài liệu ENS chính thức liên kết, giữ Gnosis làm thăm dò. Kỳ đích ENS 2024–2025, lịch sử 2023. Chọn W180 trước fit do W90 có H rỗng. Sau lọc có 39 proposal/13649 phiếu, 27 proposal đích và chia 16/5/6. M1 được validation chọn, MAE test 13,79 điểm phần trăm, baseline 22,53, M0 11,85. Không đổi lựa chọn theo test.

Các lỗi kỹ thuật đã xử lý gồm checksum Git CRLF/LF, kiểm input toàn gói trước báo cáo, xuất báo cáo sang thư mục mới, chênh lệch SD có MCSE, Python 3.12 đúng requirements và mốc chia xác định trước purge. Bản nộp viết không làm slide theo yêu cầu mới.
