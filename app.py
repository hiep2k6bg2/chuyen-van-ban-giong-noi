import asyncio
import concurrent.futures
import hashlib
import random
import re
import time
import edge_tts
import streamlit as st

st.set_page_config(
    page_title="Chuyển Văn Bản Thành Giọng Nói Miễn Phí",
    page_icon="🎙️",
    layout="wide",
)

CATEGORIES = [
    "Giọng Nam Tiếng Việt",
    "Giọng Nữ Tiếng Việt",
    "Ngoại ngữ",
    "Tất cả",
]

VOICE_PRESETS = {
    # --- 8 GIỌNG NAM THUẦN VIỆT (TINH CHỈNH TỪ NAM MINH NEURAL) ---
    "Nam Việt — Nam Minh (Chuẩn, tự nhiên)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "vi-VN-NamMinhNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nam miền Bắc chuẩn, cân bằng, dùng tốt cho mọi nội dung.",
        "sample": "Xin chào, đây là giọng nam Nam Minh phiên bản chuẩn tự nhiên, rõ chữ và dễ nghe.",
    },
    "Nam Việt — Nam Minh (Giảng bài / Thuyết trình)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "vi-VN-NamMinhNeural",
        "rate": -10,
        "pitch": -1,
        "desc": "Nhịp vừa phải, tách ý rõ ràng, hợp làm video bài giảng và thuyết trình.",
        "sample": "Xin chào các bạn. Trong bài học hôm nay, chúng ta sẽ cùng phân tích từng bước một cách thật rõ ràng.",
    },
    "Nam Việt — Nam Minh (Trầm ấm kể chuyện)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "vi-VN-NamMinhNeural",
        "rate": -12,
        "pitch": -6,
        "desc": "Âm sắc trầm ấm, chậm rãi, hợp đọc truyện, tản văn và phim tài liệu.",
        "sample": "Đêm xuống, cả con phố trở nên yên tĩnh lạ thường. Đây là giọng nam trầm ấm dành cho nội dung kể chuyện.",
    },
    "Nam Việt — Nam Minh (Radio / Đêm khuya trầm sâu)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "vi-VN-NamMinhNeural",
        "rate": -18,
        "pitch": -12,
        "desc": "Giọng rất trầm và sâu, tốc độ khoan thai kiểu podcast đêm khuya hoặc truyện ma.",
        "sample": "Có những câu chuyện chỉ thực sự bắt đầu khi thành phố đã lên đèn và màn đêm buông xuống.",
    },
    "Nam Việt — Nam Minh (Thanh niên trẻ, sáng giọng)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "vi-VN-NamMinhNeural",
        "rate": 5,
        "pitch": 8,
        "desc": "Tông giọng cao và trẻ trung hơn, hợp làm vlog, hội thoại hoặc video giới trẻ.",
        "sample": "Chào mọi người! Hôm nay mình sẽ chia sẻ một mẹo cực kỳ hay và dễ áp dụng ngay lập tức.",
    },
    "Nam Việt — Nam Minh (MC Tin tức / Thời sự)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "vi-VN-NamMinhNeural",
        "rate": 8,
        "pitch": 3,
        "desc": "Dứt khoát, giàu năng lượng, hợp đọc bản tin nhanh và tóm tắt sự kiện.",
        "sample": "Chào mừng quý vị quay trở lại với bản tin hôm nay. Sau đây là những thông tin đáng chú ý nhất trong ngày.",
    },
    "Nam Việt — Nam Minh (Review phim / TikTok nhanh)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "vi-VN-NamMinhNeural",
        "rate": 18,
        "pitch": 4,
        "desc": "Nhịp nhanh, gọn chữ, phù hợp làm video ngắn TikTok, Reels và review phim.",
        "sample": "Chỉ trong hai phút tới, mình sẽ tóm tắt toàn bộ diễn biến kịch tính nhất của bộ phim này cho các bạn.",
    },
    "Nam Việt — Nam Minh (Đọc sách chậm rãi)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "vi-VN-NamMinhNeural",
        "rate": -20,
        "pitch": -4,
        "desc": "Tốc độ chậm đều, dễ theo dõi khi nghe sách nói hoặc ghi chép tài liệu.",
        "sample": "Chương một. Hành trình vạn dặm luôn bắt đầu từ những bước chân đầu tiên chậm rãi và vững chắc.",
    },
    # --- 4 GIỌNG NAM AI ĐA NGÔN NGỮ ĐỌC ĐƯỢC TIẾNG VIỆT ---
    "Nam Đa Ngôn Ngữ — Andrew (Đọc Tiếng Việt, giọng ấm)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "en-US-AndrewMultilingualNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nam AI đa ngôn ngữ ấm áp, đọc được tiếng Việt với sắc thái quốc tế nhẹ.",
        "sample": "Xin chào các bạn, mình là Andrew. Đây là giọng nam đa ngôn ngữ có thể đọc trực tiếp văn bản tiếng Việt.",
    },
    "Nam Đa Ngôn Ngữ — Brian (Đọc Tiếng Việt, trầm rõ)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "en-US-BrianMultilingualNeural",
        "rate": -5,
        "pitch": -2,
        "desc": "Giọng nam trầm, phong thái dẫn chuyện điềm tĩnh, đọc tiếng Việt hơi hướng Việt kiều.",
        "sample": "Xin chào, mình là Brian. Bạn có thể bấm nghe thử để xem chất giọng này có hợp với video của bạn không nhé.",
    },
    "Nam Đa Ngôn Ngữ — Remy (Đọc Tiếng Việt, phong cách Pháp)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "fr-FR-RemyMultilingualNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nam nhẹ nhàng, có âm hưởng châu Âu khi đọc tiếng Việt.",
        "sample": "Xin chào, đây là giọng đọc Remy. Công cụ này hỗ trợ chuyển đổi văn bản không giới hạn hoàn toàn miễn phí.",
    },
    "Nam Đa Ngôn Ngữ — Florian (Đọc Tiếng Việt, trầm ấm)": {
        "category": "Giọng Nam Tiếng Việt",
        "voice": "de-DE-FlorianMultilingualNeural",
        "rate": -5,
        "pitch": -2,
        "desc": "Giọng nam trung trầm, dày tiếng, tạo cảm giác mới lạ cho video.",
        "sample": "Xin chào, mình là Florian. Chúc bạn tạo được những đoạn âm thanh thật ưng ý.",
    },
    # --- GIỌNG NỮ TIẾNG VIỆT ---
    "Nữ Việt — Hoài My (Chuẩn, tự nhiên)": {
        "category": "Giọng Nữ Tiếng Việt",
        "voice": "vi-VN-HoaiMyNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nữ miền Bắc tự nhiên, phát âm chuẩn và mượt.",
        "sample": "Xin chào, đây là giọng đọc Hoài My phiên bản tự nhiên, hoạt động mượt mà trên mọi trình duyệt.",
    },
    "Nữ Việt — Hoài My (Giảng bài, chậm dịu)": {
        "category": "Giọng Nữ Tiếng Việt",
        "voice": "vi-VN-HoaiMyNeural",
        "rate": -10,
        "pitch": -2,
        "desc": "Nhịp chậm dịu dàng, thích hợp thuyết trình và bài giảng kỹ thuật.",
        "sample": "Xin chào các bạn. Trong bài học hôm nay, chúng ta sẽ cùng tìm hiểu từng phần một cách dễ hiểu nhất.",
    },
    "Nữ Việt — Hoài My (Tin tức / Review nhanh sáng)": {
        "category": "Giọng Nữ Tiếng Việt",
        "voice": "vi-VN-HoaiMyNeural",
        "rate": 10,
        "pitch": 3,
        "desc": "Tốc độ nhanh, tông sáng, hợp đọc tin tức và review sản phẩm.",
        "sample": "Chào mừng bạn quay trở lại với bản tin hôm nay! Hãy cùng điểm qua những nội dung nổi bật nhất.",
    },
    # --- NGOẠI NGỮ ---
    "Tiếng Anh (Mỹ) — Guy (Nam)": {
        "category": "Ngoại ngữ",
        "voice": "en-US-GuyNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nam tiếng Anh - Mỹ chuẩn.",
        "sample": "Hello! This is Guy speaking. Paste any text you like and download the MP3 file directly.",
    },
    "Tiếng Anh (Anh) — Ryan (Nam)": {
        "category": "Ngoại ngữ",
        "voice": "en-GB-RyanNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nam tiếng Anh - Anh lịch lãm.",
        "sample": "Hello! This is Ryan speaking with a British accent, ready to read your script.",
    },
    "Tiếng Anh (Mỹ) — Aria (Nữ)": {
        "category": "Ngoại ngữ",
        "voice": "en-US-AriaNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nữ tiếng Anh - Mỹ tự nhiên.",
        "sample": "Hello! This is Aria speaking. You can use this voice on any web browser without limits.",
    },
    "Tiếng Trung — Yunxi (Nam)": {
        "category": "Ngoại ngữ",
        "voice": "zh-CN-YunxiNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nam tiếng Trung phổ thông.",
        "sample": "你好，这是云希的语音测试，欢迎使用免费文字转语音工具。",
    },
    "Tiếng Nhật — Keita (Nam)": {
        "category": "Ngoại ngữ",
        "voice": "ja-JP-KeitaNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nam tiếng Nhật tự nhiên.",
        "sample": "こんにちは、ケイタです。テキストを自然な音声に変換します。",
    },
    "Tiếng Hàn — InJoon (Nam)": {
        "category": "Ngoại ngữ",
        "voice": "ko-KR-InJoonNeural",
        "rate": 0,
        "pitch": 0,
        "desc": "Giọng nam tiếng Hàn rõ ràng.",
        "sample": "안녕하세요, 인준입니다. 원하는 문장을 입력하고 음성으로 변환해 보세요.",
    },
}


