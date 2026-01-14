import re
import os
import pickle
import streamlit as st
import fitz
from unidecode import unidecode
from drug_index import PDF_CONFIGS, DRUG_INDEX

CACHE_DIR = "cache"
os.makedirs(CACHE_DIR, exist_ok=True)
cfg_by_id = {c["id"]: c for c in PDF_CONFIGS}

def printed_to_pdf_page(printed_page: int, cfg: dict) -> int:
    return cfg["pdf_anchor"] + (printed_page - cfg["printed_anchor"])

def pdf_to_printed_page(pdf_page: int, cfg: dict) -> int:
    return cfg["printed_anchor"] + (pdf_page - cfg["pdf_anchor"])

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def normalize_text(text: str) -> str:
    return unidecode(text).lower().strip()

def search_drug_index(query: str):
    q = normalize_text(query)
    results = []
    for drug in DRUG_INDEX:
        viet_norm = normalize_text(drug["ten_viet"])
        latin_norm = normalize_text(drug["ten_latin"])
        if q in viet_norm or q in latin_norm:
            results.append(drug)
    return results

@st.cache_resource
def open_pdf(path: str):
    return fitz.open(path)

def cache_path_for(pdf_path: str) -> str:
    base = os.path.splitext(os.path.basename(pdf_path))[0]
    return os.path.join(CACHE_DIR, f"{base}_text.pkl")

def build_text_index(doc, pdf_path: str):
    texts = []
    for i in range(doc.page_count):
        page = doc.load_page(i)
        t = page.get_text("text") or ""
        texts.append(t)
    with open(cache_path_for(pdf_path), "wb") as f:
        pickle.dump(texts, f)
    return texts

@st.cache_data
def load_or_build_text_index(pdf_path: str):
    doc = open_pdf(pdf_path)
    cp = cache_path_for(pdf_path)
    if os.path.exists(cp):
        with open(cp, "rb") as f:
            return pickle.load(f)
    return build_text_index(doc, pdf_path)

def render_page_image(pdf_path: str, pdf_page_1based: int, zoom: float, query: str = "") -> bytes:
    doc = fitz.open(pdf_path)
    page = doc.load_page(pdf_page_1based - 1)
    if query and len(query) >= 2:
        rects = page.search_for(query, quads=False)
        for rect in rects[:20]:
            highlight = page.add_highlight_annot(rect)
            highlight.set_colors(stroke=(1, 1, 0))
            highlight.update()
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    img_bytes = pix.tobytes("png")
    doc.close()
    return img_bytes

def search_in_texts(texts, query: str, max_hits: int = 50):
    q = query.strip().lower()
    hits = []
    if not q:
        return hits
    for idx, t in enumerate(texts):
        low = (t or "").lower()
        pos = low.find(q)
        if pos != -1:
            start = max(0, pos - 60)
            end = min(len(t), pos + 160)
            snippet = t[start:end].replace("\n", " ").strip()
            hits.append((idx + 1, snippet))
            if len(hits) >= max_hits:
                break
    return hits

def search_all_pdfs(query: str, max_per_pdf: int = 20):
    all_hits = []
    for cfg in PDF_CONFIGS:
        if not os.path.exists(cfg["path"]):
            continue
        texts = load_or_build_text_index(cfg["path"])
        hits = search_in_texts(texts, query, max_per_pdf)
        for pdf_page, snippet in hits:
            printed_pg = pdf_to_printed_page(pdf_page, cfg)
            all_hits.append({
                "pdf_id": cfg["id"], "pdf_label": cfg["label"],
                "pdf_page": pdf_page, "printed_page": printed_pg, "snippet": snippet
            })
    return all_hits

st.set_page_config(page_title="Tra cứu Dược Điển VN5", page_icon="📖", layout="wide")
st.title("📖 Tra cứu Dược Điển Việt Nam 5")
st.text("Bạn chỉ cần nhập tên và ấn enter để search không cần chỉnh thêm cái gì khác!!!")
st.warning("⚠️ **Lưu ý:** Số trang là đúng nhưng đôi khi kết quả hiển thị PDF đôi khi bị lệch vài trang nên bạn hãy thủ công click trước-sau trang để đến đúng kết quả nhé!")
missing = [c for c in PDF_CONFIGS if not os.path.exists(c["path"])]
if missing:
    st.error("Thiếu file PDF:")
    for c in missing:
        st.write(f"- {c['label']}: {c['path']}")
    st.stop()

