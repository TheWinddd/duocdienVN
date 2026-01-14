# TASKS - App Tra cứu PDF Dược Điển Việt Nam 5

## Tổng quan
Xây dựng ứng dụng Streamlit tra cứu PDF theo từ khóa (tiếng Việt + Latin) hoặc số trang in, với khả năng nhảy đến đúng trang PDF và điều hướng tự do.

---

## Phase 1: Cấu trúc cơ bản

### Task 1.1: Tạo cấu trúc thư mục và file config
- [x] Tạo file `pdf_viewer.py` (app chính)
- [x] Tạo file `drug_index.py` (chứa dữ liệu mapping tên dược liệu)
- [x] Tạo thư mục `cache/` để lưu text index

### Task 1.2: Định nghĩa cấu trúc dữ liệu mapping
```python
PDF_CONFIGS = [
    {
        "id": "tap1",
        "label": "Dược Điển VN5 - Tập 1",
        "path": "duoc_dien_vn/duoc_dien_tap1.pdf",
        "printed_anchor": xxx,  # Số trang in thực tế
        "pdf_anchor": xxx,      # Số trang PDF tương ứng
    },
    {
        "id": "tap2", 
        "label": "Dược Điển VN5 - Tập 2",
        "path": "duoc_dien_vn/duoc_dien_tap2.pdf",
        "printed_anchor": xxx,
        "pdf_anchor": xxx,
    },
]
```

---

## Phase 2: Index dược liệu (Tên Việt + Latin + Trang)

### Task 2.1: Tạo file drug_index.py với cấu trúc
```python
DRUG_INDEX = [
    {
        "ten_viet": "Actisô",
        "ten_latin": "Cynara scolymus",
        "bo_phan": "lá",
        "trang_in": [1063],        # Có thể nhiều trang
        "pdf_id": "tap2",          # Thuộc tập nào
    },
    {
        "ten_viet": "Bạc hà",
        "ten_latin": "Mentha arvensis",
        "bo_phan": "phần trên mặt đất",
        "trang_in": [1069, 1070],  # Nhiều trang nếu có
        "pdf_id": "tap2",
    },
    # ... thêm các dược liệu khác
]
```

### Task 2.2: Hàm search trong index
- [x] Search theo tên tiếng Việt (không phân biệt hoa thường, có dấu/không dấu)
- [x] Search theo tên Latin (không phân biệt hoa thường)
- [x] Trả về TẤT CẢ kết quả khớp (không chỉ 1)

---

## Phase 3: Mapping trang in ↔ trang PDF

### Task 3.1: Hàm chuyển đổi
```python
def printed_to_pdf_page(printed_page: int, cfg: dict) -> int:
    return cfg["pdf_anchor"] + (printed_page - cfg["printed_anchor"])

def pdf_to_printed_page(pdf_page: int, cfg: dict) -> int:
    return cfg["printed_anchor"] + (pdf_page - cfg["pdf_anchor"])
```

### Task 3.2: Xác định anchor cho từng tập
- [ ] Mở duoc_dien_tap1.pdf, tìm 1 điểm neo (printed_anchor, pdf_anchor) *(cần Mr.Minh)*
- [ ] Mở duoc_dien_tap2.pdf, tìm 1 điểm neo (printed_anchor, pdf_anchor) *(cần Mr.Minh)*

---

## Phase 4: PDF Viewer ✅

### Task 4.1: Load và cache PDF
- [x] Dùng PyMuPDF (fitz) để mở PDF
- [x] Cache với @st.cache_resource
- [x] Build text index cho search full-text (nếu PDF có text layer)

### Task 4.2: Render trang PDF
- [x] Hàm render_page_with_highlight(doc, pdf_page, zoom, query)
- [x] Trả về bytes PNG để hiển thị

### Task 4.3: Điều hướng
- [x] Nút Previous / Next
- [x] Ô "Go to PDF page"
- [x] Ô "Go to Trang in"
- [x] Slider Zoom

---

## Phase 5: Search UI ✅

### Task 5.1: Ô search thông minh
- [x] Nếu nhập số thuần → nhảy đến trang in đó
- [x] Nếu nhập chữ → search trong DRUG_INDEX (tên Việt + Latin)
- [x] Nếu không tìm thấy trong index → search full-text trong PDF

### Task 5.2: Hiển thị kết quả search
- [x] Danh sách kết quả với:
  - Tên tiếng Việt
  - Tên Latin
  - Bộ phận dùng
  - Trang in (có thể nhiều)
  - PDF page tương ứng
- [x] Nút "Open" cho mỗi kết quả
- [x] Nếu nhiều kết quả → hiển thị TẤT CẢ

### Task 5.3: Dropdown chọn tài liệu
- [x] Selectbox chọn Tập 1 / Tập 2
- [x] Auto chọn đúng tập khi search tên dược liệu

---

## Phase 6: Tính năng nâng cao ✅

### Task 6.1: Search không dấu
- [x] Hàm normalize_text() dùng unidecode để search tiếng Việt không dấu
- [x] Case insensitive search

### Task 6.2: Highlight từ khóa
- [x] Dùng page.search_for() để lấy bbox
- [x] Vẽ highlight màu vàng khi render
- [x] Checkbox bật/tắt highlight

### Task 6.3: Search đồng thời cả 2 tập
- [x] Hàm search_all_pdfs() tìm trong cả 2 PDF
- [x] Hiển thị kết quả gộp, có label tập nào
- [x] Checkbox bật/tắt tìm cả 2 tập

---

## Cấu trúc file cuối cùng

```
mục lục dược điển vn5/
├── pdf_viewer.py          # App chính
├── drug_index.py          # Index dược liệu (tên VN, Latin, trang)
├── cache/                 # Cache text index
│   ├── duoc_dien_tap1_text.pkl
│   └── duoc_dien_tap2_text.pkl
├── duoc_dien_vn/
│   ├── duoc_dien_tap1.pdf
│   └── duoc_dien_tap2.pdf
└── requirements.txt       # Thêm pymupdf
```

---

## Thư viện cần cài

```bash
pip install streamlit pymupdf unidecode
# Optional: pip install rapidfuzz
```

---

## Ưu tiên thực hiện

1. **Bắt buộc làm trước:**
   - Task 1.1, 1.2 (Cấu trúc)
   - Task 2.1, 2.2 (Drug index)
   - Task 3.1, 3.2 (Mapping trang)
   - Task 4.1, 4.2, 4.3 (Viewer)
   - Task 5.1, 5.2, 5.3 (Search UI)

2. **Làm sau nếu cần:**
   - Task 6.1 (Search không dấu)
   - Task 6.2 (Highlight)
   - Task 6.3 (Search cả 2 tập)

---

## Ghi chú cho Mr.Minh

**Việc cần làm thủ công:**
1. Mở PDF tập 1, tìm 1 trang có số trang in rõ ràng → ghi lại `printed_anchor` và `pdf_anchor`
2. Làm tương tự cho tập 2
3. Bổ sung danh sách dược liệu vào `drug_index.py` với format:
   ```python
   {"ten_viet": "...", "ten_latin": "...", "bo_phan": "...", "trang_in": [...], "pdf_id": "tap1/tap2"}
   ```

**Lưu ý:**
- Nếu PDF là scan ảnh không có text layer → cần OCR (sẽ xử lý riêng)
- Tên Latin thường ở dạng nghiêng trong sách, cần note thủ công
