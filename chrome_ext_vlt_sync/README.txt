HƯỚNG DẪN CÀI EXTENSION ĐỒNG BỘ SĐT VIỆC LÀM TỐT -> JOB HUB (10 GIÂY)
=======================================================================

Mục đích:
Khi bạn mở trang tin tuyển dụng trên vieclamtot.com và bấm nút "Nhấn để hiện số",
Extension sẽ tự động đọc SĐT vừa hiện ra trên màn hình của bạn và gửi về
local server Job Hub (http://127.0.0.1:8787) để:
  1. Lưu bền vững vào data/revealed_phones.json (lần sau quét lại không bị mất).
  2. Chuyển tin đó từ tab "Không có liên lạc" sang tab "Có Zalo / SĐT" ngay lập tức.

Cách cài (Google Chrome / Microsoft Edge):
  1. Mở trình duyệt và gõ vào thanh địa chỉ: chrome://extensions
  2. Bật công tắc "Developer mode" (Chế độ dành cho nhà phát triển) ở góc trên bên phải.
  3. Bấm nút "Load unpacked" (Tải tiện ích đã giải nén) và chọn thư mục này:
     C:\Users\ADMIN\.gemini\antigravity\scratch\tonykosuy-repos\semi-auto-job-hub\chrome_ext_vlt_sync

Cách sử dụng:
  - Đảm bảo Job Hub đang chạy ở http://127.0.0.1:8787
  - Vào tab "Việc Làm Tốt + VN" -> "Không có liên lạc" -> bấm "Mở tin tiếp theo lấy SĐT (Chrome)"
  - Trên trang Việc Làm Tốt, bấm "Nhấn để hiện số" -> góc dưới phải hiện xanh "✓ Đã lưu ... vào Job Hub".
  - Quay lại tab Job Hub (tự đồng bộ khi bạn quay lại cửa sổ) -> sang tab "Có Zalo / SĐT" để nhắn Zalo hàng loạt!