if "pdf_id" not in st.session_state:
    st.session_state.pdf_id = PDF_CONFIGS[0]["id"]
if "page" not in st.session_state:
    st.session_state.page = 1
if "zoom" not in st.session_state:
    st.session_state.zoom = 1.5
if "highlight" not in st.session_state:
    st.session_state.highlight = ""
if "result_page" not in st.session_state:
    st.session_state.result_page = 1
if "last_query" not in st.session_state:
    st.session_state.last_query = ""

cfg = cfg_by_id[st.session_state.pdf_id]
doc = open_pdf(cfg["path"])
total_pages = doc.page_count
st.session_state.page = clamp(st.session_state.page, 1, total_pages)

c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
with c1:
    user_query = st.text_input("🔍 Tìm kiếm", placeholder="hãy search ở đây ^^", label_visibility="collapsed")
with c2:
    labels = [c["label"].replace("Dược Điển VN5 - ", "") for c in PDF_CONFIGS]
    ids = [c["id"] for c in PDF_CONFIGS]
    cur_idx = ids.index(st.session_state.pdf_id)
    chosen = st.selectbox("Tập", labels, index=cur_idx, label_visibility="collapsed")
    if ids[labels.index(chosen)] != st.session_state.pdf_id:
        st.session_state.pdf_id = ids[labels.index(chosen)]
        st.session_state.page = 1
        st.rerun()
with c3:
    new_zoom = st.select_slider("Zoom", options=[1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0], 
                                 value=st.session_state.zoom, label_visibility="collapsed")
    if new_zoom != st.session_state.zoom:
        st.session_state.zoom = new_zoom
        st.rerun()
with c4:
    highlight_on = st.checkbox("Highlight", value=True)

cfg = cfg_by_id[st.session_state.pdf_id]
doc = open_pdf(cfg["path"])
total_pages = doc.page_count

if user_query:
    if re.fullmatch(r"\d+", user_query.strip()):
        printed = int(user_query.strip())
        pdf_page = printed_to_pdf_page(printed, cfg)
        if 1 <= pdf_page <= total_pages:
            st.session_state.page = pdf_page
            st.session_state.highlight = ""
        else:
            st.warning(f"Trang {printed} ngoài phạm vi")
    else:
        st.session_state.highlight = user_query if highlight_on else ""
        if user_query != st.session_state.last_query:
            st.session_state.result_page = 1
            st.session_state.last_query = user_query
        drug_hits = search_drug_index(user_query)
        if drug_hits:
            st.success(f"Tìm thấy {len(drug_hits)} dược liệu có kết quả giống như từ khoá search của bạn - 👆 **Click vào nút 'Xem trang...' để mở đúng từ khoá search của bạn ^^**")
            results_per_page = 8
            total_result_pages = (len(drug_hits) + results_per_page - 1) // results_per_page
            start_idx = (st.session_state.result_page - 1) * results_per_page
            end_idx = start_idx + results_per_page
            page_drugs = drug_hits[start_idx:end_idx]
            cols = st.columns(4)
            for i, drug in enumerate(page_drugs):
                with cols[i % 4]:
                    with st.container(border=True):
                        st.markdown(f"**{drug['ten_viet']}** ({drug['bo_phan']})")
                        st.caption(f"*{drug['ten_latin']}*")
                        for j, pg in enumerate(drug["trang_in"]):
                            target_cfg = cfg_by_id[drug["pdf_id"]]
                            pdf_pg = printed_to_pdf_page(pg, target_cfg)
                            if st.button(f"👆 Xem trang {pg}", key=f"d_{start_idx+i}_{j}_{pg}", 
                                        type="primary", use_container_width=True):
                                st.session_state.pdf_id = drug["pdf_id"]
                                st.session_state.page = pdf_pg
                                st.rerun()
            if total_result_pages > 1:
                nav_col1, nav_col2, nav_col3 = st.columns([1, 2, 1])
                with nav_col1:
                    if st.button("⬅️ Trước", disabled=(st.session_state.result_page == 1), use_container_width=True):
                        st.session_state.result_page -= 1
                        st.rerun()
                with nav_col2:
                    st.markdown(f"**Trang {st.session_state.result_page}/{total_result_pages}**", help=f"Hiển thị {start_idx+1}-{min(end_idx, len(drug_hits))} / {len(drug_hits)} kết quả")
                with nav_col3:
                    if st.button("Sau ➡️", disabled=(st.session_state.result_page >= total_result_pages), use_container_width=True):
                        st.session_state.result_page += 1
                        st.rerun()
        else:
            all_hits = search_all_pdfs(user_query, 50)
            if all_hits:
                st.info(f"Tìm thấy {len(all_hits)} kết quả trong PDF - 👆 **Click 'Mở' để xem trang**")
                results_per_page = 6
                total_result_pages = (len(all_hits) + results_per_page - 1) // results_per_page
                start_idx = (st.session_state.result_page - 1) * results_per_page
                end_idx = start_idx + results_per_page
                page_hits = all_hits[start_idx:end_idx]
                cols = st.columns(3)
                for i, hit in enumerate(page_hits):
                    with cols[i % 3]:
                        with st.container(border=True):
                            st.caption(f"{hit['pdf_label']} | Trang {hit['printed_page']}")
                            st.write(hit["snippet"][:80] + "...")
                            if st.button("👆 Mở trang này", key=f"h_{start_idx+i}_{hit['pdf_id']}_{hit['pdf_page']}", 
                                        type="primary", use_container_width=True):
                                st.session_state.pdf_id = hit["pdf_id"]
                                st.session_state.page = hit["pdf_page"]
                                st.rerun()
                if total_result_pages > 1:
                    nav_col1, nav_col2, nav_col3 = st.columns([1, 2, 1])
                    with nav_col1:
                        if st.button("⬅️ Trước", key="prev_hits", disabled=(st.session_state.result_page == 1), use_container_width=True):
                            st.session_state.result_page -= 1
                            st.rerun()
                    with nav_col2:
                        st.markdown(f"**Trang {st.session_state.result_page}/{total_result_pages}**", help=f"Hiển thị {start_idx+1}-{min(end_idx, len(all_hits))} / {len(all_hits)} kết quả")
                    with nav_col3:
                        if st.button("Sau ➡️", key="next_hits", disabled=(st.session_state.result_page >= total_result_pages), use_container_width=True):
                            st.session_state.result_page += 1
                            st.rerun()
            else:
                st.info("Không tìm thấy kết quả.")
