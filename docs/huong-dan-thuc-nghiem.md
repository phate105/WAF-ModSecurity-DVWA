# Hướng dẫn thực nghiệm WAF

Thực hiện từ thư mục chứa `compose.yml`. Ví dụ dùng Bash và cổng 18080. Nếu cổng này đang dùng, chọn một cổng loopback còn trống. Chọn tên Compose project riêng để có network và volume MariaDB riêng.

```bash
export COMPOSE_PROJECT_NAME=waf-dvwa-experiment
export WAF_PORT=18080
docker compose config -q
docker compose up -d --wait
docker compose ps
```

## Kiểm tra hệ thống

1. Mở `http://127.0.0.1:18080/setup.php`. Nếu dùng volume mới, chọn **Create / Reset Database** để tạo dữ liệu mẫu cho lần thực nghiệm.
2. Đăng nhập với tài khoản DVWA mẫu theo [README](../README.md). Mở một trang thông thường và xác nhận giao diện hiển thị qua cổng WAF.
3. Kiểm tra cấu hình Nginx và đối chiếu năm ID trong tệp rule được gắn vào container.

```bash
docker compose exec -T waf nginx -t
docker compose exec -T waf cat /etc/modsecurity.d/owasp-crs/rules/REQUEST-900-EXCLUSION-RULES-BEFORE-CRS.conf | grep -oE 'id:[0-9]+'
```

Kỳ vọng Nginx chấp nhận cấu hình và danh sách có ID 10001 đến 10005. Đây là kiểm tra cấu hình và tệp được triển khai.

## Ghi nhận kết quả

Cài môi trường Python và chạy collector, dashboard hoặc benchmark theo [hướng dẫn waf-tools](../waf-tools/README.md). Dùng cùng tên project và cổng cho mọi terminal.

- Ghi chế độ WAF, thời điểm, mã HTTP và Rule ID nếu audit log có dữ liệu tương ứng.
- Khi so sánh các chế độ, giữ nguyên phiên, dữ liệu lab, cổng và tham số đo. Lưu kết quả trước khi tái tạo container WAF.
- Dùng `waf-tools/results/` cho dữ liệu phát sinh tại máy. Khi đưa số liệu vào báo cáo, loại bỏ cookie, token và dữ liệu nhận dạng.

Kết thúc bằng `docker compose down` trong cùng terminal để dừng project thực nghiệm và giữ dữ liệu của nó.
