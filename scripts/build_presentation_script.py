"""Build the five-minute Vietnamese talk and matching slide notes."""
from pathlib import Path
import json
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_research_report import setup, table
from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from dao_abm.artifacts import verify_package

MEMBERS = [('Bùi Duy Mạnh', 'B23DCTC061'), ('Bùi Văn Trường', 'B23DCTC113'), ('Nguyễn Tùng Dương', 'B23DCTC025')]
SECTIONS = [
('Mô tả và giới thiệu bài toán','0:00–0:30',30,
 'Thưa thầy cô, nhóm em nghiên cứu ảnh hưởng của quy mô DAO bằng mô phỏng ABM. Có thể hình dung DAO là một cộng đồng cùng biểu quyết để ra quyết định. Khi cộng đồng tăng từ hai mươi lên một nghìn thành viên, việc tham gia có ổn định hơn không? Đó là câu hỏi của bài. Nhóm tập trung vào tỷ lệ địa chỉ quay lại biểu quyết, chưa đánh giá chất lượng quyết định.'),
('Giới thiệu thành viên','0:30–0:40',10,
 'Nhóm thực hiện gồm Bùi Duy Mạnh, Bùi Văn Trường và Nguyễn Tùng Dương. Mã sinh viên của từng thành viên được ghi trên slide.'),
('Phương pháp sử dụng','0:40–1:40',60,
 'Để trả lời câu hỏi, nhóm dùng ABM: mô phỏng quyết định của từng tác nhân rồi tổng hợp thành kết quả của cả nhóm. Mỗi tác nhân đại diện một địa chỉ từng hoạt động. Nếu địa chỉ đã tham gia ba trong bốn đề xuất lịch sử, mức hoạt động của nó là không phẩy bảy lăm. Đây là đầu vào để tính xác suất, không phải xác suất được gán sẵn. Một lượt bắt đầu khi chưa ai bỏ phiếu, chia thành mười hai bước và mỗi địa chỉ chỉ tham gia một lần. M0 dùng mức hoạt động và thời điểm; M1 thêm tỷ lệ đã tham gia ở bước trước. Nhóm đối chiếu đề xuất ENS với tài liệu chính thức, dùng lịch sử một trăm tám mươi ngày và chia hai mươi bảy đề xuất theo thời gian: mười sáu để học, năm để chọn, sáu để kiểm tra. Sau đó, nhóm giữ nguyên luật, thay số tác nhân và chạy một nghìn lần mỗi cấu hình.'),
('Triển khai Blockchain','1:40–2:15',35,
 'Phần Blockchain nối tiếp mô phỏng. Python tạo danh sách ai tham gia và ở bước nào; script chuyển danh sách đó thành giao dịch gửi tới hợp đồng Solidity trên Anvil, một mạng Ethereum local. Hợp đồng kiểm tư cách thành viên, chặn phiếu trùng và áp dụng thời hạn cùng ngưỡng. Lượt demo có hai mươi thành viên, cần bốn phiếu và nhận được năm phiếu. Kịch bản phụ gán ba đồng ý, hai phản đối nên đề xuất được thông qua sau khi chốt. ABM chỉ sinh sự tham gia; ý kiến đồng ý hay phản đối được đặt riêng.'),
('Những vấn đề khi dùng AI','2:15–2:35',20,
 'Quá trình dùng AI cho thấy dữ liệu và giả định vẫn cần được kiểm lại. Mẫu thăm dò có tiêu đề quảng bá lặp lại, nên mẫu chính được đối chiếu với tài liệu ENS. Lịch sử chín mươi ngày còn tạo ra năm tập tác nhân rỗng. Project chọn một trăm tám mươi ngày trước khi học, đồng thời giữ các cửa sổ ngắn để kiểm độ nhạy.'),
('Điểm vượt yêu cầu','2:35–2:50',15,
 'Điểm bổ sung là cùng một kịch bản được tính bằng Python và thực thi trên Anvil rồi đối chiếu tự động. Hai phía cùng ghi nhận năm phiếu và cùng kết quả. Biên nhận giao dịch được lưu để kiểm lại, giúp nối mô phỏng với việc thực thi luật hợp đồng.'),
('Kết quả và thảo luận','2:50–3:50',60,
 'Với cấu hình chính M1 và lịch sử một trăm tám mươi ngày, tỷ lệ trung bình vẫn quanh hai mươi bốn phần trăm khi quy mô tăng từ hai mươi lên một nghìn. Độ dao động giảm từ mười phẩy hai chín xuống một phẩy bốn ba điểm phần trăm. Nghĩa là tỷ lệ tham gia ổn định hơn trong luật đang xét. Ngưỡng hai mươi phần trăm nằm dưới mức điển hình nên khả năng đạt tăng từ sáu mươi chín phẩy chín lên chín mươi chín phẩy bảy phần trăm. Ngược lại, ngưỡng ba mươi phần trăm nằm phía trên: nhóm nhỏ có ba mươi hai phẩy chín phần trăm lượt đạt, còn nhóm lớn không có lượt đạt trong một nghìn lần. Kết quả tập trung quanh hai mươi bốn phần trăm nên ít rơi xuống thấp, nhưng cũng ít vọt lên cao. Về dự báo, M1 được chọn trên tập lựa chọn, nhưng M0 có sai số thấp hơn trên sáu đề xuất kiểm tra cuối. Vì vậy nhóm chưa khẳng định M1 luôn tốt hơn.'),
('Độ nhạy và giới hạn','3:50–4:35',45,
 'Một điểm quan trọng là mức hai mươi bốn phần trăm không áp dụng chung. Cũng tại một nghìn tác nhân, M1 cho trung bình khoảng bốn mươi chín phần trăm khi dùng lịch sử chín mươi ngày và năm mươi tư phần trăm với sáu mươi ngày. Đổi cửa sổ làm đổi tập địa chỉ và đặc điểm hoạt động. Khi mức điển hình nằm trên ba mươi phần trăm, ngưỡng này lại dễ đạt hơn. Các khoảng mô phỏng cũng mới xét ngẫu nhiên khi chạy, chưa bao gồm đầy đủ sự không chắc chắn của hệ số đã học. Sáu đề xuất kiểm tra đều đạt các ngưỡng, nên chưa đánh giá được khả năng nhận diện trường hợp không đạt.'),
('Kết luận','4:35–5:00',25,
 'Nhóm kết luận rằng trong luật hành vi và phân bố hoạt động cố định, tăng quy mô giúp giảm dao động của tỷ lệ tham gia. Khả năng đạt ngưỡng phụ thuộc ngưỡng so với mức tham gia điển hình, còn con số cụ thể nhạy với cách xác định lịch sử. Bài chưa chứng minh tác động nhân quả lên DAO thực tế hoặc tìm quy mô tối ưu. Hướng tiếp theo là bổ sung dữ liệu và nghiên cứu cơ chế khuyến khích tham gia. Nhóm em xin cảm ơn thầy cô.')
]

