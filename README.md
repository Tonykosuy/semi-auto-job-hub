# Semi-Auto Job Hub

Hệ thống thu thập tin tuyển dụng đa nguồn, quản lý hồ sơ ứng tuyển qua Web UI, theo dõi phản hồi Gmail IMAP, hỗ trợ gửi tin Zalo bán tự động, và gửi email ứng tuyển hàng loạt qua Gmail SMTP kèm CV PDF (Việt/Anh).

## Dữ liệu tích hợp sẵn (`data/`)

- `data/jobs_data.json` / `data/jobs_data.js` — **7.500** việc làm tuyển chọn (Remote, Worldwide, Freelance, VN).
- `data/vieclamtot_jobs.json` / `data/vieclamtot_jobs.js` — **8.383** việc làm từ Việc Làm Tốt & các nền tảng Việt Nam.
- `data/youth_opportunities.json` / `data/youth_opportunities.js` — **767** cơ hội học bổng, trao đổi, hội nghị & tập huấn thanh thiếu niên.
- `data/sources_catalog.json` / `data/sources_catalog.js` — Danh mục **4.903** nguồn tuyển dụng thuộc **11** kênh.

## Cấu trúc & thành phần chính

- `bulk_mailer.py` — Local HTTP Server (`http://127.0.0.1:8787`) phục vụ giao diện web, gửi email hàng loạt qua Gmail SMTP (`smtp.gmail.com:587`) kèm CV PDF, và đồng bộ phản hồi / bounce qua Gmail IMAP (`imap.gmail.com:993`).
- `scraper.py` — Thu thập, phân loại và xuất dữ liệu việc làm ra `data/jobs_data.json` và `data/jobs_data.js`.
- `worldwide_crawler.py` — Quét việc làm remote / quốc tế.
- `vieclamtot_crawler.py`, `vn_platforms_crawler.py` — Quét việc làm trên Việc Làm Tốt và các nền tảng tuyển dụng Việt Nam.
- `youth_opportunities_crawler.py` — Quét học bổng, chương trình trao đổi và cơ hội thanh thiếu niên.
- `sources_catalog.py`, `external_sources_bridge.py` — Tổng hợp danh mục nguồn việc làm và cầu nối dữ liệu từ `awesome-remote-job` & `career-ops`.
- `email_hygiene.py` — Chuẩn hóa, lọc email rác/blocklist, kiểm tra MX và chuẩn hóa số di động Việt Nam.
- `zalo_sender.py` — Hỗ trợ gửi tin ứng tuyển Zalo bán tự động (dry-run, clipboard + mở `zalo.me`, hoặc webhook), kèm chống gửi trùng.
- `index.html`, `styles.css`, `app.js` — Giao diện chính quản lý việc làm và điều phối ứng tuyển.
- `replies.html`, `replies.js` — Giao diện theo dõi và phân tích email phản hồi từ Gmail IMAP.
- `chrome_ext_vlt_sync/` — Extension Chrome/Edge đồng bộ số điện thoại nhà tuyển dụng khi bấm "Hiện số" trên Việc Làm Tốt về server Job Hub.
- `assets/` — CV PDF/PNG (`CV_Phuc_Nguyen_VI.pdf`, `CV_Phuc_Nguyen_EN.pdf`), ảnh đại diện, mã QR portfolio và icon ngành nghề.
- `run_job_hub.bat` — Script khởi động nhanh server & mở trình duyệt trên Windows.

## Cài đặt & sử dụng trên PC mới

1. **Clone repository:**
   ```bash
   git clone https://github.com/Tonykosuy/semi-auto-job-hub.git
   cd semi-auto-job-hub
   ```

2. **Cài gói Python tùy chọn:**
   Server chính (`bulk_mailer.py`) chạy bằng thư viện chuẩn Python 3. Có thể cài thêm các gói tùy chọn nếu chạy crawler đầy đủ hoặc tự động hóa desktop Zalo:
   ```bash
   pip install requests pywin32
   ```

3. **(Tùy chọn) Clone các repo nguồn ngoài vào `external_repos/`:**
   Dữ liệu `data/sources_catalog.json` (4.903 nguồn) đã được commit sẵn để dùng ngay. Nếu muốn build lại danh mục nguồn trực tiếp từ repo gốc (thư mục `external_repos/` nằm trong `.gitignore`):
   ```bash
   git clone https://github.com/lukasz-madon/awesome-remote-job.git external_repos/awesome-remote-job
   git clone https://github.com/career-ops-hq/career-ops.git external_repos/career-ops
   ```

4. **Khởi động server & Web UI:**
   Chạy `run_job_hub.bat` hoặc:
   ```bash
   python bulk_mailer.py --port 8787 --open-browser
   ```
   Mở trình duyệt tại `http://127.0.0.1:8787`.

5. **Cấu hình Gmail SMTP/IMAP cục bộ:**
   Vào phần **Cài đặt (Settings)** ngay trên giao diện Web UI để nhập email Gmail và App Password (cấu hình được lưu cục bộ vào `.env.local`, đã có trong `.gitignore` nên không bị đẩy lên GitHub).

6. **(Tùy chọn) Cài Extension đồng bộ SĐT Việc Làm Tốt:**
   Mở `chrome://extensions` (hoặc `edge://extensions`) -> bật **Developer mode** -> **Load unpacked** -> chọn thư mục `chrome_ext_vlt_sync/`.

## Dữ liệu riêng tư giữ cục bộ (không push lên GitHub)

Các file sau được `.gitignore` loại trừ tự động: `.env`, `.env.local`, `local_smtp_secret.json`, `data/sent_history.json`, `data/gmail_sync.json`, `data/email_blocklist.json`, `data/mx_cache.json`, `data/zalo_sent_history.json`, `external_repos/`.
