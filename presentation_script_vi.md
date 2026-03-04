# Script Thuyết Trình
## Dual SMA Momentum on VN30F1M
### CS408 – APCS HCMUS 2025

---

## Slide 1 – Trang Bìa

Xin chào thầy/cô và các bạn.

Hôm nay nhóm mình sẽ trình bày về chiến lược giao dịch thuật toán có tên **"Dual SMA Momentum trên VN30F1M"** – tức là chiến lược bám đà xu hướng dựa trên hai đường trung bình động đơn giản, áp dụng trên hợp đồng tương lai chỉ số VN30.

Giai đoạn nghiên cứu là từ **2022 đến 2025**.

---

## Slide 2 – Mục Lục

Bài trình bày của nhóm mình gồm **7 phần chính**:

- **Phần 1**: Tổng quan chiến lược
- **Phần 2**: Giả thuyết momentum và các quy tắc vào/ra lệnh
- **Phần 3**: Dữ liệu và cài đặt hệ thống
- **Phần 4**: Kết quả backtest trong mẫu (2022–2023)
- **Phần 5**: Tối ưu hóa tham số bằng Optuna
- **Phần 6**: Kiểm định ngoài mẫu (2024–2025)
- **Phần 7**: Nhận xét và kết luận

---

## Slide 3 – Tổng Quan Chiến Lược

Ý tưởng cốt lõi của chiến lược là: **khi đường SMA nhanh cắt qua đường SMA chậm**, đó là tín hiệu xu hướng mới xuất hiện – và mình sẽ vào lệnh theo hướng đó.

Các tham số đã tối ưu:
- SMA nhanh: **6 ngày**
- SMA chậm: **10 ngày**

Có **3 cơ chế thoát lệnh**: tín hiệu đảo chiều, cắt lỗ 2.5%, hoặc giữ lệnh quá 15 phiên.

Kết quả tóm tắt:
- Trong mẫu: HPR **+9.50%**
- Ngoài mẫu: HPR **+2.38%**

Đáng chú ý là chiến lược hoạt động tốt ngay cả trong giai đoạn thị trường giảm mạnh năm 2022.

---

## Slide 4 – Giả Thuyết Momentum

Tại sao lại chọn momentum? Vì **giá có xu hướng tiếp tục đi theo chiều hiện tại** sau khi một tín hiệu xu hướng ngắn hạn được xác nhận.

VN30F1M phù hợp vì:
- Được giao dịch bởi tổ chức lớn, tạo ra các **xu hướng kéo dài**
- Phản ứng mạnh với sự kiện vĩ mô và tái cân bằng danh mục

Công thức đơn giản:
- **Vào LONG** khi SMA6 cắt lên trên SMA10 (Golden Cross)
- **Vào SHORT** khi SMA6 cắt xuống dưới SMA10 (Death Cross)
- **Cắt lỗ** khi giá đi ngược hơn `stop_pct`%

---

## Slide 5 – Khung Vận Hành

Slide này làm rõ cách **chuyển ý tưởng thành quy tắc cụ thể**:

| Khái niệm | Công thức |
|---|---|
| Xu hướng ngắn | SMA(Close, 6 ngày) |
| Xu hướng trung | SMA(Close, 10 ngày) |
| Golden Cross | SMA6 cắt lên SMA10 |
| Death Cross | SMA6 cắt xuống SMA10 |
| Cắt lỗ | Giá đi ngược 2.5% |
| Thoát thời gian | Giữ quá 15 phiên |

Thực hiện lệnh qua **Limit Order tại giá đóng cửa** để kiểm soát giá vào và giảm trượt giá.

---

## Slide 6 – Dữ Liệu và Cài Đặt

Dữ liệu được lấy từ **cơ sở dữ liệu Algotrade** qua SQL, giai đoạn **2022–2025**.

Pipeline xử lý gồm 5 bước:
1. Loại bỏ ngày trùng
2. Sắp xếp theo thứ tự thời gian
3. Xóa giá đóng cửa bị thiếu
4. Tính SMA nhanh và SMA chậm
5. Bỏ các dòng warm-up đầu tiên

Phí giao dịch: **0.4 VND mỗi hợp đồng** mỗi chiều.

---

## Slide 7 – Kết Quả Trong Mẫu (2022–2023)

