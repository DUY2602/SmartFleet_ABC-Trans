# Báo Cáo Tiến Độ Dự Án SmartFleet (ABC-Trans)

Dự án này là hệ thống Quản lý Đội xe Thông minh (Smart Fleet Management System) cho công ty logistics ABC-Trans, bao gồm backend FastAPI, frontend Flask, và cơ sở dữ liệu Supabase (PostgreSQL).

Dưới đây là tổng hợp chi tiết về các phần đã được triển khai, cấu trúc API, cơ sở dữ liệu và các bước tiếp theo cần thực hiện.

---

## 1. Tổng quan Kiến trúc hiện tại
Hệ thống được tổ chức theo mô hình phân tầng rõ rệt:
- **Cơ sở dữ liệu (Database):** Supabase (PostgreSQL) quản lý thực thể qua các bảng liên kết và RPC.
- **Backend (FastAPI):** Cung cấp REST APIs, quản lý logic nghiệp vụ qua các Services, Schemas (Pydantic), và Models.
- **Frontend (Flask + Jinja2 HTML):** Giao diện web phía máy chủ (Server-side rendering), gọi APIs của Backend và render HTML an toàn (hỗ trợ CSRF, session cookie bảo mật).

---

## 2. Tiến độ chi tiết các Phân hệ (Components)

### A. Phân hệ Backend (FastAPI - `backend/app/`)
Hệ thống backend đã cấu hình toàn bộ lõi dùng chung (`core`) và hiện thực hóa logic chính cho **Phân hệ Quản lý Đơn hàng & Đánh giá (Area A1)** cùng một phần **Phân hệ Theo dõi hành trình (Tracking & Proof of Delivery)**.

1. **Shared Core (`backend/app/core/`):**
   - Cấu hình chung qua `config.py` (Pydantic Settings).
   - Quản lý mã lỗi nghiệp vụ thống nhất (`exceptions.py`) và cấu trúc phản hồi chuẩn (Response Envelope với định dạng thành công/thất bại thống nhất qua `response.py`).
   - Định nghĩa các Enums trạng thái toàn hệ thống (`enums.py`): trạng thái đơn hàng (`OrderStatus`), lớp tài khoản (`AccountClass`), loại dịch vụ (`ServiceType`), kết quả đánh giá đơn hàng (`AssessmentOutcome`), cột mốc vận chuyển (`ShipmentMilestone`), trạng thái truyền trực tiếp theo dõi (`TrackingStreamStatus`), vv.
   - Kết nối Supabase thông qua `supabase_client.py` (lazy dependency injection).

2. **Phân hệ Đơn hàng & Đánh giá (Area A1 - Đã hoàn thành):**
   - **Models (`models/order.py`):** Định nghĩa cấu trúc Customer, Branch, Order, Assessment.
   - **Schemas (`schemas/order_schema.py`):** Pydantic models để validate dữ liệu đầu vào/đầu ra của API đơn hàng.
   - **Services (`services/order_service.py`):** Hiện thực hóa toàn bộ logic nghiệp vụ bao gồm:
     - Tạo khách hàng mới và danh sách chi nhánh.
     - Tạo đơn hàng ở trạng thái `PENDING_APPROVAL`.
     - Quy trình **Đánh giá Đơn hàng tự động (Assessment)**:
       1. Nếu thiếu loại dịch vụ (`service_type`), yêu cầu làm rõ (`CLARIFICATION`).
       2. Tính tổng tải trọng của các xe khả dụng (`AVAILABLE`) tại chi nhánh gửi. Nếu thể tích yêu cầu lớn hơn tải trọng khả dụng, đơn hàng bị từ chối (`REJECTED`).
       3. Nếu đủ tải trọng, đơn hàng được duyệt (`APPROVED`) và chuyển sang trạng thái `APPROVED_PENDING_PAYMENT`.
     - Logic hoàn tất đơn hàng (`complete_order`) với điều kiện ràng buộc: Đơn hàng chỉ hoàn tất khi vận chuyển thành công (`DELIVERED`) và đã thanh toán (`PAID`).
   - **Routes (`api/order_routes.py`):** Cung cấp 8 endpoints REST đầy đủ cho A1 (xem phần API Contract dưới đây).

