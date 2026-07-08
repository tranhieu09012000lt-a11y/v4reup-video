import streamlit as st
import os
import subprocess
import tempfile
import zipfile
import time
import gc
import concurrent.futures
import random
import cv2
import numpy as np

# =========================================================
# KHỞI TẠO SESSION STATE – AN TOÀN TUYỆT ĐỐI
# =========================================================
st.set_page_config(
    page_title="🎬 Ultimate Media Processor Pro",
    page_icon="🎥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

if 'log_messages' not in st.session_state:
    st.session_state.log_messages = []
if 'apply_random' not in st.session_state:
    st.session_state.apply_random = True
if 'remove_logo' not in st.session_state:
    st.session_state.remove_logo = False
if 'template' not in st.session_state:
    st.session_state.template = 'none'

def add_log(msg, level='info'):
    if 'log_messages' not in st.session_state:
        st.session_state.log_messages = []
    st.session_state.log_messages.append((time.strftime('%H:%M:%S'), msg, level))

# =========================================================
# CSS CAPCUT PRO
# =========================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    * { font-family: 'Inter', sans-serif; box-sizing: border-box; }
    .stApp { background-color: #0d0d0d; color: #ffffff; padding: 0; }
    .main-header {
        background: linear-gradient(135deg, #1a1a1a 0%, #2a2a2a 100%);
        padding: 1.5rem 2rem;
        border-radius: 0 0 24px 24px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.6);
        margin-bottom: 2rem;
        border-bottom: 2px solid #00ffcc;
    }
    .main-header h1 {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #00ffcc, #00b3ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        display: inline-block;
    }
    .main-header p { color: #aaa; margin: 0.2rem 0 0 0; font-size: 1rem; }
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background-color: #1a1a1a;
        border-radius: 16px;
        padding: 6px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.5);
        margin-bottom: 1.5rem;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 12px;
        padding: 0.6rem 1.4rem;
        font-weight: 500;
        color: #aaa;
        transition: all 0.2s;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #00ffcc, #0099ff);
        color: #000 !important;
        font-weight: 600;
        box-shadow: 0 4px 16px rgba(0, 255, 204, 0.3);
    }
    .stButton>button {
        background: linear-gradient(135deg, #1a1a1a, #2a2a2a);
        color: white;
        border: 1px solid #00ffcc;
        border-radius: 12px;
        padding: 0.6rem 1.8rem;
        font-weight: 600;
        transition: all 0.25s;
        box-shadow: 0 4px 12px rgba(0, 255, 204, 0.15);
        width: 100%;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0, 255, 204, 0.4);
        background: #1f1f1f;
    }
    .stFileUploader>div>div {
        border: 2px dashed #00ffcc !important;
        border-radius: 16px !important;
        background: #141414 !important;
        padding: 2rem !important;
    }
    .stFileUploader>div>div:hover {
        border-color: #00b3ff !important;
        background: #1a1a1a !important;
    }
    .stProgress > div > div {
        background: linear-gradient(90deg, #00ffcc, #0099ff) !important;
        border-radius: 12px;
    }
    .stAlert { border-radius: 12px; border-left: 6px solid #00ffcc; }
    .stSelectbox > div > div, .stTextInput > div > div > input {
        background-color: #1a1a1a !important;
        color: white !important;
        border-radius: 12px;
        border: 1px solid #333;
    }
    .stSelectbox > div > div:focus, .stTextInput > div > div > input:focus {
        border-color: #00ffcc !important;
        box-shadow: 0 0 0 2px rgba(0,255,204,0.2);
    }
    .stCheckbox > label { color: #ddd; font-weight: 500; }
    .video-preview {
        border-radius: 16px;
        overflow: hidden;
        box-shadow: 0 8px 30px rgba(0,0,0,0.7);
        border: 1px solid #333;
    }
    .footer {
        margin-top: 3rem;
        text-align: center;
        color: #555;
        font-size: 0.9rem;
        border-top: 1px solid #1f1f1f;
        padding-top: 1.5rem;
    }
    @media (max-width: 768px) {
        .main-header h1 { font-size: 1.6rem; }
        .stTabs [data-baseweb="tab"] { padding: 0.4rem 0.8rem; font-size: 0.85rem; }
    }
</style>
""", unsafe_allow_html=True)

# =========================================================
# TIÊU ĐỀ
# =========================================================
st.markdown("""
<div class="main-header">
    <h1>🎬 Ultimate Media Processor Pro</h1>
    <p>⚡ Tối ưu video hàng loạt · Giữ nguyên chất lượng · Tương thích iPhone</p>
</div>
""", unsafe_allow_html=True)

# =========================================================
# KIỂM TRA FFMPEG
# =========================================================
def check_ffmpeg():
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        return True
    except:
        return False

if check_ffmpeg():
    add_log("✅ FFmpeg đã sẵn sàng", 'success')
else:
    add_log("⚠️ FFmpeg không có, video export có thể thất bại", 'warning')

# =========================================================
# XỬ LÝ VIDEO VỚI OPENCV + FFMPEG
# =========================================================
def process_video_opencv(input_path, output_path, settings):
    try:
        # Đọc video bằng OpenCV
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            add_log("❌ Không thể mở video", 'error')
            return None
        
        # Lấy thông số
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Tạo video writer tạm (dùng raw video)
        temp_raw = tempfile.mktemp(suffix='.avi')
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(temp_raw, fourcc, fps, (width, height))
        
        # Biến thiên: thay đổi tốc độ bằng cách bỏ/sao chép frame
        speed_factor = random.uniform(1.025, 1.045) if settings.get('apply_random', True) else 1.0
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            # Thêm nhiễu nhẹ nếu bật random
            if settings.get('apply_random', True):
                noise = np.random.normal(0, 1.5, frame.shape).astype(np.uint8)
                frame = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)
            
            # Điều chỉnh tốc độ: skip hoặc duplicate frame
            if speed_factor > 1.0:
                # Tăng tốc: bỏ bớt frame
                if random.random() < (1.0 - 1.0/speed_factor):
                    continue
            else:
                # Giảm tốc: lặp frame
                repeat = int(1.0/speed_factor)
                for _ in range(repeat):
                    out.write(frame)
                continue
            
            out.write(frame)
            frame_count += 1
        
        cap.release()
        out.release()
        
        # Chuyển sang MP4 bằng FFmpeg (giữ nguyên chất lượng)
        cmd = [
            'ffmpeg', '-i', temp_raw,
            '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.0',
            '-crf', '18', '-preset', 'medium',
            '-c:a', 'aac', '-b:a', '128k', '-ar', '44100',
            '-movflags', '+faststart',
            '-metadata:g', 'encoder="Apple iOS 17.5.1 QuickTime"',
            '-metadata:g', 'handler_name="VideoHandler"',
            output_path
        ]
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=300)
        
        # Xóa file raw
        if os.path.exists(temp_raw):
            os.remove(temp_raw)
        
        add_log("✅ Xử lý thành công: " + os.path.basename(output_path), 'success')
        return output_path
    
    except subprocess.TimeoutExpired:
        add_log("⏰ Xử lý quá lâu (>5 phút)", 'error')
        return None
    except Exception as e:
        add_log("❌ Lỗi xử lý: " + str(e)[:150], 'error')
        return None

def process_videos_parallel(input_paths, settings, output_dir):
    processed = []
    total = len(input_paths)
    progress = st.progress(0)
    status = st.empty()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        futures = {}
        for idx, path in enumerate(input_paths):
            out = os.path.join(output_dir, f"{os.path.splitext(os.path.basename(path))[0]}_out.mp4")
            futures[ex.submit(process_video_opencv, path, out, settings)] = idx
        for idx, future in enumerate(concurrent.futures.as_completed(futures)):
            status.text(f"🔄 Đang xử lý {idx+1}/{total}...")
            progress.progress((idx+1)/total)
            try:
                result = future.result()
                if result:
                    processed.append(result)
                else:
                    add_log(f"⚠️ Bỏ qua file #{idx+1}", 'warning')
            except Exception as e:
                add_log(f"❌ Lỗi luồng: {str(e)[:80]}", 'error')
            gc.collect()
    progress.empty()
    status.empty()
    return processed

def create_zip(file_paths, zip_name):
    zip_path = os.path.join(tempfile.gettempdir(), zip_name)
    with zipfile.ZipFile(zip_path, 'w') as z:
        for f in file_paths:
            z.write(f, os.path.basename(f))
    return zip_path

# =========================================================
# GIAO DIỆN
# =========================================================
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📥 Tải & Xử lý", "⚙️ Biến thiên", "🧹 Khử Logo", "🎞️ Templates", "📖 Hướng dẫn"]
)

with tab1:
    st.subheader("📥 Tải xuống tự động & Tối ưu hàng loạt")
    uploaded_files = st.file_uploader(
        "📂 Tải video lên (mp4, mov, avi, mkv)",
        accept_multiple_files=True,
        type=['mp4', 'mov', 'avi', 'mkv', 'webm']
    )
    col1, col2 = st.columns(2)
    with col1:
        process_btn = st.button("🚀 Bắt đầu xử lý", use_container_width=True)
    with col2:
        clear_btn = st.button("🗑️ Xóa danh sách", use_container_width=True)

    if clear_btn:
        st.session_state.log_messages = []
        st.rerun()

    if process_btn:
        if not uploaded_files:
            st.warning("⚠️ Vui lòng tải lên ít nhất một video.")
        else:
            temp_dir = tempfile.mkdtemp()
            input_paths = []
            for file in uploaded_files:
                file_path = os.path.join(temp_dir, file.name)
                with open(file_path, "wb") as f:
                    f.write(file.getbuffer())
                input_paths.append(file_path)
            st.success("✅ Đã tải lên " + str(len(uploaded_files)) + " file.")

            settings = {
                'apply_random': st.session_state.apply_random,
                'remove_logo': st.session_state.remove_logo,
                'template': st.session_state.template,
            }
            output_dir = tempfile.mkdtemp()
            add_log("📦 Bắt đầu xử lý " + str(len(input_paths)) + " video...", 'info')
            processed = process_videos_parallel(input_paths, settings, output_dir)

            if processed:
                st.success("✅ Xử lý thành công " + str(len(processed)) + "/" + str(len(input_paths)) + " video.")
                zip_path = create_zip(processed, "processed_videos.zip")
                with open(zip_path, "rb") as f:
                    st.download_button("📦 Tải xuống tất cả (ZIP)", data=f,
                                       file_name="processed_videos.zip", mime="application/zip",
                                       use_container_width=True)
                for p in processed:
                    with open(p, "rb") as f:
                        st.download_button("⬇️ " + os.path.basename(p), data=f,
                                           file_name=os.path.basename(p), mime="video/mp4",
                                           use_container_width=True)
                if len(processed) == 1:
                    st.video(processed[0], format="video/mp4", start_time=0)
            else:
                st.error("❌ Không có video nào được xử lý thành công. Kiểm tra log bên dưới.")

    # Log
    if st.session_state.log_messages:
        with st.expander("📋 Xem chi tiết quá trình xử lý", expanded=False):
            for t, msg, lvl in st.session_state.log_messages:
                if lvl == "error":
                    st.error(f"[{t}] {msg}")
                elif lvl == "warning":
                    st.warning(f"[{t}] {msg}")
                else:
                    st.info(f"[{t}] {msg}")

with tab2:
    st.subheader("⚙️ Lõi biến thiên kỹ thuật số")
    on = st.checkbox("✅ Bật chế độ biến thiên ngẫu nhiên (tốc độ + nhiễu)", value=st.session_state.apply_random)
    st.session_state.apply_random = on
    if on:
        st.success("Mỗi video sẽ có tốc độ và nhiễu khác nhau – giữ nguyên chất lượng gốc.")
    else:
        st.info("Tắt biến thiên, video được xử lý tiêu chuẩn.")

with tab3:
    st.subheader("🧹 Khử Logo động")
    st.info("Tính năng xóa logo sẽ được cập nhật trong phiên bản tới (dùng OpenCV + Inpainting).")

with tab4:
    st.subheader("🎞️ Smart Templates")
    template = st.selectbox(
        "Chọn template:",
        ["none", "cinematic", "universal"],
        format_func=lambda x: {
            "none": "Không áp dụng",
            "cinematic": "🎬 Review Phim (Cinematic)",
            "universal": "📱 Universal Canvas (9:16)"
        }[x]
    )
    st.session_state.template = template
    if template == "universal":
        st.info("📱 Chuyển mọi video về tỷ lệ 9:16 (đang phát triển)")
    elif template == "cinematic":
        st.info("🎞️ Lọc màu điện ảnh (đang phát triển)")

with tab5:
    st.subheader("📖 Hướng dẫn sử dụng")
    st.markdown("""
    **✨ Hướng dẫn nhanh**
    1. **Tải video** – chọn file từ máy hoặc iPhone.
    2. **Cài đặt** – bật/tắt biến thiên, chọn template (nếu muốn).
    3. **Xử lý** – bấm "Bắt đầu xử lý", đợi vài phút.
    4. **Tải về** – bấm vào tên video để lưu, hoặc ZIP để tải tất cả.
    5. **Trên iPhone**: nhấn giữ nút tải → chọn "Lưu vào Ảnh".

    **⚠️ Lưu ý**
    - Video quá lớn (>200MB) có thể bị timeout.
    - Định dạng đầu ra luôn là `.mp4` (H.264/AAC), tương thích iOS.
    - Nếu gặp lỗi, xem chi tiết ở phần Log bên dưới.
    """)

# =========================================================
# FOOTER
# =========================================================
st.markdown("""
<div class="footer">
    🚀 Ultimate Media Processor Pro v7.0 · 0đ · Ổn định tuyệt đối · Không cần mật khẩu
</div>
""", unsafe_allow_html=True)