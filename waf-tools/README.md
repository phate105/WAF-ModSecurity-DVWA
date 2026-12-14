# Kiểm thử và sử dụng waf-tools

Chạy từ thư mục chứa `compose.yml` trong Bash. Khởi động lab theo [README của đồ án](../README.md). Giữ cùng `COMPOSE_PROJECT_NAME` và `WAF_PORT` trong các terminal sử dụng công cụ.

## Cài đặt và kiểm tra nhanh

```bash
python3 -m venv waf-tools/.venv
source waf-tools/.venv/bin/activate
python -m pip install -r waf-tools/requirements.txt
docker compose config -q
docker compose ps
docker compose exec -T waf nginx -t
curl -fsS -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:${WAF_PORT:-8080}/login.php"
python -m unittest discover -s waf-tools -p test_tools.py
```

Trên Ubuntu, cài `python3-venv` nếu thiếu hỗ trợ venv. Kỳ vọng HTTP 200, cấu hình Nginx hợp lệ và hai unit test thành công. Kiểm tra tệp rule đã gắn vào container có đủ ID 10001–10005:

```bash
docker compose exec -T waf cat /etc/modsecurity.d/owasp-crs/rules/REQUEST-900-EXCLUSION-RULES-BEFORE-CRS.conf | grep -oE 'id:[0-9]+'
```

## Collector và dashboard

Trong terminal đã kích hoạt venv, chạy `python waf-tools/collect.py --minutes 30 --watch`. Bỏ `--watch` để chạy một lần. Mở trang đăng nhập để tạo lưu lượng hợp lệ. Trong chế độ theo dõi, collector cập nhật `waf-tools/results/snapshot.json` mỗi 5 giây. Nếu dữ liệu trống, xác nhận đúng Compose project bằng `docker compose logs --tail=10 waf`.

Ở terminal thứ hai đã kích hoạt venv, chạy `python waf-tools/dashboard/app.py` rồi mở [dashboard](http://127.0.0.1:5000/). Có thể đổi cổng qua `python -m flask --app waf-tools/dashboard/app.py run --host 127.0.0.1 --port 15000`. Dừng bằng Ctrl+C.

Dashboard đếm access log và audit log riêng. Chỉ ghi nhận WAF chặn khi audit log xác nhận giao dịch bị ngắt và trả HTTP 403.

## Ghi nhận và tổng hợp kết quả

Chạy `python waf-tools/evaluate.py` để tạo `waf-tools/results/security_cases.csv`. Khi kiểm tra yêu cầu hợp lệ và chính sách lab, giữ cùng dữ liệu, phiên, PL và ngưỡng. Ghi mã HTTP thực tế, `detected`, `waf_blocked`, Rule ID và ghi chú. Dùng `yes` hoặc `no` khi đủ bằng chứng và để trống khi thiếu. Ghi trước khi tái tạo WAF vì log cũ có thể mất. Tránh ghi cookie, token và dữ liệu nhạy cảm vào báo cáo.

Chạy lại `python waf-tools/evaluate.py` để cập nhật `security_summary.csv`. Các nhóm thiếu dữ liệu giữ chỉ số tương ứng ở trạng thái trống. Thư mục kết quả được Git bỏ qua.

## Đo độ trễ trang đăng nhập

Benchmark kiểm tra chế độ WAF rồi gửi GET tuần tự tới cổng loopback của Compose. Giữ cùng điều kiện khi so sánh các chế độ:

```bash
for mode in Off DetectionOnly On; do
  WAF_MODE="$mode" docker compose up -d --no-deps waf || break
  curl --retry 10 --retry-all-errors --retry-delay 1 -fsS -o /dev/null \
    "http://127.0.0.1:${WAF_PORT:-8080}/login.php" || break
  python waf-tools/benchmark.py --mode "$mode" --requests 30 || break
done
WAF_MODE=On docker compose up -d --no-deps waf
```

Xem `benchmark_summary.csv` và `benchmark_samples.csv` trong `waf-tools/results/`. Độ trễ chỉ tính từ phản hồi HTTP 200. CPU và RAM là mẫu của container WAF nếu Docker trả dữ liệu. Kết quả phản ánh tải nhẹ trên trang đăng nhập.
