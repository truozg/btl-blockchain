"""Build the written report and student guide from the completed research package."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dao_abm.artifacts import verify_run, verify_package
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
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
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run('Trang ').font.size = Pt(9)
    page = OxmlElement('w:fldSimple')
    page.set(qn('w:instr'), 'PAGE')
    footer._p.append(page)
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
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    doc.add_paragraph()


def heading(doc, text, level=1):
    doc.add_heading(text, level)


def picture(doc, package, name, caption):
    doc.add_picture(str(package / 'figures' / name), width=Cm(12 if name == 'abm-validation.png' else 16.7))
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    doc.add_paragraph(caption, 'Caption')


def draw_gas(package, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows = read_csv(package / 'anvil-current/gas.csv')
    quarter = [r for r in rows if r['profile'] == 'quarter_turnout']
    fig, axes = plt.subplots(1, 2, figsize=(10.7, 4), layout='constrained')
    n = [int(r['n']) for r in quarter]
    axes[0].plot(n, [float(r['deploy_gas']) / 1e6 for r in quarter], 'o-', label='Triển khai')
    axes[0].plot(n, [float(r['proposal_total_gas']) / 1e6 for r in quarter], 'o-', label='Đề xuất khoảng 25% tham gia')
    axes[0].set(ylabel='Triệu Gas', title='Chi phí theo quy mô')
    for profile, label in [('quarter_turnout', 'Khoảng 25% tham gia'), ('below_quorum', 'Khoảng 10% tham gia')]:
        data = [r for r in rows if r['profile'] == profile]
        axes[1].plot([int(r['n']) for r in data], [float(r['vote_mean_gas']) / 1000 for r in data], 'o-', label=label)
    axes[1].set(ylabel='Nghìn Gas mỗi phiếu', title='Gas trung bình mỗi phiếu')
    for ax in axes:
        ax.set_xlabel('Số thành viên N')
        ax.legend(fontsize=7)
        ax.grid(alpha=.25)
    path = out / 'gas-anvil.png'
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return path


def build(package, out):
    verify_package(package)
    manifest = verify_run(package / 'run')
    # The interpretation is frozen with this study. A new run needs a reviewed narrative.
    expected = 'b6233fd97f5cd3f78eeed1c72e8dce91ade92172200d23e82d43d6cfdf75a336'
    if hashlib.sha256((package / 'run/manifest.json').read_bytes()).hexdigest() != expected:
        raise ValueError('Review the narrative before building this report from a different run')
    primary = manifest['primary_design']
    selected = manifest['selections'][primary]
    model_name = selected['selected']
    audit = json.loads((package / 'audit/quality.json').read_text(encoding='utf-8'))
    quality = audit['windows'][str(selected['window'])]
    review = json.loads((package / 'proposal-review.json').read_text(encoding='utf-8'))
    metrics = [r for r in read_csv(package / 'evaluation/metrics.csv') if r['design_id'] == primary]
    test_metrics = {r['model']: r for r in metrics if r['stage'] == 'test'}
    validation_metrics = {r['model']: r for r in metrics if r['stage'] == 'validation'}
    rows = [r for r in read_csv(package / 'run/scenarios.csv') if r['design_id'] == primary]
    main = [r for r in rows if r['model'] == model_name and r['threshold_bp'] == '2000']
    low, high = main[0], main[-1]
    contrasts = {r['metric']: r for r in read_csv(package / 'evaluation/size_contrasts.csv')
                 if r['design_id'] == primary and r['model'] == model_name and r['threshold_bp'] == '2000'}
    replay = json.loads((package / 'replay/comparison.json').read_text())
    split = {name: len(ids) for name, ids in selected['split_ids'].items()}
    n_range = selected['train_n']
    percent = lambda value: f'{float(value) * 100:.2f}'.replace('.', ',')
    out.mkdir(parents=True, exist_ok=True)
    gas_image = package / 'figures/gas-anvil.png'
    if not gas_image.exists():
        gas_image = draw_gas(package, out)
    doc = setup('Khảo sát ảnh hưởng của quy mô tổ chức phi tập trung')
    doc.add_paragraph('Chủ đề 4 · Mô phỏng ABM trên các đề xuất ENS được tài liệu chính thức liên kết', 'Subtitle')
    doc.add_paragraph('Kỳ đích 2024–2025, lịch sử từ 2023. Lượt nghiên cứu ngày 27/11/2026.')
    doc.add_paragraph('Tóm tắt').runs[0].bold = True
    doc.add_paragraph(f"Nghiên cứu dùng ABM M0/M1 để khảo sát tỷ lệ tham gia, độ dao động và khả năng đạt ngưỡng khi thay số tác nhân. Mẫu có {audit['proposal_total_history_and_target']} đề xuất lịch sử và đích được liên kết trong kho tài liệu ENS, với {format(audit['valid_vote_rows_history_and_target'], ',').replace(',', '.')} bản ghi phiếu. Có {audit['target_proposals']} đề xuất đích. Chia thời gian cho {split['train']} train, {split['validation']} validation và {split['test']} test.")
    doc.add_paragraph(f"Validation chọn {model_name}. MAE test của {model_name} là {percent(test_metrics[model_name]['mae'])} điểm phần trăm, so với baseline {percent(test_metrics['baseline']['mae'])}. M0 có MAE test {percent(test_metrics['M0']['mae'])}. Nhóm giữ lựa chọn đã khóa trước test và công khai cả hai mô hình. Mẫu test nhỏ nên kết luận dự báo có giới hạn.")
    doc.add_paragraph(f"Ở cấu hình chính, tỷ lệ trung bình {model_name} quanh {percent(high['mean_turnout'])}%, SD giảm từ {percent(low['sd_turnout'])} xuống {percent(high['sd_turnout'])} điểm phần trăm khi N tăng 20 lên 1000. Khả năng đạt ngưỡng phụ thuộc vị trí ngưỡng so với mức tham gia kỳ vọng. Một vector ABM được phát lại trên Anvil và đối chiếu khớp với Solidity.")
    heading(doc, '1. Mô tả giới thiệu bài toán')
    doc.add_paragraph('Bài tập hỏi khi giữ phân bố hoạt động và luật quyết định cố định, tăng số tác nhân làm thay đổi mức tham gia trung bình, độ dao động và khả năng đạt ngưỡng thế nào. Câu hỏi phụ là tỷ lệ đã tham gia ở kỳ trước có giúp dự báo tốt hơn không. Đơn vị kỹ thuật là địa chỉ ví, một người có thể có nhiều ví và một ví có thể đại diện nhiều người.')
    table(doc, ['Khái niệm', 'Cách đo'], [('Tập lịch sử H', 'Địa chỉ có phiếu ở các đề xuất đã đóng trước mốc mở S'), ('Hoạt động a(i)', 'Số đề xuất lịch sử có phiếu chia số cơ hội quan sát'), ('Tỷ lệ tham gia', 'Địa chỉ trong H có phiếu ở đề xuất đích chia |H|'), ('Ngưỡng nghiên cứu', 'ceil(qN) địa chỉ, q bằng 10%, 20%, 30%')])
    doc.add_page_break()
    heading(doc, '2. Phương pháp sử dụng')
    heading(doc, '2.1 Cơ sở lý thuyết của phương pháp', 2)
    doc.add_paragraph('Mô hình dựa trên tác nhân (Agent-Based Modeling, ABM) mô tả từng địa chỉ và suy ra kết quả tập thể từ quyết định của từng địa chỉ. Dự án dùng Python và Mesa để triển khai, đồng thời dùng ODD (Overview, Design Concepts, Details) để mô tả mục tiêu, trạng thái và quy trình cập nhật.')
    doc.add_paragraph('M0 dùng h(i,t)=sigmoid[α(t)+β₁a(i)]. M1 thêm β₂F(t−1). Sigmoid(z)=1/(1+exp(−z)). h là xác suất trong kỳ với điều kiện tác nhân chưa tham gia trước đó. Mỗi tác nhân có tối đa một sự kiện tham gia. Hệ số được fit bằng logistic hazard với log-loss có phạt L2.')
    doc.add_paragraph('M0 cho phép đối chiếu giải tích. Nếu pᵢ là xác suất tham gia cuối kỳ của tác nhân i, phương sai của tỷ lệ với hồ sơ cố định là tổng pᵢ(1−pᵢ)/N². Khi lấy hồ sơ độc lập từ cùng phân bố, phương sai bằng p̄(1−p̄)/N, với p̄ là xác suất tham gia trung bình. Tăng N vì thế có thể giảm dao động khi hành vi giữ nguyên.')
    heading(doc, '2.2 Điều kiện ban đầu', 2)
    doc.add_paragraph('Mỗi tác nhân bắt đầu với hồ sơ hoạt động a(i), trạng thái chưa bỏ phiếu và kỳ bỏ phiếu chưa xác định. Tỷ lệ tham gia tích lũy ban đầu F(0)=0. Mô hình chia thời hạn thành B khoảng bằng nhau. Ở đầu mỗi khoảng, tác nhân đủ điều kiện tham gia dùng trạng thái cuối khoảng trước. Mọi phiếu mới được ghi đồng thời vào cuối khoảng và mỗi tác nhân có tối đa một sự kiện tham gia.')
    doc.add_paragraph('Khi kiểm định một đề xuất, mô hình lấy hồ sơ hoạt động từ tập H trước giờ mở. Khi đổi N trong kịch bản, mã lấy mẫu có hoàn lại từ hồ sơ ở tập hiệu chỉnh, giữ phân bố hồ sơ và quy tắc quyết định cố định.')
    heading(doc, '2.3 Các tham số', 2)
    table(doc, ['Tham số', 'Giá trị'], [('N', '20, 50, 100, 250, 500, 1000'), ('W', '180 ngày chính, 90 và 60 để kiểm độ nhạy'), ('B', '12 chính, 6 và 24 kiểm độ nhạy'), ('q', '10%, 20%, 30% theo số địa chỉ'), ('Lặp và seed', '1000 lượt mỗi cấu hình; seed gốc 20251125'), ('L2', '1.0, ghim trước fit')])
    coef = selected['coefficients']['M1']
    doc.add_paragraph(f"Trong M1 cấu hình chính, β₁={coef[selected['bins']]:.3f}, β₂={coef[-1]:.3f}. Các α theo kỳ được lưu đầy đủ trong manifest. Hệ số tín hiệu tập thể có ý nghĩa dự báo và có thể hấp thụ dị biệt đề xuất; chưa chứng minh ảnh hưởng xã hội có tính nhân quả. Mô hình chưa sinh lựa chọn thuận/chống và chưa mô tả học trực tuyến.")
    doc.add_page_break()
    heading(doc, '2.4 Nguồn dữ liệu và tiêu chí chọn mẫu', 2)
    doc.add_paragraph('Rà soát ban đầu trên toàn bộ bản ghi đóng của gnosis.eth phát hiện 14/37 đề xuất đích có hai nhãn tiêu đề quảng bá lặp lại. Chúng xuất hiện 6 lần trong train, 2 trong validation, 6 trong phần purge và không xuất hiện trong test. Vì thành phần đề xuất khác nhau, sai số dự báo của lượt đó không thể được quy riêng cho thay đổi hành vi. Lượt Gnosis được giữ riêng làm hồ sơ thăm dò và kiểm toán.')
    doc.add_paragraph('Mẫu chính chuyển sang ENS theo một quy tắc chốt trước fit ENS. Một đề xuất được đưa vào khi chính ID Snapshot của nó có liên kết trong kho ensdomains/docs đã ghim commit. Quy tắc áp dụng cùng lúc cho lịch sử và đề xuất đích. Bản ghi không có liên kết được giữ trong raw và loại khỏi quần thể nghiên cứu này; việc đó chưa xác định chúng là spam. Bộ source-documents.zip giữ tài liệu đối chiếu.')
    doc.add_paragraph(f"Tổng raw có {len(review['included']) + len(review['excluded'])} đề xuất, trong đó {len(review['included'])} có liên kết và {len(review['excluded'])} chưa có liên kết trong kho tài liệu được kiểm. Kỳ đích mở rộng sang 2024–2025 và dùng 2023 làm lịch sử để có đủ mẫu thời gian. Chọn W={selected['window']} ngày trước fit vì W90 có năm H rỗng, còn W180 có đầy đủ H cho cả {audit['target_proposals']} đề xuất đích.")
    doc.add_paragraph(f"Có {quality['total_outside_votes']}/{quality['total_reported_votes']} phiếu ở đề xuất đích nằm ngoài H, khoảng {100 * quality['total_outside_votes']/quality['total_reported_votes']:.2f}%. Mô hình phản ánh việc quay lại của nhóm từng hoạt động. Toàn bộ {format(audit['valid_vote_rows_history_and_target'], ',').replace(',', '.')} bản ghi được chọn có trạng thái sức nặng final, nhưng bài vẫn dùng số địa chỉ thay cho trọng số quản trị.")
    picture(doc, package, 'data-coverage.png', 'Hình 1. Độ phủ và quy mô của tập lịch sử trong mẫu ENS đã đối chiếu tài liệu.')
    heading(doc, '2.5 Hiệu chỉnh và thiết kế kiểm định', 2)
    doc.add_paragraph('Snapshot có thể lưu phiếu sửa cuối cùng. Nghiên cứu dùng thời điểm bản ghi phiếu còn lưu. Tỷ lệ cuối kỳ và xác suất đạt ngưỡng là chỉ số chính. Chỉ số thời gian có vai trò phụ vì dữ liệu chưa cho biết đầy đủ thời điểm tham gia lần đầu.')
    doc.add_paragraph(f"Mốc chia gần 60/20/20 được xác định trước khi purge, giữ các đề xuất mở cùng lúc trong một phần. Loại nhãn chưa kết thúc tại mốc chia. Cấu hình chính có {split['train']}/{split['validation']}/{split['test']} đề xuất. Các cửa sổ khác dùng cùng mốc, ghi riêng các H rỗng. So sánh trực tiếp độ nhạy dự báo trên giao ID hợp lệ.")
    doc.add_paragraph('Chọn M0/M1 bằng MAE tỷ lệ cuối kỳ trên validation, sau đó Brier ngưỡng 20%, hòa chọn M0. Dự báo đối chứng (baseline) dùng tỷ lệ trung bình của tập hiệu chỉnh. MAE là sai số tuyệt đối trung bình trên các đề xuất. Brier là trung bình bình phương chênh lệch giữa xác suất đạt ngưỡng và kết quả đạt hay dưới ngưỡng.')
    doc.add_paragraph('Lấy hồ sơ từ các cặp địa chỉ–đề xuất train và giữ phân bố cố định khi đổi N. Cách này cho proposal đông địa chỉ nhiều trọng số hơn. Kiểm bổ sung lấy mẫu cân bằng proposal cho thấy kết luận nhạy với lựa chọn nào. SD giữa lượt, phân vị mô phỏng, MCSE và khoảng Wilson được ghi riêng. Chênh lệch SD có sai số Monte Carlo ước lượng từ các cặp lượt ghép seed.')
    doc.add_page_break()
    heading(doc, '3. Kết quả và thảo luận')
    heading(doc, '3.1 Kiểm định độc lập theo thời gian', 2)
    table(doc, ['Phương pháp', 'MAE validation điểm %', 'MAE test điểm %', 'MAE quỹ đạo test điểm %'], [(name, percent(validation_metrics[name]['mae']), percent(test_metrics[name]['mae']), percent(test_metrics[name]['path_mae']) if test_metrics[name]['path_mae'] else 'Không áp dụng') for name in ('baseline', 'M0', 'M1')])
    doc.add_paragraph(f"Validation chọn {model_name}. Trên test, M0 có MAE thấp hơn M1; lựa chọn chính vẫn giữ theo validation để tránh chọn lại bằng test. Cả hai có MAE thấp hơn baseline trong mẫu này. Sáu đề xuất test cùng đạt cả ba ngưỡng, nên Brier thấp ở ngưỡng dễ đạt chưa kiểm tra được khả năng nhận diện trường hợp không đạt.")
    doc.add_paragraph('Sai số của từng proposal được lưu trong run/test.csv, còn baseline.csv chứa dự báo đối chứng tương ứng. Mẫu test chỉ có sáu đề xuất và có thời điểm mở trùng nhau; khoảng Monte Carlo của mô phỏng chưa bao gồm đầy đủ bất định dữ liệu hoặc hệ số. Báo cáo không dùng bootstrap trên mẫu nhỏ này.')
    picture(doc, package, 'abm-validation.png', 'Hình 2. Dự báo cuối kỳ và tỷ lệ quan sát trên test. Đường chéo biểu diễn dự báo bằng quan sát.')
    doc.add_page_break()
    heading(doc, '3.2 Ảnh hưởng của quy mô', 2)
    table(doc, ['N', f'TB {model_name} %', 'SD điểm %', 'P đạt q20%'], [(r['n'], percent(r['mean_turnout']), percent(r['sd_turnout']), f"{float(r['quorum_probability']):.3f}") for r in main])
    difference = contrasts['turnout']
    sd_difference = contrasts['turnout_sd']
    doc.add_paragraph(f"Trung bình {model_name} từ {percent(low['mean_turnout'])}% tại N20 đến {percent(high['mean_turnout'])}% tại N1000. Chênh lệch {percent(difference['difference'])} điểm phần trăm, khoảng Monte Carlo xấp xỉ 95% [{percent(difference['mc_ci_low'])}; {percent(difference['mc_ci_high'])}]. Mức thay đổi nhỏ so với độ dao động ở N thấp.")
    doc.add_paragraph(f"SD giảm từ {percent(low['sd_turnout'])} xuống {percent(high['sd_turnout'])} điểm phần trăm, khoảng {float(low['sd_turnout'])/float(high['sd_turnout']):.1f} lần. Chênh lệch SD có khoảng Monte Carlo [{percent(sd_difference['mc_ci_low'])}; {percent(sd_difference['mc_ci_high'])}] điểm phần trăm. M0 cũng thể hiện giảm dao động, phù hợp với đối chứng giải tích.")
    picture(doc, package, 'abm-variation.png', 'Hình 3. SD giữa các lượt và trung bình với khoảng Monte Carlo có điều kiện trên hệ số fit.')
    doc.add_page_break()
    heading(doc, '3.3 Ngưỡng và cách diễn giải', 2)
    threshold_rows = []
    for bp in (1000, 2000, 3000):
        ends = [next(r for r in rows if r['model'] == model_name and r['threshold_bp'] == str(bp) and r['n'] == n) for n in ('20', '1000')]
        threshold_rows.append((f'{bp//100}%', f"{float(ends[0]['quorum_probability']):.3f}", f"{float(ends[1]['quorum_probability']):.3f}"))
    table(doc, ['q', 'P đạt tại N20', 'P đạt tại N1000'], threshold_rows)
    doc.add_paragraph('Khi ngưỡng thấp hơn mức tham gia kỳ vọng, giảm dao động thường giúp vượt ngưỡng đều hơn. Khi ngưỡng cao hơn kỳ vọng, giảm dao động làm cơ hội vượt nó ít đi. Ước lượng 0 ở q30% tại N1000 có nghĩa không có lượt đạt trong 1000 lượt đã chạy, còn khoảng Wilson vẫn thể hiện bất định. Ceil(qN) cũng tạo hiệu ứng bậc thang ở N nhỏ.')
    doc.add_paragraph(f"Ở ngưỡng 20%, thời gian giới hạn trung bình tăng từ {percent(low['restricted_mean_time_fraction'])}% lên {percent(high['restricted_mean_time_fraction'])}% thời hạn khi N tăng từ 20 lên 1.000. Chỉ số tính ở cuối kỳ đầu tiên đạt ngưỡng và gán hết thời hạn cho lượt chưa đạt. Trong mô phỏng này, tỷ lệ đạt ngưỡng cao hơn có thể đi cùng thời điểm đạt trung bình muộn hơn. Kết quả dùng thời điểm phiếu Snapshot còn lưu.")
    picture(doc, package, 'abm-thresholds.png', 'Hình 4. Ba ngưỡng nghiên cứu với khoảng Wilson 95% cho xác suất ước lượng.')
    doc.add_page_break()
    heading(doc, '3.4 Độ nhạy và phạm vi áp dụng', 2)
    import pandas as pd
    from scripts.plot_abm import draw_sensitivity
    sensitivity_dir = out / 'research-supplement' / 'figures'
    sensitivity_dir.mkdir(parents=True, exist_ok=True)
    draw_sensitivity(pd.read_csv(package / 'run/scenarios.csv'), manifest['config'], sensitivity_dir)
    doc.add_picture(str(sensitivity_dir / 'abm-sensitivity-m1.png'), width=Cm(16.7))
    doc.add_paragraph('Hình 5. Độ nhạy M1 theo cửa sổ, số bước và cách lấy hồ sơ; dữ liệu từ lượt nghiên cứu đã khóa.', 'Caption')
    sensitivity = [r for r in read_csv(package / 'run/scenarios.csv') if r['model'] == 'M1' and r['n'] == '1000' and r['threshold_bp'] == '3000']
    table(doc, ['Thiết kế', 'TB M1 tại N1000', 'P đạt ngưỡng 30%'], [(r['design_id'], percent(r['mean_turnout']) + '%', f"{float(r['quorum_probability']):.3f}") for r in sensitivity])
    doc.add_paragraph('M1 tại N1000 có trung bình 23,86% với W180, nhưng 48,72% với W90 và 54,14% với W60. Ở W90/60, xác suất đạt ngưỡng 30% tăng nhẹ theo N và đạt 1000/1000 lượt tại N1000, trái chiều cấu hình chính. Đổi W đồng thời đổi quần thể H và phân bố hoạt động; các tỷ lệ không đo cùng một quần thể. Vì vậy, khoảng 24% và chiều giảm của ngưỡng 30% chỉ thuộc cấu hình W180 chính. Bảng giữ M1 để so cùng mô hình, kể cả B24 nơi validation chọn M0.')
    doc.add_paragraph('W90 và W60 có H rỗng ở một số proposal, nên tập đánh giá nhỏ hơn. Bảng common_test_metrics.csv so sánh trên giao ID. Thay W đổi cả mẫu số, hồ sơ và tỷ lệ hoạt động, nên không diễn giải chênh lệch mức tuyệt đối như một tác động nhân quả. Khi B=24, validation chọn M0, còn các thiết kế khác chọn M1, cho thấy lựa chọn mô hình có độ nhạy với thiết kế thời gian.')
    doc.add_paragraph(f"Quy mô train chính nằm trong {n_range['min']}–{n_range['max']} địa chỉ, trung vị {n_range['median']:.0f}. N20/50/100 là ngoại suy về nhóm nhỏ, còn N250/500/1000 nằm trong khoảng quy mô quan sát. Mô hình giữ luật hành vi cố định, chưa cho N làm đổi chi phí phối hợp hoặc động cơ. Kết luận về quy mô áp dụng trong cơ chế này.")
    doc.add_paragraph('Mẫu chỉ bao phủ đề xuất được tài liệu ENS liên kết và các địa chỉ quay lại. Các loại ballot có thể khác nhau nhưng đều có sự kiện tham gia theo địa chỉ. Bài chưa dùng lựa chọn để đánh giá chất lượng quyết định, tính đại diện, tập trung quyền lực hoặc quy mô tối ưu. Dữ liệu một DAO và sáu proposal test chưa đủ để khái quát cho mọi DAO.')
    doc.add_page_break()
    heading(doc, '3.5 Thực thi Blockchain', 2)
    result = replay['python_result']
    doc.add_paragraph(f"Một lượt {model_name} N={replay['n']} có {replay['vote_count']} tác nhân tham gia. Python và Solidity cùng ghi yes={result[0]}, no={result[1]}, quorum={bool(result[2])}, passed={bool(result[3])}, finalized={bool(result[4])}. Ngưỡng 20% cần 4 phiếu. Yes/no được gán bằng kịch bản riêng vì ABM chỉ sinh việc tham gia. Các receipt nối về checksum manifest nguồn.")
    doc.add_paragraph('Benchmark local đã chạy lại trên Windows cho 12 kịch bản, có 701 receipt thành công. Compiler Solidity 0.8.30 được đối chiếu SHA-256 chính thức, Anvil/Foundry 1.5.1 và hardfork Prague. Gas triển khai tăng từ 931.858 tại N20 lên 23.597.515 tại N1000 do constructor ghi từng thành viên. Hàm vote dùng mapping và bộ đếm. Gas mỗi phiếu còn phụ thuộc trạng thái lưu trữ và lựa chọn phiếu.')
    doc.add_picture(str(gas_image), width=Cm(16.7))
    doc.add_paragraph('Hình 6. Gas được vẽ lại từ anvil-current/gas.csv trong gói nghiên cứu đã kiểm checksum.', 'Caption')
    heading(doc, '4. Kết luận')
    doc.add_paragraph('Trong cấu hình chính M1 với lịch sử 180 ngày, giữ nguyên luật hành vi và phân bố hoạt động rồi tăng N từ 20 lên 1000 làm giảm rõ độ dao động của tỷ lệ tham gia. Trung bình nằm quanh 24%; khoảng Monte Carlo của chênh lệch trung bình còn chứa 0, nên chưa có bằng chứng rõ mức trung bình thay đổi, cũng không chứng minh hai mức hoàn toàn bằng nhau. Xác suất đạt ngưỡng 20% tăng, còn ngưỡng 30% giảm do kết quả tập trung quanh mức kỳ vọng của cấu hình này.')
    doc.add_paragraph('Hiệu ứng giảm dao động phản ánh quy mô hữu hạn trong luật đã xây dựng; với M0 có thể đối chiếu bằng công thức. Mức tuyệt đối nhạy với cửa sổ lịch sử. Mô hình chưa để N làm thay đổi động cơ, chi phí phối hợp hoặc mạng quan hệ, nên chưa xác định tác động nhân quả của quy mô lên DAO thực tế. Các khoảng mô phỏng có điều kiện trên hệ số fit, không phải khoảng dự báo đầy đủ cho một DAO ngoài đời.')
    doc.add_paragraph(f"Mô hình {model_name} được chọn trước test và có MAE thấp hơn baseline trong mẫu ENS được kiểm, nhưng M0 tốt hơn M1 trên test. Bài công khai sự khác biệt này và giới hạn do mẫu nhỏ, nhãn ngưỡng một phía, timestamp phiếu sửa và bất định hệ số. Kết quả không xác định quy mô tối ưu hay tác động nhân quả của quy mô lên một DAO thực tế.")
    doc.add_page_break()
    heading(doc, 'Phụ lục kiểm chứng', 2)
    doc.add_paragraph('raw.zip giữ nguyên phản hồi API. proposal-review.json nối ID Snapshot với tài liệu chính thức và source-documents.zip giữ các tệp đối chiếu. processed, run, evaluation, audit, figures, replay và anvil-current chứa bảng, hệ số, seed và receipt. package.json và manifest kiểm checksum. Git giữ nguyên byte của bằng chứng để tránh lỗi CRLF/LF khi clone khác nền tảng.')
    doc.add_paragraph('Lượt Gnosis ở deliverables/research-gnosis-space-audit là thăm dò toàn bộ bản ghi đóng của space. docs/gnosis-content-audit.json lưu phân bố các nhãn tiêu đề quảng bá theo split. Lượt này được giữ để kiểm toán quyết định đổi dữ liệu, không dùng làm kết quả quản trị ENS.')
    table(doc, ['Điểm bổ sung', 'Bằng chứng'], [('Mô hình có đối chứng', 'M0 giải tích, M1 phản hồi, baseline và test thời gian'), ('Chất lượng dữ liệu', 'Quy tắc ID trong tài liệu chính thức trước fit, raw/checksum'), ('Thực nghiệm', '6 thiết kế × 2 mô hình × 6 N × 1000 lượt; 3 q từ cùng quỹ đạo'), ('Blockchain', '9 test Forge, 256 mẫu fuzz, replay và benchmark có receipt'), ('Tái lập', 'Kiểm Git blob, nguồn dữ liệu, manifest và demo offline')])
    doc.add_paragraph('AI hỗ trợ mã và tài liệu. Rà soát đã phát hiện dữ liệu tiêu đề quảng bá ở mẫu đầu, lỗi checksum do đổi dòng Git và giới hạn dòng lệnh Windows. Lượt chỉnh ngày 28/11/2026 bổ sung độ nhạy M1 và chặn so sánh theo khoảng cố định với các lượt dừng sớm hoặc thiếu cặp. Gói nghiên cứu gốc không đổi; các bảng và hình bổ sung được lưu riêng trong research-supplement.')
    heading(doc, 'Tài liệu tham khảo', 2)
    for ref in ['ENS documentation, ensdomains/docs commit f3d1708ee21f84c0f075cd86351ee5a40d0f0f8f, các liên kết cụ thể trong proposal-review.json.', 'Snapshot API, https://docs.snapshot.box/tools/api, truy cập 27/11/2026.', 'Grimm và cộng sự, 2020, ODD protocol, DOI 10.18564/jasss.4259 và https://www.jasss.org/23/2/7/S7-ODD.pdf.', 'Mesa v3.3.1, https://github.com/mesa/mesa/tree/v3.3.1. DAO Ecosystem Census, https://github.com/Grasia/dao-ecosystem-census, tham khảo thu thập.', 'Slide bài giảng B2 và ảnh hướng dẫn BTL do giảng viên cung cấp.']:
        doc.add_paragraph(ref)
    doc.save(out / 'bao-cao.docx')
    build_guide(out, model_name, test_metrics, split, low, high, n_range, replay)
    print('Built report and student guide from verified frozen ENS package')


def build_guide(out, model, metrics, split, low, high, n_range, replay):
    guide = setup('Giải thích mô hình ABM để bảo vệ bài tập lớn')
    guide.add_paragraph('Mục tiêu là tự tính ví dụ nhỏ, đọc được kết quả và giải thích giới hạn. Nguồn chính hiện là các ID Snapshot có liên kết trong tài liệu ENS chính thức.')
    heading(guide, '1 Ta đang khảo sát điều gì')
    guide.add_paragraph('Ta giữ cùng cách lấy hồ sơ hoạt động và luật quyết định, rồi đổi số tác nhân. Mỗi lượt là một proposal chia 12 khoảng. Một tác nhân là một địa chỉ từng hoạt động. Bài hỏi mức tham gia, độ dao động và khả năng đạt ngưỡng thay đổi thế nào khi quy mô tăng.')
    heading(guide, '2 Tự tính H và hoạt động')
    guide.add_paragraph('Ví dụ có bốn proposal đã đóng trong 180 ngày. A tham gia bốn, B ba, C hai, D và E mỗi người một. H có năm địa chỉ. a lần lượt là 1; 0,75; 0,5; 0,25; 0,25. Nếu proposal đích có A và C quay lại, tỷ lệ của H là 2/5=40%. Người mới F được ghi ngoài H. Mẫu số được định trước khi proposal đích mở.')
    heading(guide, '3 Một kỳ cập nhật bằng số')
    guide.add_paragraph('Đặt α=−2, β₁=1, β₂=1 chỉ để minh họa, khác hệ số fit. Kỳ đầu F=0. A có điểm −1 nên xác suất khoảng 26,9%. C có điểm −1,5 nên xác suất khoảng 18,2%. Sinh U trong [0,1], nếu U nhỏ hơn xác suất thì tham gia. Sau kỳ đầu, giả sử A và C tham gia, F=0,4. M1 cộng 0,4 vào điểm của những người còn lại ở kỳ sau.')
    guide.add_paragraph('Mọi người cùng nhìn F cuối kỳ trước, sau đó mới cập nhật đồng thời. A và C không bỏ phiếu lần hai. Bạn hãy giải thích vì sao thứ tự tên trong danh sách không được làm thay đổi tín hiệu trong cùng kỳ.')
    heading(guide, '4 Vì sao đổi dữ liệu và chọn W180')
    guide.add_paragraph('Gnosis space có bản ghi tiêu đề quảng bá, nên lấy toàn bộ space làm quản trị có thể sai phạm vi. Mẫu mới chỉ nhận ID được tài liệu ENS liên kết. W90 có một số H rỗng do khoảng cách giữa các proposal, còn W180 đủ H cho mẫu chính. Các quyết định này được chốt trước khi fit ENS. Việc không có liên kết tài liệu chưa kết luận một proposal là spam.')
    guide.add_page_break()
    heading(guide, '5 M0 và M1 giúp hiểu quy mô')
    guide.add_paragraph('M0 độc lập có điều kiện trên hồ sơ. M1 thêm tín hiệu tập thể. Giả sử mỗi người có xác suất cuối khoảng 24%, N20 dao động mạnh hơn N1000. Công thức M0 cho SD tỷ lệ gần sqrt[p(1−p)/N]. Tăng N gấp 50 thì SD giảm gần sqrt(50), khoảng 7,1 lần. M1 kiểm xem phản hồi chung làm thay đổi kết quả bao nhiêu.')
    guide.add_paragraph('Nếu ngưỡng là 20%, tập trung quanh 24% giúp đạt thường xuyên hơn. Nếu ngưỡng là 30%, tập trung dưới ngưỡng làm ít có cơ hội vượt ngưỡng hơn. Cần đọc cả trung bình, độ dao động và vị trí ngưỡng.')
    guide.add_paragraph('Mức 24% thuộc W180. M1 tại N1000 chuyển lên 48,72% với W90 và 54,14% với W60 vì đổi cửa sổ làm đổi tập địa chỉ và đặc điểm hoạt động. Khi mức điển hình nằm trên 30%, ngưỡng 30% lại dễ đạt hơn. Vì vậy không khái quát các con số W180 cho mọi DAO hoặc mọi cách định nghĩa lịch sử.')
    heading(guide, '6 Hiểu cách chọn mô hình và đọc sai số')
    guide.add_paragraph(f"Có {split['train']} proposal train để fit, {split['validation']} validation để chọn và {split['test']} test để kiểm cuối. Validation chọn {model}. MAE test baseline là {100*float(metrics['baseline']['mae']):.2f}, M0 là {100*float(metrics['M0']['mae']):.2f}, M1 là {100*float(metrics['M1']['mae']):.2f} điểm phần trăm. M0 tốt hơn M1 trên test, nhưng ta giữ lựa chọn validation để tránh chọn lại theo kết quả đã nhìn.")
    guide.add_paragraph('MAE là độ lệch tuyệt đối trung bình theo proposal. SD đo dao động giữa lượt mô phỏng, MCSE đo độ chính xác của trung bình do số lần lặp hữu hạn. Các khoảng mô phỏng chưa bao gồm đầy đủ bất định hệ số hoặc dữ liệu. Test chỉ có sáu proposal và tất cả đều đạt các ngưỡng, nên khả năng khái quát còn hạn chế.')
    heading(guide, '7 Các con số chính phải hiểu')
    table(guide, ['Chỉ số', f'{model} tại N20', f'{model} tại N1000'], [('TB tham gia', f"{100*float(low['mean_turnout']):.2f}%", f"{100*float(high['mean_turnout']):.2f}%"), ('SD tỷ lệ', f"{100*float(low['sd_turnout']):.2f} điểm %", f"{100*float(high['sd_turnout']):.2f} điểm %"), ('P đạt q20%', f"{float(low['quorum_probability']):.3f}", f"{float(high['quorum_probability']):.3f}")])
    guide.add_page_break()
    heading(guide, '8 Demo liên kết ABM và Blockchain')
    guide.add_paragraph(f"Lượt ABM N{replay['n']} tạo {replay['vote_count']} người tham gia, ngưỡng 20% cần bốn phiếu. Hợp đồng local cho cùng số phiếu và kết quả ngưỡng với Python. Yes/no được gán bằng kịch bản riêng. ABM chưa mô phỏng quan điểm hoặc chất lượng phương án.")
    guide.add_paragraph('Chạy scripts/demo.py để xem a của năm tác nhân đầu, xác suất kỳ đầu, F trễ và số người mới mỗi kỳ. Sau đó mở hình độ dao động và xác suất ngưỡng. Chỉ một lượt demo chưa thay thế cho bảng 1000 lượt mỗi cấu hình.')
    heading(guide, '9 Câu hỏi khi bảo vệ')
    for question, answer in [('Tại sao dùng ABM?', 'Vì cần mô tả dị biệt hoạt động cá thể và phản hồi, rồi xem kết quả tổng hợp. M0 có công thức để đối chiếu cách chạy.'), ('M1 chứng minh hiệu ứng đám đông chưa?', 'Chưa. Tín hiệu tập thể có thể phản ánh dị biệt proposal và chỉ được đánh giá như một biến dự báo.'), ('Tại sao test M0 tốt hơn vẫn trình bày M1?', 'Vì lựa chọn chính đã chốt trên validation. Báo cả hai để người đọc thấy độ ổn định của lựa chọn.'), ('N1000 có phải dữ liệu đã quan sát?', f"Đó là N kịch bản, trong khoảng train {n_range['min']}–{n_range['max']}. N20/50/100 là ngoại suy về nhóm nhỏ."), ('Có quy mô tối ưu chưa?', 'Chưa có hàm lợi ích/chi phí và cơ chế chất lượng quyết định để tối ưu. Bài chỉ trả lời các chỉ số đã định.'), ('Timestamp có phải lần đầu bỏ phiếu?', 'Hiện là bản ghi phiếu còn lưu. Phiếu có thể sửa, nên chỉ số thời gian có giới hạn.'), ('Ngưỡng q có phải quorum thật?', 'Đó là ngưỡng nghiên cứu theo số địa chỉ. Quorum trọng số của DAO và cơ chế thực thi được mô tả riêng.')]:
        heading(guide, question, 2)
        guide.add_paragraph(answer)
    guide.save(out / 'Giai-thich-mo-hinh-ABM-va-ket-qua-DAO.docx')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=Path('deliverables/research'))
    parser.add_argument('--out', type=Path, default=Path('deliverables'))
    args = parser.parse_args()
    build(args.package, args.out)