3. **Phân hệ Theo dõi hành trình (Tracking - Đã implement một phần logic):**
   - Đã được triển khai models, schemas và service bởi thành viên khác trong nhóm (Duy) qua PR gần nhất:
     - **Models (`models/tracking.py`):** Định nghĩa Tracking, TrackingPoint (tọa độ GPS latitude/longitude), và ProofOfDelivery (POD - chữ ký người nhận và link ảnh minh chứng).
     - **Schemas (`schemas/tracking_schema.py`):** Schemas tạo/nhận thông tin theo dõi và chứng từ giao hàng (POD).
     - **Services (`services/tracking_service.py`):** Cung cấp logic tạo tracking, thêm tọa độ GPS điểm đi, cập nhật mốc vận chuyển (milestone transition: `PICKED_UP` -> `IN_TRANSIT` -> `DELIVERED`), tạo chứng từ giao hàng POD sau khi đã giao thành công.
     - *Lưu ý:* File route `/api/v1/tracking_routes.py` hiện tại mới chỉ là khung rỗng (`router = APIRouter()`), các endpoint chưa được định nghĩa và expose trên router.

4. **Phân hệ Thanh toán (Payment) & Điều phối xe (Dispatch):**
   - Hiện tại mới chỉ có các khung router trống (`payment_routes.py`, `dispatch_routes.py`). Phần logic nghiệp vụ chưa được hiện thực hóa ở backend.

---

### B. Phân hệ Cơ sở dữ liệu (Supabase - `backend/supabase/`)
- **Schema (`schema.sql`):** Khởi tạo đầy đủ 15 bảng tích hợp cho toàn bộ luồng logistics:
  - Danh mục cốt lõi: `branches`, `customers`.
  - Quản lý đơn hàng: `orders`, `order_search_criteria`, `order_assessments`.
  - Phân hệ khác: `payments`, `shipments`, `vehicle_fleets`, `tracking_streams`, `location_points`, `proof_of_deliveries`, vv.
  - Định nghĩa các khóa ngoại, ràng buộc dữ liệu (CHECK constraints), chỉ mục (indexes), và các hàm RPC thực thi giao dịch nguyên tử như `record_order_assessment_and_update_status` và `complete_order_if_ready`.
- **Seed (`seed.sql`):** Dữ liệu mẫu chuẩn bao gồm 4 chi nhánh phát triển, 4 khách hàng mẫu, cùng danh sách phương tiện xe và tài xế để thử nghiệm lập lịch/điều phối.

---

### C. Phân hệ Frontend (Flask - `frontend/`)
Hiện thực giao diện web thân thiện, tương tác trực tiếp với Backend APIs thông qua Client trung gian:
- **API Client (`frontend/api_client.py`):** Lớp gọi HTTP phía server với cơ chế xử lý lỗi mạng, timeout và bọc envelope.
- **Routes (`frontend/order/routes.py` và `frontend/routes.py`):**
  - Điều hướng người dùng từ trang chủ vào luồng tạo đơn hàng.
  - Hỗ trợ tạo mới Khách hàng hoặc chọn Khách hàng thử nghiệm có sẵn trong database.
  - Cho phép người dùng chọn chi nhánh gửi, nhập thông tin hàng hóa (khối lượng, thể tích, loại dịch vụ).
  - Gửi yêu cầu Đánh giá Đơn hàng tự động và hiển thị kết quả chi tiết (Đã duyệt / Từ chối / Cần làm rõ lý do).
  - Trang danh sách đơn hàng gần đây với các bộ lọc tiện lợi.
