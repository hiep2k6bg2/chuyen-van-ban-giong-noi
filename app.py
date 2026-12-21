import asyncio
import concurrent.futures
import re
import time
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


def split_text_for_parallel(text: str, max_chars: int = 800) -> list[str]:
    """Chia văn bản dài theo đoạn và câu để xử lý song song mà không cắt ngang câu."""
    paragraphs = [p.strip() for p in re.split(r"\n+", text) if p.strip()]
    chunks = []
    current = ""

    def flush():
        nonlocal current
        if current.strip() and re.search(r"[^\W_]", current):
            chunks.append(current.strip())
        current = ""

    for para in paragraphs:
        if len(para) <= max_chars:
            candidate = f"{current}\n{para}".strip() if current else para
            if len(candidate) <= max_chars:
                current = candidate
            else:
                flush()
                current = para
            continue

        sentences = re.findall(r"[^.!?…;]+[.!?…;]*\s*", para) or [para]
        for sent in sentences:
            sent = sent.strip()
            if not sent:
                continue
            if len(sent) <= max_chars:
                candidate = f"{current} {sent}".strip() if current else sent
                if len(candidate) <= max_chars:
                    current = candidate
                else:
                    flush()
                    current = sent
            else:
                flush()
                words = sent.split()
                buf = ""
                for w in words:
                    if len(buf) + len(w) + 1 <= max_chars:
                        buf = f"{buf} {w}".strip()
                    else:
                        if buf and re.search(r"[^\W_]", buf):
                            chunks.append(buf)
                        buf = w
                if buf:
                    current = buf

    flush()
    return chunks


def get_mp3_duration_100ns(data: bytes) -> int:
    """Đo chính xác độ dài (đơn vị 100ns) của đoạn MP3 để khớp mốc phụ đề SRT."""
    if not data:
        return 0
    pos = 0
    n = len(data)
    if n >= 10 and data[:3] == b"ID3":
        size = (
            ((data[6] & 0x7F) << 21)
            | ((data[7] & 0x7F) << 14)
            | ((data[8] & 0x7F) << 7)
            | (data[9] & 0x7F)
        )
        pos = 10 + size

    bitrate_v1_l3 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0]
    bitrate_v2_l3 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0]
    sr_table = {
        3: [44100, 48000, 32000, 0],
        2: [22050, 24000, 16000, 0],
        0: [11025, 12000, 8000, 0],
    }

    total_seconds = 0.0
    while pos + 4 <= n:
        b0 = data[pos]
        b1 = data[pos + 1]
        if b0 != 0xFF or (b1 & 0xE0) != 0xE0:
            pos += 1
            continue
        ver_id = (b1 >> 3) & 0x03
        layer = (b1 >> 1) & 0x03
        b2 = data[pos + 2]
        br_idx = (b2 >> 4) & 0x0F
        sr_idx = (b2 >> 2) & 0x03
        padding = (b2 >> 1) & 0x01

        if ver_id == 1 or layer != 1 or br_idx in (0, 15) or sr_idx == 3:
            pos += 1
            continue

        sr = sr_table[ver_id][sr_idx]
        if ver_id == 3:
            br = bitrate_v1_l3[br_idx] * 1000
            samples = 1152
            frame_len = (144 * br) // sr + padding
        else:
            br = bitrate_v2_l3[br_idx] * 1000
            samples = 576
            frame_len = (72 * br) // sr + padding

        if frame_len < 4:
            pos += 1
            continue

        total_seconds += samples / sr
        pos += frame_len

    if total_seconds <= 0:
        total_seconds = n / 6000.0
    return int(total_seconds * 10_000_000)


async def synthesize_one_chunk(
    index: int,
    chunk_text: str,
    voice_id: str,
    rate_str: str,
    pitch_str: str,
    vol_str: str,
    semaphore: asyncio.Semaphore,
):
    last_err = None
    for attempt in range(3):
        try:
            async with semaphore:
                communicate = edge_tts.Communicate(
                    chunk_text,
                    voice=voice_id,
                    rate=rate_str,
                    pitch=pitch_str,
                    volume=vol_str,
                )
                audio_bytes = bytearray()
                boundaries = []
                async for item in communicate.stream():
                    if item["type"] == "audio":
                        audio_bytes.extend(item["data"])
                    elif item["type"] in ("WordBoundary", "SentenceBoundary"):
                        boundaries.append(item)
                if not audio_bytes:
                    raise RuntimeError("Không nhận được âm thanh từ máy chủ.")
                return index, bytes(audio_bytes), boundaries
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(0.6 * (attempt + 1))
    raise last_err