def build():
    verify_package(ROOT/'deliverables/research')
    doc=setup('Kịch bản thuyết trình quy mô DAO trong 5 phút')
    doc.styles['Normal'].font.size=Pt(12)
    doc.styles['Normal'].paragraph_format.line_spacing=1.15
    doc.add_paragraph('Bài nói dành cho 9 slide, gồm giới thiệu bài toán, ba thành viên, phương pháp, Blockchain, rà soát AI, điểm bổ sung, kết quả, độ nhạy và kết luận. Số liệu dựa trên lượt ENS đã khóa; cập nhật diễn giải ngày 28/11/2026.')
    table(doc,['Thành viên','Mã sinh viên'],MEMBERS)
    doc.add_heading('Cách sử dụng',1)
    doc.add_paragraph('Các trang sau là lời nói liên tục, có thể đọc và tập trực tiếp. Những mốc thời gian là ngân sách dự kiến, đã dành thời gian cho giới thiệu thành viên và chuyển slide. Không đọc tiêu đề hoặc nguồn tham khảo thành tiếng. Cần bấm giờ theo giọng thực tế; không xem đây là thời lượng đã được đo trên người nói.')
    table(doc,['Slide','Mốc thời gian'],[(f'{i+1}  {x[0]}',x[1]) for i,x in enumerate(SECTIONS)])
    footer=doc.sections[0].footer.paragraphs[0];footer.alignment=2
    footer.add_run('Trang ');field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
    for start,end in ((0,3),(3,6),(6,8),(8,9)):
        doc.add_page_break()
        for i in range(start,end):
            title,timing,seconds,speech=SECTIONS[i]
            doc.add_heading(f'Slide {i+1} {title}',1)
            r=doc.add_paragraph().add_run(timing);r.italic=True;r.font.size=Pt(10)
            # Natural speaking paragraphs; do not break sentences into bullet fragments.
            doc.add_paragraph(speech)
        if start==8:
            doc.add_heading('Những điều cần giữ khi diễn đạt',2)
            doc.add_paragraph('Nói “trong mô hình đã xét” khi kết luận. Mức 24% thuộc W180. Nói “điểm phần trăm” khi đọc SD hoặc MAE; 0/1000 là không quan sát lượt đạt, không phải bất khả thi. Tăng N chưa làm thay đổi động cơ hoặc chi phí phối hợp. Phần đồng ý/phản đối là kịch bản riêng; Anvil chạy local.')
            doc.add_heading('Nếu cần rút ngắn khi tập nói',2)
            doc.add_paragraph('Lược ví dụ ba trong bốn đề xuất ở slide 3 hoặc rút cách đọc hai con số xác suất ở slide 7. Giữ câu hỏi, luật tham gia, vai trò Anvil, chiều thay đổi của hai ngưỡng, độ nhạy và giới hạn kết luận. Không rút phần độ nhạy để chỉ giữ những con số thuận lợi.')
            doc.add_heading('Nguồn số liệu',2)
            doc.add_paragraph('deliverables/research/run/scenarios.csv; evaluation/metrics.csv; replay/comparison.json. Báo cáo đầy đủ có khoảng Monte Carlo và giới hạn ngoại suy N20/50/100 dưới dải train 150–1392 địa chỉ.')
    out=ROOT/'deliverables/Kich-ban-thuyet-trinh-5-phut-DAO.docx';doc.save(out)
    payload={'members':MEMBERS,'sections':[{'title':x[0],'time':x[1],'seconds':x[2],'speech':x[3]} for x in SECTIONS]}
    metadata = ROOT/'deliverables/research-supplement/presentation-script.json'
    metadata.parent.mkdir(parents=True, exist_ok=True)
    metadata.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    print(out)
    print('Spoken whitespace units',sum(len(x[3].split()) for x in SECTIONS),'Budget seconds',sum(x[2] for x in SECTIONS))

if __name__=='__main__':build()
