# waf-tools

Công cụ thu thập log, theo dõi và đo đạc cho lab WAF. Chạy mọi lệnh từ thư mục chứa `compose.yml`, sau khi đã [khởi động lab](../README.md#khởi-động). Nếu có đặt `COMPOSE_PROJECT_NAME` hoặc `WAF_PORT`, giữ cùng giá trị trong mọi terminal.

| Tệp | Chức năng |
| --- | --- |
| `collect.py` | Đọc log của WAF và tạo bản tổng hợp |
| `dashboard/app.py` | Hiển thị bản tổng hợp trên trình duyệt |
| `evaluate.py` | Tính tỷ lệ phát hiện và chặn từ kết quả kiểm thử nhập tay |
| `benchmark.py` | Đo độ trễ trang đăng nhập qua WAF |

Kết quả được ghi vào `waf-tools/results/`, thư mục này không đưa vào Git.

## Cài đặt

Yêu cầu Python 3. Trên Ubuntu có thể cần cài thêm gói `python3-venv`.

```bash
python3 -m venv waf-tools/.venv
source waf-tools/.venv/bin/activate
python -m pip install -r waf-tools/requirements.txt
```

Chạy unit test:

```bash
python -m unittest discover -s waf-tools -p test_tools.py
```

## Thu thập log và dashboard

Terminal thứ nhất, cập nhật dữ liệu mỗi 5 giây:

```bash
python waf-tools/collect.py --minutes 30 --watch
```

Bỏ `--watch` để chạy một lần. Terminal thứ hai, sau khi kích hoạt venv:

```bash
python waf-tools/dashboard/app.py
```

Mở <http://127.0.0.1:5000/>. Để dùng cổng khác:

```bash
python -m flask --app waf-tools/dashboard/app.py run --host 127.0.0.1 --port 15000
```

Bộ thu thập không lưu cookie, query string hay nội dung yêu cầu. Một giao dịch chỉ được tính là bị WAF chặn khi audit log ghi nhận giao dịch bị ngắt và mã phản hồi là 403.

## Tổng hợp kết quả kiểm thử

```bash
python waf-tools/evaluate.py
```

1. Lần chạy đầu tạo `security_cases.csv` với danh sách ca kiểm thử mẫu.
2. Điền `http`, `detected`, `waf_blocked` và `rule_ids` theo kết quả thực tế. Hai cột `detected` và `waf_blocked` nhận `yes` hoặc `no`, để trống nếu chưa đo.
3. Chạy lại để cập nhật `security_summary.csv`. Nhóm còn thiếu dữ liệu sẽ có chỉ số trống.

Ghi kết quả trước khi tạo lại container WAF, vì log cũ sẽ mất theo container.

## Đo độ trễ

Công cụ chỉ gửi yêu cầu `GET` tuần tự đến cổng cục bộ của WAF. So sánh ba chế độ:

```bash
for mode in Off DetectionOnly On; do
  WAF_MODE="$mode" docker compose up -d --no-deps --wait waf || break
  python waf-tools/benchmark.py --mode "$mode" --requests 30 || break
done
WAF_MODE=On docker compose up -d --no-deps --wait waf
```

Kết quả nằm trong `benchmark_summary.csv`, `benchmark_samples.csv` và `benchmark_resources.csv`. Độ trễ chỉ tính trên phản hồi HTTP 200 và phản ánh tải nhẹ, không phải khả năng chịu tải.