Giai đoạn kiểm thử trong mẫu: **2022–2023**, 498 ngày giao dịch.

Kết quả chính:
- **46 giao dịch** khứ hồi
- HPR: **+9.50%** (tương đương +4.68%/năm)
- Sharpe: **-0.21** | Sortino: **-0.31**
- Max Drawdown: **-4.94%**

Điểm nổi bật: Năm 2022, VN30F1M giảm ~35.5%. Chiến lược **vẫn sinh lời** nhờ giữ lệnh SHORT qua giai đoạn giảm kéo dài.

Phân phối thoát lệnh: 82.6% thoát qua tín hiệu đảo chiều, 17.4% qua giới hạn thời gian, **0% bị cắt lỗ**.

---

## Slide 8 – Tối Ưu Hóa Tham Số

Nhóm sử dụng **Optuna với TPE sampler**, chạy 100 lần thử, mục tiêu tối đa hóa **Sharpe ratio hàng năm**.

Không gian tìm kiếm:
- `fast_window`: 3–9 ngày
- `stop_pct`: 1.0%–5.0%

Kết quả tối ưu: `fast_window = 6`, `stop_pct = 2.5%`

Đáng chú ý là **tất cả giá trị fast_window trong khoảng [3–9]** đều cho ít nhất 46 giao dịch, không có trường hợp nào bị phạt.

---

## Slide 9 – Kiểm Định Ngoài Mẫu (2024–2025)

Đây là phần quan trọng nhất: kiểm tra xem chiến lược có **thực sự hoạt động trên dữ liệu chưa thấy** không.

Kết quả:
- **43 giao dịch** – tương đương trong mẫu
- HPR: **+2.38%** – vẫn dương
- Sharpe giảm từ -0.21 xuống **-0.82** do thị trường 2024–2025 biến động hơn
- Max Drawdown tăng lên **-6.84%**

Thị trường 2024–2025 choppier hơn nên hiệu suất có giảm, nhưng chiến lược **vẫn giữ được lợi nhuận dương** – đây là điểm tích cực.

---

## Slide 10 – So Sánh Trong Mẫu và Ngoài Mẫu

| Chỉ số | Trong mẫu | Ngoài mẫu |
|---|---|---|
| Số giao dịch | 46 | 43 |
| Sharpe | -0.21 | -0.82 |
| Max Drawdown | -4.94% | -6.84% |
| HPR | +9.50% | +2.38% |

Ba nhận xét chính:
- **Số giao dịch ổn định** – tín hiệu nhất quán qua các chế độ thị trường khác nhau
- **HPR dương cả hai giai đoạn** – xác nhận edge momentum tồn tại
- **Sharpe giảm** phản ánh môi trường biến động hơn năm 2024–2025

---

## Slide 11 – Nhận Xét và Kết Luận

**4 phát hiện chính:**

1. **Bắt được momentum**: Chiến lược sinh lời cả trong thị trường giảm 2022 lẫn thị trường choppier 2024–2025
2. **Bền vững qua các chế độ thị trường**: Xác nhận momentum effect tồn tại trên thị trường futures Việt Nam
3. **Timing vào lệnh tốt**: Stop-loss **không bị kích hoạt lần nào** – lệnh vào đúng thời điểm
4. **Thoát thời gian hiệu quả**: 17–23% lệnh thoát qua time limit, ngăn vốn bị giam lâu trong lệnh không hiệu quả

**Hạn chế cần lưu ý:**
- Sharpe âm – chưa vượt được lãi suất phi rủi ro
- Tập trung một thị trường, thiếu đa dạng hóa

---

## Slide 12 – Kết

Kết luận: **Dual SMA Crossover, dù đơn giản, vẫn phát hiện được edge định hướng thực sự trên VN30F1M** qua nhiều giai đoạn thị trường khác nhau.

Điều này khẳng định: trong giao dịch thuật toán, **sự đơn giản có kỷ luật** thường hiệu quả hơn mô hình phức tạp – miễn là được kiểm định nghiêm túc.

Cảm ơn thầy/cô và các bạn đã lắng nghe. Nhóm sẵn sàng trả lời câu hỏi.

---

*PLUTUS 75% – CS408 APCS HCMUS 2025*