async def generate_tts_parallel(
    text: str,
    voice_id: str,
    rate_str: str,
    pitch_str: str,
    vol_str: str,
    max_workers: int = 6,
    on_progress=None,
):
    chunks = split_text_for_parallel(text, max_chars=800)
    if not chunks:
        return b"", ""

    semaphore = asyncio.Semaphore(max(1, min(max_workers, 8)))
    tasks = [
        asyncio.create_task(
            synthesize_one_chunk(i, ch, voice_id, rate_str, pitch_str, vol_str, semaphore)
        )
        for i, ch in enumerate(chunks)
    ]

    results = [None] * len(chunks)
    completed = 0
    try:
        for coro in asyncio.as_completed(tasks):
            idx, audio_part, boundaries_part = await coro
            results[idx] = (audio_part, boundaries_part)
            completed += 1
            if on_progress is not None:
                try:
                    on_progress(completed, len(chunks))
                except Exception:
                    pass
    finally:
        for t in tasks:
            if not t.done():
                t.cancel()

    merged_audio = bytearray()
    merged_boundaries = []
    offset_ticks = 0

    for audio_part, boundaries_part in results:
        merged_audio.extend(audio_part)
        for b in boundaries_part:
            shifted = dict(b)
            shifted["offset"] = b["offset"] + offset_ticks
            merged_boundaries.append(shifted)
        offset_ticks += get_mp3_duration_100ns(audio_part)

    return bytes(merged_audio), build_srt(merged_boundaries)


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
if "workers_val" not in st.session_state:
    st.session_state["workers_val"] = 6
if "script_text" not in st.session_state:
    st.session_state["script_text"] = ""
if "last_file_key" not in st.session_state:
    st.session_state["last_file_key"] = None


def on_voice_change():
    preset = VOICE_PRESETS[st.session_state["voice_choice"]]
    st.session_state["rate_val"] = preset["rate"]
    st.session_state["pitch_val"] = preset["pitch"]


st.title("🎙️ Chuyển Văn Bản Thành Giọng Nói AI (Tốc Độ Cao — Miễn Phí)")
st.caption("Xử lý đa luồng song song giúp xuất file MP3 và phụ đề SRT nhanh gấp 4–5 lần trên mọi trình duyệt.")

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
        height=300,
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

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        rate = st.slider("Tốc độ (%)", min_value=-50, max_value=50, step=5, key="rate_val")
    with c2:
        pitch = st.slider("Cao độ (Hz)", min_value=-20, max_value=20, step=1, key="pitch_val")
    with c3:
        vol = st.slider("Âm lượng (%)", min_value=-50, max_value=50, step=5, key="vol_val")
    with c4:
        workers = st.slider(
            "Luồng xử lý",
            min_value=1,
            max_value=8,
            step=1,
            key="workers_val",
            help="Số đoạn xử lý song song cùng lúc. 5–6 luồng là nhanh và ổn định nhất.",
        )

    btn_col1, btn_col2 = st.columns([2, 1])
    with btn_col1:
        generate_btn = st.button("⚡ Tạo & Xuất MP3 nhanh", type="primary")
    with btn_col2:
        sample_btn = st.button("🔊 Nghe thử giọng này")

with col_right:
    st.subheader("Kết quả âm thanh")

    if sample_btn:
        preset = VOICE_PRESETS[voice_label]
        with st.spinner("Đang tạo đoạn nghe thử..."):
            try:
                sample_mp3, _ = run_async(
                    generate_tts_parallel(
                        preset["sample"],
                        preset["voice"],
                        f"{rate:+d}%",
                        f"{pitch:+d}Hz",
                        f"{vol:+d}%",
                        max_workers=1,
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
            progress_bar = st.progress(0, text="Đang chia đoạn và gửi xử lý song song...")
            start_t = time.perf_counter()

            def update_progress(done: int, total: int):
                pct = int((done / total) * 100)
                progress_bar.progress(pct, text=f"Đang xử lý song song: {done}/{total} đoạn ({pct}%)...")

            try:
                mp3_data, srt_data = run_async(
                    generate_tts_parallel(
                        cleaned,
                        preset["voice"],
                        f"{rate:+d}%",
                        f"{pitch:+d}Hz",
                        f"{vol:+d}%",
                        max_workers=workers,
                        on_progress=update_progress,
                    )
                )
                elapsed = time.perf_counter() - start_t
                progress_bar.empty()
                st.session_state["mp3_data"] = mp3_data
                st.session_state["srt_data"] = srt_data
                st.session_state["summary"] = (
                    f"Hoàn tất trong {elapsed:.1f} giây! {len(cleaned.split()):,} từ "
                    f"({len(cleaned):,} ký tự) — {voice_label}."
                )
            except Exception as err:
                progress_bar.empty()
                st.error(
                    f"Kết nối tới máy chủ giọng đọc bị gián đoạn. Hãy giảm 'Luồng xử lý' xuống 3–4 rồi thử lại. Chi tiết: {err}"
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
        st.write("Bấm **Nghe thử giọng này** hoặc **Tạo & Xuất MP3 nhanh** để phát âm thanh và tải file MP3 tại đây.")
