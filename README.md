# WAF ModSecurity cho DVWA

Lab tường lửa ứng dụng web (WAF) chạy bằng Docker Compose. Nginx, ModSecurity và OWASP Core Rule Set (CRS) làm reverse proxy, kiểm tra mọi yêu cầu HTTP trước khi chuyển đến [DVWA](https://github.com/digininja/DVWA).

> [!WARNING]
> DVWA chứa lỗ hổng có chủ đích. Chỉ chạy trên máy cục bộ và không mở cổng ra mạng ngoài.

## Tính năng

- Chặn SQL Injection, XSS và các dạng tấn công web khác bằng OWASP CRS.
- Năm quy tắc tùy chỉnh kiểm soát định dạng, độ dài, phương thức HTTP và tham số trùng lặp.
- Ba chế độ `Off`, `DetectionOnly` và `On`, đổi bằng một biến môi trường.
- Công cụ thu thập audit log, dashboard theo dõi và đo độ trễ.
- Image được ghim theo digest, cổng chỉ mở trên `127.0.0.1`.

## Kiến trúc

```mermaid
flowchart LR
    client[Trình duyệt] -->|127.0.0.1:8080| waf[Nginx + ModSecurity]
    crs[OWASP CRS] -.-> waf
    custom[Custom Rules] -.-> waf
    waf -->|Yêu cầu được phép| dvwa[DVWA]
    waf -->|Yêu cầu vi phạm| deny[HTTP 403]
    dvwa --> db[(MariaDB)]
```

DVWA và MariaDB không ánh xạ cổng ra máy host, nên truy cập từ host phải đi qua WAF.

## Khởi động

Yêu cầu Docker và Docker Compose v2. Chạy tại thư mục chứa `compose.yml`:

```bash
docker compose up -d --wait
```

1. Mở <http://localhost:8080/setup.php> và chọn **Create / Reset Database**. Thao tác này đặt lại dữ liệu DVWA nếu đã có.
2. Đăng nhập tại <http://localhost:8080/login.php> bằng tài khoản mặc định `admin` / `password`.

Dùng `localhost` thay cho `127.0.0.1` trên trình duyệt. CRS cộng thêm điểm bất thường khi header `Host` là địa chỉ IP.

## Kiểm tra nhanh

Các lệnh sau không cần đăng nhập, vì WAF xử lý yêu cầu trước DVWA.

```bash
# Hợp lệ: 302, DVWA chuyển về trang đăng nhập
curl -s -o /dev/null -w "%{http_code}\n" "http://localhost:8080/vulnerabilities/sqli/?id=1"

# Vi phạm quy tắc tùy chỉnh 10001: 403
curl -s -o /dev/null -w "%{http_code}\n" "http://localhost:8080/vulnerabilities/sqli/?id=abc"

# XSS, bị OWASP CRS chặn: 403
curl -s -o /dev/null -w "%{http_code}\n" -G "http://localhost:8080/login.php" \
  --data-urlencode "q=<script>alert(1)</script>"
```

Xem quy tắc đã kích hoạt trong nhật ký:

```bash
docker compose logs --no-log-prefix --tail=20 waf
```

## Cấu hình

Đặt các biến sau trong môi trường hoặc trong file `.env`:

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `WAF_MODE` | `On` | Chế độ ModSecurity: `Off`, `DetectionOnly` hoặc `On` |
| `WAF_PORT` | `8080` | Cổng WAF trên `127.0.0.1` |
| `DVWA_DB_PASSWORD` | `p@ssw0rd` | Mật khẩu tài khoản `dvwa` của MariaDB |
| `DVWA_DB_ROOT_PASSWORD` | `dvwa` | Mật khẩu root của MariaDB |

Hai biến mật khẩu chỉ có tác dụng khi volume dữ liệu được tạo lần đầu.

Ví dụ chuyển sang chế độ chỉ ghi nhận:

```bash
WAF_MODE=DetectionOnly docker compose up -d --no-deps --wait waf
```

Paranoia Level (mặc định 1) và ngưỡng điểm bất thường (inbound 5, outbound 4) được đặt trong `compose.yml`.

## Quy tắc tùy chỉnh

Các quy tắc nằm trong [`waf/rules/custom-rules.conf`](waf/rules/custom-rules.conf) và chạy trước CRS. Yêu cầu vi phạm bị từ chối ngay với HTTP 403, không qua cơ chế tính điểm.

| ID | Đường dẫn | Điều kiện từ chối |
| --- | --- | --- |
| 10001 | `/vulnerabilities/sqli/` | `id` không phải số nguyên dương |
| 10002 | `/vulnerabilities/xss_r/` | `name` dài quá 50 byte |
| 10003 | `/vulnerabilities/xss_r/` | Phương thức khác `GET` và `HEAD` |
| 10004 | `/vulnerabilities/sqli/` | `id` xuất hiện nhiều hơn một lần |
| 10005 | `/vulnerabilities/xss_s/` | `mtxMessage` dài quá 100 byte |

Sau khi sửa quy tắc, nạp lại và kiểm tra cấu hình:

```bash
docker compose up -d --no-deps --force-recreate --wait waf
docker compose exec -T waf nginx -t
```

### Giới hạn

- Quy tắc chỉ khớp đúng đường dẫn trong bảng, không áp dụng cho dạng có `index.php`.
- Quy tắc 10001, 10002 và 10004 chỉ kiểm tra tham số trên URL, không kiểm tra nội dung POST.
- WAF là lớp bảo vệ bổ sung, không thay thế việc sửa lỗ hổng trong mã nguồn.

## Giám sát và đo đạc

Thư mục [`waf-tools/`](waf-tools/README.md) gồm bộ thu thập log, dashboard, công cụ tổng hợp kết quả kiểm thử và benchmark độ trễ.

## Cấu trúc thư mục

```text
.
├── compose.yml              Dịch vụ WAF, DVWA và MariaDB
├── waf/rules/               Quy tắc tùy chỉnh
├── waf-tools/               Thu thập log, dashboard, đánh giá, benchmark
└── COPYING.txt              Giấy phép GNU GPL v3
```

## Dừng và dọn dẹp

```bash
docker compose down
```

Lệnh trên giữ lại dữ liệu. Thêm `-v` để xóa luôn volume MariaDB.

Để chạy song song nhiều bản, đặt `COMPOSE_PROJECT_NAME` và `WAF_PORT` khác nhau cho mỗi bản.

## Giấy phép và nguồn

Phân phối theo GNU GPL v3, xem [COPYING.txt](COPYING.txt). Dự án sử dụng:

- [Damn Vulnerable Web Application](https://github.com/digininja/DVWA)
- [OWASP Core Rule Set](https://github.com/coreruleset/coreruleset) và [image Docker của CRS](https://github.com/coreruleset/modsecurity-crs-docker)
- [ModSecurity](https://github.com/owasp-modsecurity/ModSecurity)
