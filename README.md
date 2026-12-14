# WAF ModSecurity cho DVWA

Đồ án triển khai Nginx, ModSecurity và OWASP Core Rule Set (CRS) làm reverse proxy cho DVWA. MariaDB lưu dữ liệu ứng dụng. WAF nạp năm Custom Rules có ID từ 10001 đến 10005. DVWA chủ ý chứa lỗ hổng để học tập. Chỉ chạy trong lab cục bộ.

## Khởi động

Cần Docker Engine hoặc Docker Desktop chạy Linux containers và có Docker Compose v2. Mở terminal tại thư mục chứa `compose.yml` và chạy:

```bash
docker compose config -q
docker compose up -d --wait
docker compose ps
```

1. Mở [trang thiết lập DVWA](http://127.0.0.1:8080/setup.php).
2. Với volume mới, chọn **Create / Reset Database** để tạo dữ liệu mẫu. Thao tác này đặt lại dữ liệu nếu đã khởi tạo.
3. Mở [trang đăng nhập](http://127.0.0.1:8080/login.php) và dùng tài khoản lab mặc định `admin` / `password`.

Compose dùng image ghim theo digest và chỉ mở cổng WAF trên loopback. Có thể đặt `DVWA_DB_PASSWORD` và `DVWA_DB_ROOT_PASSWORD` trong môi trường hoặc file `.env` trước khi khởi tạo volume mới. Đổi biến sau đó không cập nhật tài khoản MariaDB đã có. Dùng `docker compose down` để dừng và giữ dữ liệu.

## Chạy song song với bản khác

Chọn tên project chưa dùng và cổng còn trống. Ví dụ trong Bash:

```bash
export COMPOSE_PROJECT_NAME=waf-dvwa-handover
export WAF_PORT=18080
docker compose up -d --wait
```

Dùng cổng đã chọn cho các URL ở trên. Giữ cùng tên project khi chạy waf-tools hoặc dừng Compose. Network và volume được tạo riêng theo tên project. Chế độ WAF mặc định là `On`, PL1, ngưỡng inbound 5 và outbound 4.

## Cấu trúc

| Đường dẫn | Nội dung |
| --- | --- |
| `compose.yml` | Dịch vụ WAF, DVWA và MariaDB |
| `waf/rules/` | Năm Custom Rules |
| `waf-tools/` | Collector, đánh giá, benchmark và dashboard |
| `docs/` | Hướng dẫn thực nghiệm của nhóm |
| `COPYING.txt` | Giấy phép GNU GPL của DVWA |

Xem [hướng dẫn thực nghiệm](docs/huong-dan-thuc-nghiem.md) và [hướng dẫn sử dụng waf-tools](waf-tools/README.md).

## Nguồn gốc và giấy phép

Phần triển khai của nhóm nằm trong cấu hình Compose, năm Custom Rules, waf-tools, dashboard và hướng dẫn thực nghiệm. DVWA được lấy từ image upstream đã ghim trong Compose.

Đồ án dựa trên [Damn Vulnerable Web Application của dự án digininja/DVWA](https://github.com/digininja/DVWA), phân phối theo GNU GPL phiên bản 3 hoặc mới hơn. Xem [COPYING.txt](COPYING.txt) và [tài liệu tiếng Việt tại dự án DVWA upstream](https://github.com/digininja/DVWA/blob/master/README.vi.md). WAF dùng image từ [OWASP ModSecurity Core Rule Set Docker](https://github.com/coreruleset/modsecurity-crs-docker).