def clean_input_text(text: str) -> str:
    """Loại bỏ ký tự ẩn dễ gây lỗi kết nối trên máy chủ TTS."""
    text = text.replace("\ufeff", "").replace("\u200b", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return text.strip()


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


def split_text_for_parallel(text: str, max_chars: int = 2000) -> list[str]:
    """Chia văn bản thành các đoạn tối đa ~2000 ký tự để giảm số lượt gọi API và chống lỗi 1006."""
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
    """Đo độ dài (đơn vị 100ns) của đoạn MP3 để khớp mốc phụ đề SRT."""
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


def make_chunk_key(chunk_text: str, voice_id: str, rate_str: str, pitch_str: str, vol_str: str) -> str:
    raw = f"{voice_id}|{rate_str}|{pitch_str}|{vol_str}|{chunk_text}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


async def synthesize_one_chunk(
    index: int,
    chunk_text: str,
    voice_id: str,
    rate_str: str,
    pitch_str: str,
    vol_str: str,
    semaphore: asyncio.Semaphore,
    chunk_cache: dict,
):
    cache_key = make_chunk_key(chunk_text, voice_id, rate_str, pitch_str, vol_str)
    if cache_key in chunk_cache:
        audio_cached, boundaries_cached = chunk_cache[cache_key]
        return index, audio_cached, boundaries_cached, True

    last_err = None
    backoff_delays = [1.5, 3.0, 5.5, 8.5, 12.0]

    for attempt, wait_sec in enumerate(backoff_delays):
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

                result_audio = bytes(audio_bytes)
                if len(chunk_cache) > 150:
                    oldest_key = next(iter(chunk_cache))
                    chunk_cache.pop(oldest_key, None)
                chunk_cache[cache_key] = (result_audio, boundaries)

                # Nghỉ ngắn trước khi nhả luồng để tránh bị Microsoft đánh dấu spam (lỗi 1006)
                await asyncio.sleep(0.4)
                return index, result_audio, boundaries, False
        except Exception as exc:
            last_err = exc
            if attempt < len(backoff_delays) - 1:
                await asyncio.sleep(wait_sec + random.uniform(0.2, 0.9))

    raise last_err


async def generate_tts_parallel(
    text: str,
    voice_id: str,
    rate_str: str,
    pitch_str: str,
    vol_str: str,
    chunk_cache: dict,
    max_workers: int = 2,
    max_chars: int = 2000,
    on_progress=None,
):
    chunks = split_text_for_parallel(text, max_chars=max_chars)
    if not chunks:
        return b"", "", 0

    semaphore = asyncio.Semaphore(max(1, min(max_workers, 4)))
    tasks = [
        asyncio.create_task(
            synthesize_one_chunk(
                i, ch, voice_id, rate_str, pitch_str, vol_str, semaphore, chunk_cache
            )
        )
        for i, ch in enumerate(chunks)
    ]

    results = [None] * len(chunks)
    completed = 0
    reused_count = 0

    try:
        for coro in asyncio.as_completed(tasks):
            idx, audio_part, boundaries_part, from_cache = await coro
            results[idx] = (audio_part, boundaries_part)
            completed += 1
            if from_cache:
                reused_count += 1
            if on_progress is not None:
                try:
                    on_progress(completed, len(chunks), reused_count)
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

    return bytes(merged_audio), build_srt(merged_boundaries), reused_count


def run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor() as pool:
        return pool.submit(asyncio.run, coro).result()


default_voice = list(VOICE_PRESETS.keys())[0]
if "voice_category" not in st.session_state:
    st.session_state["voice_category"] = "Giọng Nam Tiếng Việt"
if "voice_choice" not in st.session_state:
    st.session_state["voice_choice"] = default_voice
if "rate_val" not in st.session_state:
    st.session_state["rate_val"] = VOICE_PRESETS[default_voice]["rate"]
if "pitch_val" not in st.session_state:
    st.session_state["pitch_val"] = VOICE_PRESETS[default_voice]["pitch"]
if "vol_val" not in st.session_state:
    st.session_state["vol_val"] = 0
if "workers_val" not in st.session_state or st.session_state["workers_val"] > 4:
    st.session_state["workers_val"] = 2
if "script_text" not in st.session_state:
    st.session_state["script_text"] = ""
if "last_file_key" not in st.session_state:
    st.session_state["last_file_key"] = None
if "tts_chunk_cache" not in st.session_state:
    st.session_state["tts_chunk_cache"] = {}


def on_voice_change():
    preset = VOICE_PRESETS[st.session_state["voice_choice"]]
    st.session_state["rate_val"] = preset["rate"]
    st.session_state["pitch_val"] = preset["pitch"]


st.title("🎙️ Chuyển Văn Bản Thành Giọng Nói AI (Ổn Định Bài Dài — Miễn Phí)")
st.caption("12 giọng Nam đọc tiếng Việt • Tối ưu chống lỗi 1006, tự động thử lại và lưu tiến trình từng đoạn.")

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
        height=290,
        key="script_text",
        placeholder="Dán toàn bộ kịch bản, bài giảng hoặc truyện dài bất kỳ vào đây...",
    )

    cleaned_preview = clean_input_text(text_input)
    word_cnt = len(cleaned_preview.split()) if cleaned_preview else 0
    char_cnt = len(cleaned_preview)
    est_chunks = len(split_text_for_parallel(cleaned_preview, max_chars=2000)) if cleaned_preview else 0
    est_mins = word_cnt / max(100, 195 * (1 + st.session_state["rate_val"] / 100))
    st.caption(
        f"Thống kê: **{word_cnt:,} từ** • **{char_cnt:,} ký tự** ({est_chunks} đoạn) • Ước tính: **~{est_mins:.1f} phút**"
    )

    selected_category = st.radio(
        "Lọc nhóm giọng đọc",
        options=CATEGORIES,
        horizontal=True,
        key="voice_category",
    )

    filtered_voices = [
        name
        for name, cfg in VOICE_PRESETS.items()
        if selected_category == "Tất cả" or cfg["category"] == selected_category
    ]

    if st.session_state["voice_choice"] not in filtered_voices:
        first_voice = filtered_voices[0]
        st.session_state["voice_choice"] = first_voice
        st.session_state["rate_val"] = VOICE_PRESETS[first_voice]["rate"]
        st.session_state["pitch_val"] = VOICE_PRESETS[first_voice]["pitch"]

    voice_label = st.selectbox(
        f"Chọn giọng đọc ({len(filtered_voices)} lựa chọn)",
        options=filtered_voices,
        key="voice_choice",
        on_change=on_voice_change,
    )
    st.caption(f"Mô tả: {VOICE_PRESETS[voice_label]['desc']}")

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
            max_value=4,
            step=1,
            key="workers_val",
            help="Nên để 1–2 cho bài dài (>10.000 ký tự) để tránh lỗi 1006. Bài ngắn có thể để 3–4.",
        )

    btn_col1, btn_col2 = st.columns([2, 1])
    with btn_col1:
        generate_btn = st.button("⚡ Tạo & Xuất MP3", type="primary")
    with btn_col2:
        sample_btn = st.button("🔊 Nghe thử giọng này")

