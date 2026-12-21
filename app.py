import asyncio
import concurrent.futures
import edge_tts
import streamlit as st

st.set_page_config(
    page_title="Chuyển Văn Bản Thành Giọng Nói Miễn Phí",
    page_icon="🎙️",
    layout="wide",
)

VOICE_PRESETS = {
    "Tiếng Việt — Hoài My (Nữ miền Bắc, tự nhiên)": {
        "voice": "vi-VN-HoaiMyNeural",
        "rate": 0,
        "pitch": 0,
        "sample": "Xin chào, đây là giọng đọc Hoài My phiên bản tự nhiên. Giọng này hoạt động mượt mà trên Cốc Cốc và mọi trình duyệt.",
    },
    "Tiếng Việt — Hoài My (Nữ giảng bài, chậm dịu)": {
        "voice": "vi-VN-HoaiMyNeural",
        "rate": -10,
        "pitch": -2,
        "sample": "Xin chào các bạn. Trong bài học hôm nay, chúng ta sẽ cùng tìm hiểu từng bước một cách rõ ràng và dễ tiếp thu.",
    },
    "Tiếng Việt — Hoài My (Nữ tin tức / Review, nhanh sáng)": {
        "voice": "vi-VN-HoaiMyNeural",
        "rate": 10,
        "pitch": 3,
        "sample": "Chào mừng bạn quay trở lại với bản tin hôm nay! Hãy cùng điểm qua những thông tin nổi bật nhất trong ngày.",
    },
    "Tiếng Việt — Nam Minh (Nam miền Bắc, tự nhiên)": {
        "voice": "vi-VN-NamMinhNeural",
        "rate": 0,
        "pitch": 0,
        "sample": "Xin chào, đây là giọng đọc Nam Minh phiên bản tự nhiên, phù hợp cho thuyết trình và video hướng dẫn.",
    },
    "Tiếng Việt — Nam Minh (Nam trầm ấm, kể chuyện)": {
        "voice": "vi-VN-NamMinhNeural",
        "rate": -10,
        "pitch": -6,
        "sample": "Đêm xuống, cả con phố trở nên yên tĩnh lạ thường. Đây là giọng đọc trầm ấm dành cho nội dung kể chuyện và thuyết minh.",
    },
    "Tiếng Việt — Nam Minh (Nam review nhanh, rõ chữ)": {
        "voice": "vi-VN-NamMinhNeural",
        "rate": 15,
        "pitch": 2,
        "sample": "Chỉ trong vài phút tới, mình sẽ tóm tắt toàn bộ nội dung chính một cách ngắn gọn và dễ hiểu nhất.",
    },
    "Tiếng Anh (Mỹ) — Aria (Nữ)": {
        "voice": "en-US-AriaNeural",
        "rate": 0,
        "pitch": 0,
        "sample": "Hello! This is Aria speaking. You can use this voice on any web browser without limits.",
    },
    "Tiếng Anh (Mỹ) — Guy (Nam)": {
        "voice": "en-US-GuyNeural",
        "rate": 0,
        "pitch": 0,
        "sample": "Hello! This is Guy speaking. Paste any text you like and download the MP3 file directly.",
    },
    "Tiếng Anh (Anh) — Sonia (Nữ)": {
        "voice": "en-GB-SoniaNeural",
        "rate": 0,
        "pitch": 0,
        "sample": "Hello! This is Sonia with a British accent, ready to read your text.",
    },
    "Tiếng Trung — Xiaoxiao (Nữ)": {
        "voice": "zh-CN-XiaoxiaoNeural",
        "rate": 0,
        "pitch": 0,
        "sample": "你好，这是晓晓的语音测试，欢迎使用免费文字转语音工具。",
    },
    "Tiếng Nhật — Nanami (Nữ)": {
        "voice": "ja-JP-NanamiNeural",
        "rate": 0,
        "pitch": 0,
        "sample": "こんにちは、ナナミです。テキストを自然な音声に変換します。",
    },
    "Tiếng Hàn — SunHi (Nữ)": {
        "voice": "ko-KR-SunHiNeural",
        "rate": 0,
        "pitch": 0,
        "sample": "안녕하세요, 선희입니다. 원하는 문장을 입력하고 음성으로 변환해 보세요.",
    },
}


