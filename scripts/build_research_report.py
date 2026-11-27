"""Build the written report and student guide from the completed research package."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dao_abm.artifacts import verify_run
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def setup(title):
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin, section.bottom_margin = Cm(1.8), Cm(1.8)
    section.left_margin, section.right_margin = Cm(2), Cm(2)
    for name in ('Normal', 'Title', 'Heading 1', 'Heading 2'):
        style = doc.styles[name]
        style.font.name = 'Calibri'
        style.font.color.rgb = RGBColor(0, 0, 0)
    for style in doc.styles:
        for border in list(style.element.iter(qn('w:pBdr'))):
            border.getparent().remove(border)
    doc.styles['Caption'].font.color.rgb = RGBColor(0, 0, 0)
    doc.styles['Normal'].font.size = Pt(11)
    doc.styles['Normal'].paragraph_format.space_after = Pt(6)
    doc.styles['Normal'].paragraph_format.line_spacing = 1.08
    doc.styles['Title'].font.size = Pt(23)
    doc.styles['Heading 1'].font.size = Pt(16)
    doc.styles['Heading 2'].font.size = Pt(12)
    doc.core_properties.title = title
    doc.core_properties.author = 'Nhóm bài tập lớn DAO'
    doc.add_paragraph(title, 'Title')
    return doc


def table(doc, headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        line = OxmlElement('w:' + edge)
        line.set(qn('w:val'), 'single')
        line.set(qn('w:sz'), '4')
        line.set(qn('w:color'), 'D9D9D9')
        borders.append(line)
    t._tbl.tblPr.append(borders)
    for cell, text in zip(t.rows[0].cells, headers):
        cell.text = str(text)
        fill = OxmlElement('w:shd')
        fill.set(qn('w:fill'), 'F2F2F2')
        cell._tc.get_or_add_tcPr().append(fill)
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for values in rows:
        for cell, text in zip(t.add_row().cells, values):
            cell.text = str(text)
    for row in t.rows:
        pr = row._tr.get_or_add_trPr()
        pr.append(OxmlElement('w:cantSplit'))
    doc.add_paragraph()


def heading(doc, text, level=1):
    doc.add_heading(text, level)


def picture(doc, package, name, caption):
    doc.add_picture(str(package / 'figures' / name), width=Cm(12 if name == 'abm-validation.png' else 16.7))
    doc.add_paragraph(caption, 'Caption')


def build(package, out):
    manifest = verify_run(package / 'run')
    # The narrative below is the interpretation of this published study. A new
    # dataset needs a new interpretation, not just updated numeric table cells.
    expected = '7c4990701d7b340c8ce1c6ce6131d3fab964fc2205ab040e2f11f5dae23ac26b'
    if hashlib.sha256((package / 'run/manifest.json').read_bytes()).hexdigest() != expected:
        raise ValueError('This narrative is locked to the published run; review the interpretation for a new run.')
    primary = manifest['primary_design']
    selection = manifest['selections'][primary]
    audit = json.loads((package / 'audit/quality.json').read_text(encoding='utf-8'))
    metrics = [r for r in read_csv(package / 'evaluation/metrics.csv') if r['design_id'] == primary and r['stage'] == 'test']
    scenarios = [r for r in read_csv(package / 'run/scenarios.csv') if r['design_id'] == primary and r['model'] == 'M0' and r['threshold_bp'] == '2000']
    thresholds = [r for r in read_csv(package / 'run/scenarios.csv') if r['design_id'] == primary and r['model'] == 'M0' and r['n'] in ('20', '1000')]
    replay = json.loads((package / 'replay/comparison.json').read_text())
    out.mkdir(parents=True, exist_ok=True)
    doc = setup('Khảo sát ảnh hưởng của quy mô DAO bằng mô phỏng ABM')
    doc.add_paragraph('Báo cáo nghiên cứu về sự tham gia của địa chỉ từng hoạt động trong GnosisDAO')
    doc.add_paragraph('Dữ liệu đề xuất mở năm 2025 với lịch sử năm 2024. Lượt nghiên cứu ngày 27/11/2026.')
    heading(doc, 'Tóm tắt')
    doc.add_paragraph('Nghiên cứu xây dựng hai mô hình tham gia biểu quyết M0 và M1, kiểm định theo thời gian và thực nghiệm sáu quy mô. Dữ liệu gồm 137 đề xuất và 5.721 phiếu hợp lệ trong 2024–2025. Với luật hành vi cố định, M0 giữ tỷ lệ tham gia trung bình gần 28% khi N tăng, đồng thời giảm độ dao động. Khả năng vượt ngưỡng tăng hoặc giảm tùy vị trí ngưỡng so với mức tham gia kỳ vọng.')
    doc.add_paragraph('Trên tám đề xuất test, dự báo tỷ lệ trung bình lịch sử có MAE thấp hơn M0 và M1. Vì vậy, kết quả về quy mô được diễn giải như thí nghiệm có điều kiện trong mô hình. Khả năng dự báo hành vi DAO thực tế còn hạn chế. Demo local xác nhận vector tham gia ABM và Solidity cho cùng kết quả đếm phiếu và đạt ngưỡng.')
    heading(doc, '1 Giới thiệu bài toán')
    doc.add_paragraph('Quy mô tổ chức có thể liên quan đến sự tham gia và tính ổn định của biểu quyết. Bài tập khảo sát một câu hỏi hẹp có thể đo được bằng dữ liệu công khai và mô phỏng. Khi giữ đặc điểm tác nhân và luật hành vi cố định, tăng số tác nhân làm thay đổi tỷ lệ tham gia, độ dao động và khả năng đạt ngưỡng thế nào?')
    doc.add_paragraph('Câu hỏi phụ là tín hiệu tỷ lệ đã tham gia ở kỳ trước có giúp dự báo tốt hơn hay không. Đơn vị quan sát là đề xuất và địa chỉ kỹ thuật. Một ví có thể đại diện nhiều người, một người có thể có nhiều ví. Nhóm chưa có danh sách toàn bộ người đủ tư cách biểu quyết.')
    table(doc, ['Khái niệm', 'Cách sử dụng'], [('Quy mô lịch sử H', 'Địa chỉ có phiếu trong cửa sổ trước khi đề xuất mở'), ('N trong ABM', 'Số tác nhân được đặt trong kịch bản'), ('Tỷ lệ tham gia', 'Số địa chỉ trong H có phiếu ở đề xuất đích chia cho |H|'), ('Ngưỡng nghiên cứu', 'ceil(qN), với q bằng 10%, 20% hoặc 30%')])
    doc.add_page_break()
    heading(doc, '2 Phương pháp sử dụng')
    heading(doc, '2.1 Dữ liệu và phạm vi đại diện', 2)
    doc.add_paragraph('Nguồn chính là Snapshot Hub của gnosis.eth. Lựa chọn được chốt trước khi fit dựa trên độ đầy đủ phiếu, loại phiếu và khả năng chia theo thời gian. Cả 37 đề xuất năm 2025 dùng loại basic. Các phản hồi gốc được lưu nguyên byte, kiểm SHA-256 và đối chiếu số dòng phiếu với tổng API. Trùng ID, sai liên kết hoặc số đếm không khớp làm quy trình dừng để điều tra.')
    doc.add_paragraph('Tập H chỉ dùng phiếu trong 90 ngày trước mốc mở S trên đề xuất đã kết thúc trước S. Cửa sổ 60/180 ngày dùng cho độ nhạy. Ở W=90, có 433 trên 2.117 phiếu năm 2025 nằm ngoài H, tương đương 20,45%. Kết luận phản ánh nhóm từng hoạt động và quay lại. Dữ liệu tập trung 15 đề xuất vào tháng 9 nên độ phủ theo thời gian không đều.')
    doc.add_paragraph('Snapshot lưu phiếu hiện hành và cho phép sửa phiếu. Chưa tái dựng được toàn bộ lần tham gia đầu tiên. Mốc thời gian trong mô hình là thời điểm bản ghi phiếu còn lưu. Tỷ lệ cuối kỳ và khả năng đạt ngưỡng là chỉ số chính; thời gian chỉ mô tả quỹ đạo bản ghi còn lưu.')
    doc.add_paragraph('Có 5.711 bản ghi có trạng thái sức nặng final và 10 có trạng thái pending. Phép đo tham gia giữ các bản ghi địa chỉ hiện hành và đếm không trọng số; trạng thái pending được công khai. Những bản ghi này chưa đủ cơ sở để kết luận về sức nặng biểu quyết hoặc kết quả quản trị có trọng số.')
    picture(doc, package, 'data-coverage.png', 'Hình 1. Độ phủ đề xuất và tập lịch sử W=90. Nguồn processed trong gói nghiên cứu.')
    heading(doc, '2.2 Cơ sở và quy tắc ABM', 2)
    doc.add_paragraph('ABM mô tả quyết định từng tác nhân rồi tổng hợp thành hành vi tổ chức. Mỗi địa chỉ có mức hoạt động quá khứ a(i) trong [0,1], trạng thái đã tham gia và kỳ bỏ phiếu. B=12 khoảng bằng nhau theo phần thời hạn. Khởi tạo F(0)=0, mọi tác nhân chưa tham gia. Các tác nhân quyết định đồng thời dựa trên trạng thái cuối kỳ trước.')
    doc.add_page_break()
    heading(doc, '2.3 Công thức và điều kiện ban đầu', 2)
    doc.add_paragraph('M0 dùng h(i,t)=sigmoid[α(t)+β₁a(i)]. M1 dùng h(i,t)=sigmoid[α(t)+β₁a(i)+β₂F(t−1)]. Hàm sigmoid(z)=1/(1+exp(−z)) biến điểm số thành xác suất trong [0,1]. h là xác suất bỏ phiếu trong kỳ với điều kiện chưa tham gia trước kỳ đó. Tác nhân đã bỏ phiếu rời tập còn có thể tham gia.')
    doc.add_paragraph('a(i) là số đề xuất lịch sử có phiếu của địa chỉ chia cho số đề xuất đã đóng trong cửa sổ. F là tỷ lệ tác nhân đã tham gia. M1 dùng F trễ một kỳ để giữ thứ tự nguyên nhân trong thuật toán. β₂ là liên hệ dự báo và có thể hấp thụ độ hấp dẫn chung của đề xuất. Tác nhân không học trực tuyến và chưa sinh lựa chọn yes/no.')
    table(doc, ['Tham số', 'Giá trị và lý do'], [('N', '20, 50, 100, 250, 500, 1000 để so sánh quy mô'), ('W', '90 ngày chính; 60 và 180 để kiểm độ nhạy'), ('B', '12 khoảng chính; 6 và 24 để kiểm độ nhạy'), ('q', '10%, 20%, 30%; ngưỡng nghiên cứu theo địa chỉ'), ('Lặp', '1000 lượt cố định mỗi cấu hình, seed gốc 20251125'), ('L2', '1.0, ghim trước fit để hạn chế hệ số cực đoan')])
    doc.add_paragraph('Hệ số được ước lượng bằng logistic hazard với log-loss và phạt L2. Mỗi kỳ đưa các địa chỉ chưa có sự kiện trước đó vào tập nguy cơ. Một phiếu ở kỳ t chỉ làm thay đổi tín hiệu chung từ kỳ t+1.')
    heading(doc, '2.4 Hiệu chỉnh và kiểm định', 2)
    doc.add_paragraph('Chia theo thời điểm mở gần 60/20/20, giữ các đề xuất mở cùng lúc trong cùng phần. Loại nhãn đề xuất còn mở tại mốc chia. Sau purge có 16 train, 6 validation, 8 test, và 7 bị loại. Chọn M0/M1 bằng MAE tỷ lệ cuối kỳ trên validation, sau đó Brier ngưỡng 20%, hòa chọn M0. Test dùng đánh giá cuối, không dùng sửa hệ số.')
    doc.add_paragraph('Baseline dự báo cùng một tỷ lệ bằng trung bình tỷ lệ của các proposal train. MAE là trung bình độ lệch tuyệt đối, có thể đổi sang điểm phần trăm bằng nhân 100. Brier là trung bình bình phương sai số xác suất của biến đạt ngưỡng. Báo Brier cùng số nhãn đạt để nhận ra tập chỉ có một phía.')
    doc.add_paragraph('Khi đổi W, giữ mốc chia theo thời gian và so sánh thêm trên giao ID test hợp lệ. Lấy hồ sơ từ cặp địa chỉ–đề xuất train, giữ phân bố ấy cố định khi tăng N. Kiểm bổ sung cân bằng theo proposal thay cho trọng số theo số địa chỉ. Các N dưới 113 hoặc trên 183 nằm ngoài khoảng quy mô train chính và được gọi là kịch bản ngoại suy.')
    doc.add_page_break()
    heading(doc, '2.5 Kiểm thuật toán và độ bất định', 2)
    doc.add_paragraph('M0 có xác suất cuối kỳ p(a)=1−tích[1−h(t,a)]. Với hồ sơ lấy độc lập từ cùng phân bố, E(tỷ lệ)=E[p(a)] và Var(tỷ lệ)=E[p(a)]×(1−E[p(a)])/N. Công thức giúp kiểm mô phỏng và giải thích vì sao độ dao động giảm khi tăng N. Với danh sách hồ sơ cố định, phương sai bằng tổng pᵢ(1−pᵢ)/N².')
    doc.add_paragraph('Các kiểm thử kiểm tín hiệu trễ, cập nhật đồng thời, chống phiếu lặp, seed tái lập, công thức M0, mốc chia thời gian, các lượt không đạt ngưỡng, checksum và deadline. Chạy nhiều lượt dùng cùng hàm cập nhật với Mesa và được đối chiếu đầu ra tại cùng seed.')
    doc.add_paragraph('SD đo mức dao động giữa các lượt. MCSE=SD/sqrt(R) đo độ chính xác của trung bình mô phỏng. Khoảng phân vị 2,5–97,5% mô tả phân bố lượt chạy, còn Wilson 95% mô tả độ chính xác xác suất đạt ngưỡng. Các khoảng này có điều kiện trên hệ số đã fit. Với tám proposal test, báo sai số từng proposal và không dùng bootstrap để tạo cảm giác chắc chắn về mẫu nhỏ.')
    heading(doc, '3 Kết quả và thảo luận')
    heading(doc, '3.1 Đánh giá dự báo độc lập', 2)
    table(doc, ['Phương pháp', 'MAE test điểm %', 'MAE quỹ đạo điểm %', 'Brier q20%'], [(r['model'], f"{100*float(r['mae']):.2f}", f"{100*float(r['path_mae']):.2f}" if r['path_mae'] else 'Không áp dụng', f"{float(r['brier_2000']):.4f}" if r['brier_2000'] else 'Không áp dụng') for r in metrics])
    doc.add_paragraph('M0 được validation chọn trong cả sáu thiết kế. Trên test, baseline có sai số thấp nhất. M0 dự báo thấp hơn tỷ lệ quan sát ở cả tám proposal, cho thấy khả năng dịch chuyển hành vi theo thời gian mà đặc trưng hiện tại chưa nắm bắt. M1 không chứng minh được giá trị dự báo bổ sung trong mẫu này.')
    doc.add_paragraph('Cả tám proposal test đều đạt ngưỡng 10% và 20%, còn bảy đạt 30%. Brier nhỏ ở q=20% cần đọc cùng tình trạng nhãn một phía. Ở q=30%, Brier M0 khoảng 0,786 cho thấy giới hạn dự báo ngưỡng cao. Đây là bằng chứng cần giới hạn mức khái quát hóa.')
    picture(doc, package, 'abm-validation.png', 'Hình 2. Dự báo test so với quan sát. Đường chéo biểu diễn dự báo bằng quan sát.')
    doc.add_page_break()
    heading(doc, '3.2 Ảnh hưởng của quy mô trong M0', 2)
    table(doc, ['N', 'TB tham gia %', 'SD điểm %', 'P đạt q20%'], [(r['n'], f"{100*float(r['mean_turnout']):.2f}", f"{100*float(r['sd_turnout']):.2f}", f"{float(r['quorum_probability']):.3f}") for r in scenarios])
    doc.add_paragraph('Tỷ lệ trung bình tăng từ 27,48% lên 27,86%, chênh khoảng 0,38 điểm phần trăm. Khoảng Monte Carlo xấp xỉ 95% của chênh lệch là [−0,25; 1,01] điểm phần trăm. Kết quả phù hợp với kỳ vọng giải tích trung bình không đổi trong M0. SD giảm từ 10,24 xuống 1,45 điểm phần trăm, khoảng 7,1 lần, gần sqrt(1000/20).')
    picture(doc, package, 'abm-variation.png', 'Hình 3. SD giữa lượt và trung bình với sai số Monte Carlo. Nguồn 1000 lượt mỗi tổ hợp.')
    heading(doc, '3.3 Quy mô và khả năng đạt ngưỡng', 2)
    table(doc, ['q', 'P đạt tại N20', 'P đạt tại N1000'], [(f'{bp//100}%', next(f"{float(r['quorum_probability']):.3f}" for r in thresholds if r['n']=='20' and int(r['threshold_bp'])==bp), next(f"{float(r['quorum_probability']):.3f}" for r in thresholds if r['n']=='1000' and int(r['threshold_bp'])==bp)) for bp in (1000, 2000, 3000)])
    doc.add_paragraph('Khi q thấp hơn mức tham gia kỳ vọng, giảm dao động giúp tỷ lệ tập trung trên ngưỡng. Khi q cao hơn kỳ vọng, giảm dao động làm cơ hội vượt ngưỡng thấp đi. Tại q=30%, xác suất giảm từ 49,6% xuống 7,5%. Vì vậy, quy mô lớn hơn không tự động giúp mọi ngưỡng đạt dễ hơn. Ceil(qN) cũng tạo hiệu ứng bậc thang ở quy mô nhỏ.')
    doc.add_page_break()
    picture(doc, package, 'abm-thresholds.png', 'Hình 4. Xác suất đạt ba ngưỡng với khoảng Wilson 95%. Ngưỡng là thiết kế nghiên cứu.')
    heading(doc, '3.4 Độ nhạy và giới hạn', 2)
    picture(doc, package, 'abm-sensitivity.png', 'Hình 5. So sánh cửa sổ, số khoảng và cách lấy hồ sơ. Mỗi nhãn ghi W và B.')
    doc.add_paragraph('Ở N=1000, tỷ lệ trung bình M0 khoảng 31,28% với W60, 27,86% với W90 và 18,53% với W180. Thay W làm thay đổi cả tập lịch sử, đặc trưng và mẫu số, nên mức tuyệt đối nhạy rõ với định nghĩa quy mô. Xu hướng giảm SD khi tăng N vẫn xuất hiện trong các thiết kế đã thử. Đổi B6/B24 cũng thay đổi mức trung bình, cần nêu ảnh hưởng của cách chia thời gian và regularization.')
    doc.add_paragraph('Cân bằng theo proposal cho mức M0 tại N1000 khoảng 27,82%, gần cấu hình chính 27,86%. M1 có độ dao động lớn hơn M0 trong cấu hình chính nhưng không dự báo tốt hơn. Tín hiệu tập thể có thể phản ánh dị biệt đề xuất, nên chưa suy ra quan hệ xã hội có tính nhân quả.')
    doc.add_paragraph('Mẫu test nhỏ, tháng có nhiều proposal liên quan và cùng địa chỉ lặp lại làm hạn chế tính độc lập. N trong mô hình chưa làm đổi chi phí phối hợp, động cơ hay mạng quan hệ. Mô hình chưa sinh lựa chọn biểu quyết, chưa đánh giá chất lượng quyết định hoặc quy mô tối ưu. Các kết quả quy mô là điều kiện của cơ chế được đặc tả.')
    doc.add_page_break()
    heading(doc, '3.5 Thực nghiệm Blockchain', 2)
    doc.add_paragraph(f"Một lượt ABM M0 có N={replay['n']} được phát lại trên Anvil local. Có {replay['vote_count']} tác nhân tham gia, thấp hơn ngưỡng 4 phiếu của q=20%. Python và Solidity cùng ghi yes=1, no=1, quorum=false, passed=false và finalized=true. Lựa chọn yes/no được đặt theo chỉ số tác nhân; ABM chỉ sinh sự tham gia. Tệp comparison.json nối về checksum manifest ABM.")
    doc.add_paragraph('Benchmark lưu sẵn có 12 kịch bản trên sáu quy mô và 701 receipt thành công. Gas triển khai tăng từ 931.858 tại N20 lên 23.597.515 tại N1000 vì constructor ghi từng địa chỉ thành viên. Hàm bỏ phiếu tra mapping và cập nhật bộ đếm. Gas trung bình mỗi phiếu còn phụ thuộc trạng thái lưu trữ và lựa chọn phiếu. Chi phí local được đo bằng Gas; phí tiền thật còn phụ thuộc giá Gas và môi trường mạng.')
    doc.add_picture(str(out / 'gas-anvil.png'), width=Cm(16.7))
    doc.add_paragraph('Hình 6. Benchmark Gas Anvil lưu tại deliverables/anvil, có manifest và receipt đối chiếu.', 'Caption')
    heading(doc, '4 Kết luận')
    doc.add_paragraph('Trong mô hình độc lập với phân bố hoạt động cố định, tăng quy mô giữ tỷ lệ tham gia trung bình gần mức kỳ vọng và làm giảm độ dao động. Khả năng đạt ngưỡng phụ thuộc vị trí ngưỡng so với mức tham gia kỳ vọng. Ngưỡng 20% dễ đạt hơn khi tăng N, còn ngưỡng 30% khó đạt hơn trong cấu hình chính. Kết quả có cơ sở giải tích và được kiểm bằng mô phỏng lặp.')
    doc.add_paragraph('Dữ liệu GnosisDAO chưa hỗ trợ việc khẳng định mô hình dự báo tốt hơn trung bình lịch sử. M1 cũng chưa cho lợi ích dự báo trong mẫu kiểm định. Vì vậy, bài cung cấp một thí nghiệm ABM có giới hạn rõ về hiệu ứng quy mô hữu hạn, cùng minh chứng thực thi luật phiếu local. Để mở rộng sang dự báo DAO, cần thêm đề xuất kiểm định và biến bối cảnh phù hợp.')
    doc.add_page_break()
    heading(doc, 'Phụ lục kiểm chứng và đóng góp')
    doc.add_paragraph('Hồ sơ gốc nằm trong deliverables/research/raw.zip. Các bảng processed, run, evaluation, audit, figures và replay cùng tệp package.json cho phép đọc ngoại tuyến và kiểm checksum. README có lệnh tái lập. ODD ghi thực thể, quy tắc và thang đo. Hệ số cụ thể của từng thiết kế nằm trong run/manifest.json.')
    table(doc, ['Hạng mục', 'Bằng chứng'], [('Dữ liệu', '137 proposal, 5721 phiếu, đối chiếu API và SHA-256'), ('Kiểm định', '16 train, 6 validation, 8 test; baseline được công khai'), ('Thực nghiệm', '6 thiết kế, 2 mô hình, 6 N, 1000 lượt/tổ hợp; 3 ngưỡng cùng quỹ đạo'), ('Blockchain', '9 test Forge đạt, gồm 256 mẫu fuzz; một lượt phát lại ABM khớp'), ('Điểm bổ sung', 'Đối chứng giải tích, kiểm độ nhạy, hồ sơ raw/receipt/checksum')])
    doc.add_paragraph('AI hỗ trợ viết mã và tài liệu. Trong đợt thực hiện, kiểm tra đã phát hiện lỗi kết nối HTTP được tái dùng sau khi khởi động Anvil thất bại; mã sửa bằng kết nối mới cho mỗi lần thăm dò và có test tái hiện. Việc xác nhận thành viên nào tự phát hiện, sửa hoặc kiểm lại cần ghi từ công việc thực tế của nhóm trong docs/nhat-ky-dong-gop.md. Chưa có bằng chứng để gán đóng góp cá nhân hay xác nhận quyền xem Drive.')
    heading(doc, 'Tài liệu tham khảo', 2)
    for ref in ['Snapshot Hub API, https://docs.snapshot.box/tools/api, truy cập 27/11/2026.',
                'GnosisDAO Proposal Acceptance Criteria, https://github.com/gnosis/dao/blob/master/daorequirements.md, truy cập 27/11/2026.',
                'Grimm và cộng sự, 2020, ODD protocol, DOI 10.18564/jasss.4259. Phụ lục thí nghiệm https://www.jasss.org/23/2/7/S7-ODD.pdf.',
                'Mesa v3.3.1, https://github.com/mesa/mesa/tree/v3.3.1, Apache-2.0.',
                'DAO Ecosystem Census, https://github.com/Grasia/dao-ecosystem-census, MIT. Tham khảo cách thu thập, dataset 2023 khác kỳ nghiên cứu.',
                'Slide bài giảng B2 Mô Hình Hoá và Mô Phỏng Hệ Phi Tập Trung v2 cùng ảnh hướng dẫn BTL do giảng viên cung cấp.']:
        doc.add_paragraph(ref)
    doc.save(out / 'bao-cao.docx')
    guide = setup('Giải thích mô hình và kết quả ABM để bảo vệ bài tập lớn')
    guide.add_paragraph('Tài liệu dành cho thành viên nhóm. Mục tiêu là tự tính được ví dụ nhỏ, đọc được biểu đồ và giải thích được phạm vi kết luận.')
    heading(guide, '1 Mô hình đang nghiên cứu điều gì')
    guide.add_paragraph('Ta giữ cùng cách tạo hồ sơ hoạt động và cùng luật quyết định, rồi thay số tác nhân. Mô hình hỏi một tổ chức lớn hơn có tỷ lệ tham gia ổn định hơn và dễ đạt ngưỡng hơn hay không. Một địa chỉ từng hoạt động là một tác nhân. Mỗi lượt là một đề xuất, chia thành 12 khoảng theo phần thời hạn.')
    heading(guide, '2 Tự dựng một tập lịch sử')
    guide.add_paragraph('Giả sử có bốn đề xuất đã đóng trong 90 ngày trước đề xuất mới. A bỏ phiếu ở cả bốn, B ở ba, C ở hai, D ở một, E ở một. H có năm địa chỉ. a của họ lần lượt là 1; 0,75; 0,5; 0,25; 0,25. Nếu đề xuất mới có A và C quay lại, tỷ lệ của H là 2/5=40%. Một người mới F bỏ phiếu được ghi ngoài H, giúp nhóm biết phạm vi mô hình đang bỏ sót bao nhiêu.')
    heading(guide, '3 Một kỳ cập nhật bằng số')
    guide.add_paragraph('Ví dụ minh họa đặt α=−2, β₁=1, β₂=1. Đây là số để học, khác hệ số fit trong manifest. Kỳ đầu F=0. A có điểm −2+1×1=−1, xác suất sigmoid(−1) khoảng 26,9%. C có điểm −1,5 và xác suất khoảng 18,2%. Sinh số U ngẫu nhiên trong [0,1]. Nếu U nhỏ hơn xác suất thì tác nhân tham gia.')
    guide.add_paragraph('Giả sử sau kỳ đầu A và C tham gia thì F=2/5=0,4. Ở kỳ sau, M1 cộng thêm 0,4 vào điểm của những người chưa tham gia. Mọi người cùng dùng F cuối kỳ trước, sau đó mới cập nhật kết quả. Cách này tránh để thứ tự xử lý danh sách làm thay đổi tín hiệu trong cùng kỳ.')
    heading(guide, 'Tự kiểm')
    guide.add_paragraph('Bạn có giải thích được vì sao A không bỏ phiếu lần hai và vì sao F của kỳ đầu bằng 0 không? Nếu α tăng, xác suất thay đổi theo hướng nào?')
    guide.add_page_break()
    heading(guide, '4 Vì sao cần M0 và M1')
    guide.add_paragraph('M0 cho mốc đối chiếu khi tác nhân quyết định độc lập có điều kiện trên hồ sơ. M1 thêm phản ứng với mức tham gia chung. Hai mô hình dùng cùng dữ liệu, cách chia và seed. So sánh này giúp hỏi tín hiệu tập thể có ích bao nhiêu. Trong dữ liệu hiện có, M0 được chọn và M1 không có sai số test tốt hơn.')
    heading(guide, '5 Hiểu quy mô bằng ví dụ dễ nhớ')
    guide.add_paragraph('Giả sử mỗi người có 28% khả năng tham gia cuối kỳ. Tổ chức 20 người có thể dao động mạnh quanh 28%, còn tổ chức 1000 người thường tập trung gần mức đó hơn. Công thức SD tỷ lệ gần sqrt[p(1−p)/N]. Khi tăng N gấp 50, SD giảm gần sqrt(50), khoảng 7,1 lần. Đây là kết quả phù hợp với M0 trong thí nghiệm.')
    guide.add_paragraph('Nếu ngưỡng là 20%, tập trung quanh 28% giúp đạt ngưỡng thường xuyên hơn. Nếu ngưỡng là 30%, tập trung dưới ngưỡng làm cơ hội vượt nó ít đi. Vì vậy, cần đọc cả trung bình, độ dao động và vị trí ngưỡng. Không có một câu trả lời chung rằng tổ chức càng đông thì càng tốt.')
    heading(guide, '6 Tại sao phải chia dữ liệu theo thời gian')
    guide.add_paragraph('Train dùng học hệ số, validation dùng chọn M0/M1, test dùng kiểm tra cuối. Nếu biết trước phiếu của proposal tương lai, điểm số sẽ đẹp giả tạo. Nếu proposal chưa đóng khi ta cần fit, kết quả cuối chưa thể biết, nên loại nhãn ấy khỏi giai đoạn tương ứng. Sau kiểm tra có 16/6/8 proposal và 7 bị purge.')
    heading(guide, '7 Đọc sai số và khoảng bất định')
    guide.add_paragraph('MAE M0 bằng 13,51 điểm phần trăm nghĩa là trung bình độ lệch tỷ lệ dự báo so với tỷ lệ thực ở tám proposal test khoảng 13,51 điểm. Baseline là 10,72 điểm, M1 là 17,08 điểm. Mô hình phức tạp hơn chưa tốt hơn trong mẫu này. SD giữa lượt mô phỏng khác với MCSE của trung bình, và cả hai chưa bao gồm đầy đủ bất định hệ số.')
    guide.add_page_break()
    heading(guide, '8 Những con số cần hiểu khi bảo vệ')
    table(guide, ['Kết quả', 'Cách giải thích'], [('137 proposal và 5721 phiếu', 'Dữ liệu 2024–2025 dùng lịch sử và proposal đích'), ('433/2117 phiếu ngoài H90', 'Phạm vi tác nhân lịch sử bỏ sót một phần người tham gia'), ('27,48% và 27,86%', 'M0 ở N20 và N1000 có trung bình gần nhau'), ('10,24 và 1,45 điểm %', 'Độ dao động giảm khi tăng N'), ('q20% đạt 82,8% và 100%', 'Ngưỡng dưới kỳ vọng dễ đạt hơn trong mô hình'), ('q30% đạt 49,6% và 7,5%', 'Ngưỡng trên kỳ vọng khó đạt hơn khi dao động giảm')])
    heading(guide, '9 Blockchain đóng vai trò gì')
    guide.add_paragraph('ABM sinh người tham gia và kỳ họ có phiếu. Demo chuyển các phiếu đó thành giao dịch local rồi kiểm hợp đồng đếm đúng và xử lý đúng ngưỡng. Lượt N20 hiện có hai người tham gia, cần bốn phiếu để đạt 20%, nên không đạt. Yes/no là kịch bản đặt sẵn. Mô hình chưa mô phỏng quan điểm hoặc chất lượng phương án.')
    heading(guide, '10 Câu hỏi giảng viên có thể hỏi')
    for q, a in [('Tại sao dùng ABM?', 'Vì cần biểu diễn dị biệt hoạt động và luật quyết định cá thể rồi xem kết quả tổng hợp. M0 còn có công thức để kiểm cách chạy.'),
                 ('M1 có chứng minh hiệu ứng đám đông?', 'M1 chỉ kiểm giá trị dự báo của tín hiệu tập thể. Dị biệt đề xuất cũng có thể tạo cùng tín hiệu.'),
                 ('Có tìm được quy mô tối ưu chưa?', 'Chưa. Bài đánh giá vài chỉ số dưới luật cố định, chưa có hàm lợi ích và chi phí để tối ưu.'),
                 ('Mô hình dự báo có tốt không?', 'Baseline test tốt hơn M0/M1. Vì vậy bài giới hạn kết luận dự báo và trình bày kết quả mô phỏng có điều kiện.'),
                 ('N1000 có phải dữ liệu DAO đã quan sát?', 'Đó là kịch bản ngoại suy. Quy mô train chính nằm trong 113–183 địa chỉ.'),
                 ('Timestamp là lần bỏ phiếu đầu tiên?', 'Hiện là thời điểm phiếu còn lưu. Phiếu có thể được sửa, nên chỉ số thời gian có giới hạn.')]:
        heading(guide, q, 2)
        guide.add_paragraph(a)
    guide.save(out / 'Giai-thich-mo-hinh-ABM-va-ket-qua-DAO.docx')
    print('Built written report and student guide; slide generation is separate.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=Path('deliverables/research'))
    parser.add_argument('--out', type=Path, default=Path('deliverables'))
    args = parser.parse_args()
    build(args.package, args.out)