else:
    st.session_state.highlight = ""

st.divider()

nav1, nav2, nav3, nav4, nav5 = st.columns([1, 1, 2, 2, 4])
with nav1:
    if st.button("⬅️ Trước", key="pdf_prev", use_container_width=True):
        st.session_state.page = clamp(st.session_state.page - 1, 1, total_pages)
        st.rerun()
with nav2:
    if st.button("Sau ➡️", key="pdf_next", use_container_width=True):
        st.session_state.page = clamp(st.session_state.page + 1, 1, total_pages)
        st.rerun()
with nav3:
    go_pdf = st.number_input("PDF page", 1, total_pages, st.session_state.page, label_visibility="collapsed")
    if go_pdf != st.session_state.page:
        st.session_state.page = int(go_pdf)
        st.rerun()
with nav4:
    go_print = st.text_input("Trang thực tế", "", placeholder="Nhập Trang thực tế...", label_visibility="collapsed")
    if go_print and go_print.isdigit():
        pg = printed_to_pdf_page(int(go_print), cfg)
        if 1 <= pg <= total_pages and pg != st.session_state.page:
            st.session_state.page = pg
            st.rerun()
with nav5:
    cur_printed = pdf_to_printed_page(st.session_state.page, cfg)
    st.markdown(f"📄 **PDF {st.session_state.page}/{total_pages}** | Trang thực tế: **{cur_printed}**")

highlight_q = st.session_state.highlight if highlight_on else ""
img_bytes = render_page_image(cfg["path"], st.session_state.page, st.session_state.zoom, highlight_q)
st.image(img_bytes, use_container_width=True)

st.divider()
st.markdown(
    """
    <div style="text-align: center; color: #888; padding: 10px;">
        Developed by <strong>Văn Quân Bùi</strong> |
        <a href="https://www.facebook.com/Thewind1104" target="_blank">Facebook</a> |
        <a href="https://vanquanbui.vercel.app" target="_blank">Website</a>
    </div>
    """,
    unsafe_allow_html=True
)