with col_right:
    st.subheader("Kết quả âm thanh")

    if sample_btn:
        preset = VOICE_PRESETS[voice_label]
        with st.spinner("Đang tạo đoạn nghe thử..."):
            try:
                sample_mp3, _, _ = run_async(
                    generate_tts_parallel(
                        preset["sample"],
                        preset["voice"],
                        f"{rate:+d}%",
                        f"{pitch:+d}Hz",
                        f"{vol:+d}%",
                        chunk_cache=st.session_state["tts_chunk_cache"],
                        max_workers=1,
                        max_chars=2000,
                    )
                )
                st.session_state["sample_mp3"] = sample_mp3
                st.session_state["sample_label"] = voice_label
            except Exception as err:
                st.error(f"Không tạo được đoạn thử, vui lòng chờ 10 giây rồi bấm lại. Chi tiết: {err}")

    if "sample_mp3" in st.session_state:
        st.info(f"Nghe thử: {st.session_state['sample_label']}")
        st.audio(st.session_state["sample_mp3"], format="audio/mpeg")

    if generate_btn:
        cleaned = clean_input_text(text_input)
        if not cleaned:
            st.warning("Vui lòng nhập hoặc tải lên văn bản trước khi chuyển đổi.")
        else:
            preset = VOICE_PRESETS[voice_label]
            progress_bar = st.progress(0, text="Đang chia đoạn và gửi tới máy chủ AI...")
            start_t = time.perf_counter()

            def update_progress(done: int, total: int, reused: int):
                pct = int((done / total) * 100)
                extra = f" (dùng lại {reused} đoạn đã lưu)" if reused > 0 else ""
                progress_bar.progress(
                    pct, text=f"Đã xong {done}/{total} đoạn ({pct}%){extra}..."
                )

            try:
                mp3_data, srt_data, reused = run_async(
                    generate_tts_parallel(
                        cleaned,
                        preset["voice"],
                        f"{rate:+d}%",
                        f"{pitch:+d}Hz",
                        f"{vol:+d}%",
                        chunk_cache=st.session_state["tts_chunk_cache"],
                        max_workers=workers,
                        max_chars=2000,
                        on_progress=update_progress,
                    )
                )
                elapsed = time.perf_counter() - start_t
                progress_bar.empty()
                st.session_state["mp3_data"] = mp3_data
                st.session_state["srt_data"] = srt_data
                reuse_note = f" • Tận dụng {reused} đoạn đã lưu" if reused > 0 else ""
                st.session_state["summary"] = (
                    f"Hoàn tất trong {elapsed:.1f} giây! {len(cleaned.split()):,} từ "
                    f"({len(cleaned):,} ký tự) — {voice_label}{reuse_note}."
                )
            except Exception as err:
                progress_bar.empty()
                st.error(
                    "Máy chủ Microsoft tạm giới hạn kết nối (lỗi 1006). Các đoạn đã xong đã được tự động lưu lại — "
                    "bạn hãy chờ 20–30 giây, kéo 'Luồng xử lý' về 1 rồi bấm 'Tạo & Xuất MP3' lại để chạy tiếp phần còn lại.\n\n"
                    f"Chi tiết: {err}"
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
        st.write("Bấm **Nghe thử giọng này** hoặc **Tạo & Xuất MP3** để phát âm thanh và tải file MP3 tại đây.")
