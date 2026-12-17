# agvi – Việt hoá giao diện cho Google Antigravity (không chính thức)

**Miễn trừ trách nhiệm: Đây là dự án cộng đồng mã nguồn mở, KHÔNG phải sản phẩm của Google, không liên kết hay được Google bảo trợ. "Antigravity" là thương hiệu của Google.**

`agvi` giúp Việt hoá giao diện ứng dụng Google Antigravity trên Windows mà không chỉnh sửa bất kỳ tệp cài đặt nào của ứng dụng. Công cụ chỉ hoạt động khi bạn mở ứng dụng qua lối tắt **Antigravity Tiếng Việt** và tự tắt ngay khi bạn đóng ứng dụng.

## Cách hoạt động & an toàn

- **Cổng gỡ lỗi cục bộ:** Khi bạn chạy `agvi`, công cụ mở Antigravity kèm một cổng gỡ lỗi ngẫu nhiên chỉ gắn trên máy của bạn (`127.0.0.1`) rồi nạp từ điển tiếng Việt để dịch chữ trên giao diện.
- **Không động vào hệ thống:** Không sửa tệp cài đặt của Antigravity, không sửa shortcut gốc, không cài dịch vụ chạy nền khi bật máy và tự thoát khi bạn đóng Antigravity.
- **Không gửi dữ liệu ra ngoài:** Toàn bộ hoạt động diễn ra cục bộ bằng thư viện chuẩn của Python, chỉ kết nối trong `127.0.0.1`.
- **Giữ nguyên nội dung làm việc:** Không dịch vùng mã nguồn (code, diff), ô nhập liệu (chỉ dịch chữ gợi ý như `placeholder`/`title`), terminal, tin nhắn chat, nội dung Markdown, tên tệp/thư mục và tiêu đề hội thoại trong lịch sử.
- **Lưu ý bảo mật:** Trong lúc Antigravity đang mở bằng `agvi`, các chương trình khác chạy trên cùng máy tính của bạn về lý thuyết có thể kết nối vào cổng gỡ lỗi cục bộ đang mở. Bạn chỉ nên dùng công cụ này trên máy tính cá nhân đáng tin cậy.

## Yêu cầu

