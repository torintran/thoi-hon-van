# Cài Redis trên Ubuntu 22.04 và kiểm tra bằng redis-cli

Mình vừa dựng lại con VPS 2 GB RAM để chạy Redis cho một job đếm lượt xem. Bản Ubuntu là 22.04.3 LTS, Redis trong apt là 6.0.16. Nếu cần Redis 7 thì phải thêm PPA, còn dùng apt cho nhanh thì cứ để mặc định.

Bước 1, cập nhật danh sách gói:

```bash
sudo apt update
sudo apt install -y redis-server
```

Bước 2, mở file cấu hình `/etc/redis/redis.conf` và đổi `supervised no` thành `supervised systemd`. Mặc định Redis chỉ nghe ở `127.0.0.1:6379`, muốn máy khác truy cập thì sửa `bind` và nhớ mở firewall, đừng để hở cổng ra Internet.

Bước 3, khởi động lại rồi kiểm tra:

```bash
sudo systemctl restart redis-server
redis-cli ping
```

Kết quả trả về `PONG` là chạy. Con VPS 2 GB của mình ăn khoảng 3 MB lúc rảnh, đủ nhẹ để chạy chung với một app Django nhỏ.