- **Templates (`frontend/templates/`):** Sử dụng các file Jinja2 HTML kết hợp CSS và JS tối giản, xây dựng bố cục responsive chuẩn, biểu diễn rõ ràng trạng thái của đơn hàng bằng nhãn màu (`status_badge.html`).

---

### D. Hệ thống Kiểm thử (Testing)
Dự án có hệ thống test tự động rất đồ sộ, chia rõ làm hai phần backend và frontend:
- **Backend Tests (`backend/tests/`):** Test cấu hình, enums, exception handlers, schemas, services, API đơn hàng, sử dụng các `fakes` để mô phỏng Supabase mà không cần kết nối DB thực tế.
- **Frontend Tests (`frontend/tests/`):** Test API client, app factory, các route nghiệp vụ đơn hàng.
- **Kết quả:** Tổng cộng 131 test cases độc lập đã pass hoàn toàn (chỉ phát sinh cảnh báo Starlette TestClient deprecation từ thư viện bên ngoài).

---

## 3. Chi tiết API Contract đã hoàn thành (`/api/v1/`)

Tất cả các API thành công đều trả về JSON bọc trong envelope dạng:
```json
{
  "status": "success",
  "data": { ... },
  "message": "Operation completed",
  "error_code": null
}
```

Các API endpoints đã được cài đặt:

| Phương thức | Endpoint | Mô tả |
|---|---|---|
| `POST` | `/api/v1/customers` | Tạo mới thông tin Khách hàng |
| `GET` | `/api/v1/branches` | Lấy danh sách các Chi nhánh gửi hàng |
| `POST` | `/api/v1/orders` | Khởi tạo Đơn hàng mới (mặc định trạng thái `PENDING_APPROVAL`) |
| `GET` | `/api/v1/orders/{order_id}` | Xem chi tiết thông tin của một Đơn hàng |
| `GET` | `/api/v1/orders` | Tìm kiếm và lọc danh sách Đơn hàng theo `customer_id` hoặc trạng thái |
| `POST` | `/api/v1/orders/{order_id}/assess` | Chạy bộ quy tắc đánh giá tự động cho đơn hàng |
| `GET` | `/api/v1/orders/{order_id}/assessment` | Lấy kết quả đánh giá hiện tại của đơn hàng |
| `PATCH` | `/api/v1/orders/{order_id}/complete` | Xác nhận hoàn thành đơn hàng (nếu vận chuyển thành công và đã thanh toán) |

---

## 4. Các bước tiếp theo để phát triển toàn diện dự án
1. **Liên kết Route cho Phân hệ Theo dõi (Tracking):**
   - Ánh xạ các hàm của `TrackingService` vào các endpoints trong `backend/app/api/tracking_routes.py` (ví dụ: Tạo tracking, cập nhật tọa độ GPS, cập nhật milestone, upload chứng từ POD).
2. **Triển khai Phân hệ Thanh toán (Payment) & Điều phối xe (Dispatch):**
   - Viết các logic xử lý nghiệp vụ cho thanh toán hóa đơn đơn hàng, liên kết với các phương tiện vận chuyển hiện có.
   - Hiện thực các Services, Schemas và Routes tương tự luồng Đơn hàng.
3. **Kiểm thử trên Cơ sở dữ liệu thực tế (Live Supabase Verification):**
   - Thiết lập file cấu hình `.env` cục bộ kết nối đến một dự án Supabase phi sản xuất (non-production).
   - Tiến hành chạy toàn bộ script khởi tạo schema (`schema.sql`) và nạp seed dữ liệu mẫu (`seed.sql`) để xác thực các hàm RPC và Trigger hoạt động ổn định trên DB thực tế.
4. **Chụp ảnh minh chứng và Đóng gói sản phẩm:**
   - Chụp lại giao diện các trang của luồng tạo đơn hàng, đánh giá, xem danh sách để hoàn thiện file tài liệu evidence (`docs/evidence/ui-evidence.md`).