def format_srt_time(ticks_100ns: int) -> str:
    total_ms = int(ticks_100ns / 10_000)
    hours = total_ms // 3_600_000
    minutes = (total_ms % 3_600_000) // 60_000
    seconds = (total_ms % 60_000) // 1_000
    ms = total_ms % 1_000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{ms:03d}"


def build_srt(boundaries: list) -> str:
    sentence_events = [b for b in boundaries if b.get("type") == "SentenceBoundary"]
    word_events = [b for b in boundaries if b.get("type") == "WordBoundary"]

    blocks = []
    if sentence_events:
        for idx, ev in enumerate(sentence_events, start=1):
            start = format_srt_time(ev["offset"])
            end = format_srt_time(ev["offset"] + ev["duration"])
            blocks.append(f"{idx}\n{start} --> {end}\n{ev['text'].strip()}\n")
    elif word_events:
        idx = 1
        group = []
        for i, ev in enumerate(word_events):
            group.append(ev)
            word_text = ev["text"].strip()
            is_end = (
                len(group) >= 10
                or (len(group) >= 5 and word_text.endswith((".", "!", "?", ";", ",")))
                or i == len(word_events) - 1
            )
            if is_end:
                start = format_srt_time(group[0]["offset"])
                end = format_srt_time(group[-1]["offset"] + group[-1]["duration"])
                line = " ".join(w["text"].strip() for w in group)
                blocks.append(f"{idx}\n{start} --> {end}\n{line}\n")
                idx += 1
                group = []
    return "\n".join(blocks)


async def generate_tts(text: str, voice_id: str, rate_str: str, pitch_str: str, vol_str: str):
    communicate = edge_tts.Communicate(
        text,
        voice=voice_id,
        rate=rate_str,
        pitch=pitch_str,
        volume=vol_str,
    )
    audio_bytes = bytearray()
    boundaries = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes.extend(chunk["data"])
        elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
            boundaries.append(chunk)
    return bytes(audio_bytes), build_srt(boundaries)


def run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor() as pool:
        return pool.submit(asyncio.run, coro).result()


default_voice = list(VOICE_PRESETS.keys())[0]
if "voice_choice" not in st.session_state:
    st.session_state["voice_choice"] = default_voice
if "rate_val" not in st.session_state:
    st.session_state["rate_val"] = VOICE_PRESETS[default_voice]["rate"]
if "pitch_val" not in st.session_state:
    st.session_state["pitch_val"] = VOICE_PRESETS[default_voice]["pitch"]
if "vol_val" not in st.session_state:
    st.session_state["vol_val"] = 0
if "script_text" not in st.session_state:
    st.session_state["script_text"] = ""
if "last_file_key" not in st.session_state:
    st.session_state["last_file_key"] = None


def on_voice_change():
    preset = VOICE_PRESETS[st.session_state["voice_choice"]]
    st.session_state["rate_val"] = preset["rate"]
    st.session_state["pitch_val"] = preset["pitch"]


st.title("🎙️ Chuyển Văn Bản Thành Giọng Nói AI (Miễn Phí — Không Giới Hạn)")
st.caption("Hoạt động trên Cốc Cốc, Chrome, Edge, Safari và điện thoại — Nghe trực tiếp & tải MP3 / phụ đề SRT.")

col_left, col_right = st.columns([1.45, 1])