- Hệ điều hành **Windows**.
- **Python 3.8+** – tải tại [python.org](https://www.python.org/downloads/) (khi cài, nhớ tích chọn **Add Python to PATH**).
- Ứng dụng **Google Antigravity** đã được cài đặt sẵn trên máy.

## Cài đặt

1. Tải mã nguồn về máy theo một trong hai cách:
   - **Tải ZIP:** Nhấn **Code > Download ZIP** trên GitHub rồi giải nén vào thư mục bạn muốn giữ lâu dài.
   - **Hoặc dùng Git:**
     ```powershell
     git clone https://github.com/sleekcreativegroup/agvi.git
     cd agvi
     ```
2. Mở **PowerShell** trong thư mục vừa tải/giải nén.
3. Chạy kiểm tra môi trường và tạo lối tắt ngoài Desktop:
   ```powershell
   python agvi.py kiem-tra
   python agvi.py tao-loi-tat
   ```

## Sử dụng

1. Tắt hẳn Antigravity nếu đang mở (kiểm tra cả biểu tượng dưới khay hệ thống / System Tray).
2. Mở lối tắt **Antigravity Tiếng Việt** ngoài Desktop (hoặc chạy `python agvi.py chay` trong PowerShell).
3. Nếu muốn dùng lại bản tiếng Anh, bạn chỉ cần tắt hẳn Antigravity rồi mở lại bằng shortcut gốc như bình thường.
4. Nếu bạn cài Antigravity ở thư mục khác vị trí mặc định, hãy đặt biến môi trường `AGVI_APP` trỏ tới tệp `Antigravity.exe` rồi mở lại PowerShell và chạy lại bước kiểm tra/tạo lối tắt:
   ```powershell
   setx AGVI_APP "D:\Duong-dan\toi\Antigravity.exe"
   ```

## Sửa / thêm bản dịch

- Bạn có thể tuỳ chỉnh hoặc bổ sung bản dịch riêng trong tệp `dict/bo-sung.json`. Tệp này sẽ ghi đè lên `dict/vi.json` (các khoá bắt đầu bằng `_` như `_ghi_chu` được bỏ qua).
- Chỉ cần **lưu tệp** là Antigravity đang mở sẽ tự động nạp lại và cập nhật chữ trên giao diện mà không cần khởi động lại.
- Các câu tiếng Anh trên giao diện chưa có trong từ điển sẽ được tự động ghi vào tệp `dict/chua-dich.txt` để bạn tiện tra cứu và bổ sung.
- **Riêng tư:** `chua-dich.txt` có thể chứa cả chữ riêng của bạn (tên cuộc trò chuyện, tên dự án...). Tệp này đã nằm trong `.gitignore`; hãy xem lại trước khi chia sẻ cho người khác.
- Từ điển hỗ trợ mẫu câu có biến dạng `{0}`, `{1}`, ví dụ:
  ```json
  {
    "_ghi_chu": "Thêm câu dịch riêng của bạn ở đây. Tệp này ghi đè vi.json.",
    "Showing {0} of {1}": "Đang hiển thị {0} / {1}"
  }
  ```

## Xử lý lỗi thường gặp & giới hạn

### Lỗi thường gặp

- **Antigravity đang mở sẵn:** công cụ sẽ hỏi có muốn tắt Antigravity và mở lại bằng tiếng Việt không (nhớ lưu việc đang dở trước khi bấm **Có**). Nếu báo chưa tắt hẳn được, hãy thoát Antigravity ở biểu tượng dưới khay hệ thống rồi bấm lại lối tắt. Nếu bản tiếng Việt đang chạy rồi, công cụ chỉ nhắc bạn chuyển sang cửa sổ đang mở.
- **Không tìm thấy Antigravity:** Đặt biến môi trường `AGVI_APP` trỏ đúng tới tệp thực thi (`Antigravity.exe`, `Antigravity IDE.exe` hoặc `Antigravity - Insiders.exe`) rồi chạy lại `python agvi.py kiem-tra`.
- **PowerShell báo không nhận lệnh `python`:** Thử thay `python` bằng `py`:
  ```powershell
  py agvi.py kiem-tra
  py agvi.py tao-loi-tat
  ```
  Nếu vẫn không chạy, hãy cài lại Python và nhớ tích **Add Python to PATH**.
- **Cần xem chi tiết khi gặp sự cố:** Mở tệp `agvi.log` nằm cùng thư mục để xem nhật ký hoạt động của công cụ.

### Giới hạn

- Thanh menu gốc kiểu VS Code (`File`, `Edit`, `Selection`, `View`...) vẫn hiển thị bằng tiếng Anh.
- Khi Google Antigravity cập nhật phiên bản mới, giao diện có thể xuất hiện thêm chữ mới chưa được dịch (các câu này sẽ được ghi vào `dict/chua-dich.txt` để cập nhật dần).

## Gỡ bỏ

1. Xoá lối tắt **Antigravity Tiếng Việt** ngoài Desktop.
2. Xoá thư mục `agvi` trên máy.

Vì `agvi` không chỉnh sửa tệp cài đặt của Antigravity nên bạn không cần cài lại ứng dụng.

## Đóng góp

- **Bổ sung / sửa bản dịch:** Gửi **Pull Request** chỉnh sửa tệp `dict/vi.json` theo quy ước thuật ngữ tại [dict/thuat-ngu.md](dict/thuat-ngu.md).
- **Báo chữ dịch chưa chuẩn hoặc còn sót:** Mở **Issue** trên GitHub kèm ảnh chụp màn hình chỗ cần sửa.

## Ghi công & giấy phép

- Phát hành theo giấy phép **MIT** (xem [LICENSE](LICENSE)).
- Dữ liệu từ điển `dict/vi.json` dựa trên dự án [antigravity-langpack](https://github.com/CHANPAJN/antigravity-langpack) của **CHANPAJN** (giấy phép MIT); xem chi tiết tại [dict/NGUON.md](dict/NGUON.md).
- Thực hiện bởi **Sleek Creative Group**.