with col_left:
    uploaded_file = st.file_uploader(
        "Mở nhanh từ tệp văn bản (.txt, .md)", type=["txt", "md"]
    )
    if uploaded_file is not None:
        file_key = (uploaded_file.name, uploaded_file.size)
        if file_key != st.session_state["last_file_key"]:
            st.session_state["script_text"] = uploaded_file.read().decode(
                "utf-8", errors="ignore"
            )
            st.session_state["last_file_key"] = file_key

    text_input = st.text_area(
        "Nội dung văn bản",
        height=310,
        key="script_text",
        placeholder="Dán toàn bộ kịch bản, bài giảng hoặc truyện dài bất kỳ vào đây...",
    )

    cleaned_preview = text_input.strip()
    word_cnt = len(cleaned_preview.split()) if cleaned_preview else 0
    char_cnt = len(cleaned_preview)
    est_mins = word_cnt / max(100, 195 * (1 + st.session_state["rate_val"] / 100))
    st.caption(
        f"Thống kê: **{word_cnt:,} từ** • **{char_cnt:,} ký tự** • Ước tính thời lượng: **~{est_mins:.1f} phút**"
    )

    voice_label = st.selectbox(
        "Chọn giọng đọc & phong cách",
        options=list(VOICE_PRESETS.keys()),
        key="voice_choice",
        on_change=on_voice_change,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        rate = st.slider("Tốc độ (%)", min_value=-50, max_value=50, step=5, key="rate_val")
    with c2:
        pitch = st.slider("Cao độ (Hz)", min_value=-20, max_value=20, step=1, key="pitch_val")
    with c3:
        vol = st.slider("Âm lượng (%)", min_value=-50, max_value=50, step=5, key="vol_val")

    btn_col1, btn_col2 = st.columns([2, 1])
    with btn_col1:
        generate_btn = st.button("▶ Chuyển đổi toàn bộ văn bản", type="primary")
    with btn_col2:
        sample_btn = st.button("🔊 Nghe thử giọng này")

with col_right:
    st.subheader("Kết quả âm thanh")

    if sample_btn:
        preset = VOICE_PRESETS[voice_label]
        with st.spinner("Đang tạo đoạn nghe thử..."):
            try:
                sample_mp3, _ = run_async(
                    generate_tts(
                        preset["sample"],
                        preset["voice"],
                        f"{rate:+d}%",
                        f"{pitch:+d}Hz",
                        f"{vol:+d}%",
                    )
                )
                st.session_state["sample_mp3"] = sample_mp3
                st.session_state["sample_label"] = voice_label
            except Exception as err:
                st.error(f"Không tạo được đoạn thử, vui lòng bấm thử lại. Chi tiết: {err}")

    if "sample_mp3" in st.session_state:
        st.info(f"Nghe thử: {st.session_state['sample_label']}")
        st.audio(st.session_state["sample_mp3"], format="audio/mpeg")

    if generate_btn:
        cleaned = text_input.strip()
        if not cleaned:
            st.warning("Vui lòng nhập hoặc tải lên văn bản trước khi chuyển đổi.")
        else:
            preset = VOICE_PRESETS[voice_label]
            with st.spinner("Đang tạo giọng nói từ máy chủ AI, vui lòng chờ..."):
                try:
                    mp3_data, srt_data = run_async(
                        generate_tts(
                            cleaned,
                            preset["voice"],
                            f"{rate:+d}%",
                            f"{pitch:+d}Hz",
                            f"{vol:+d}%",
                        )
                    )
                    st.session_state["mp3_data"] = mp3_data
                    st.session_state["srt_data"] = srt_data
                    st.session_state["summary"] = (
                        f"Hoàn tất! {len(cleaned.split()):,} từ ({len(cleaned):,} ký tự) — {voice_label}."
                    )
                except Exception as err:
                    st.error(
                        f"Kết nối tới máy chủ giọng đọc bị gián đoạn. Hãy thử bấm lại một lần nữa. Chi tiết: {err}"
                    )

    if "mp3_data" in st.session_state:
        st.success(st.session_state["summary"])
        st.audio(st.session_state["mp3_data"], format="audio/mpeg")
        st.download_button(
            label="⬇️ Tải file âm thanh (.mp3)",
            data=st.session_state["mp3_data"],
            file_name="giong_doc.mp3",
            mime="audio/mpeg",
        )
        if st.session_state.get("srt_data"):
            st.download_button(
                label="⬇️ Tải phụ đề khớp giọng (.srt)",
                data=st.session_state["srt_data"].encode("utf-8"),
                file_name="phu_de.srt",
                mime="text/plain",
            )
    else:
        st.write("Bấm **Nghe thử giọng này** hoặc **Chuyển đổi toàn bộ văn bản** để phát âm thanh và tải file MP3 tại đây.")
