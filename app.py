import asyncio
import concurrent.futures
import hashlib
import os
import random
import re
import shutil
import subprocess
import tempfile
import time
import edge_tts
import requests
import streamlit as st
from PIL import Image, ImageDraw

st.set_page_config(
    page_title="Studio Giọng Đọc AI & Chèn MC AI Bài Giảng (Miễn Phí 100%)",
    page_icon="🎙️",
    layout="wide",
)

# ==============================================================================
# PHẦN 1: CẤU HÌNH & HÀM XỬ LÝ GIỌNG ĐỌC AI (GIỮ NGUYÊN 100% TỪ BẢN TRƯỚC)
# ==============================================================================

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


# ==============================================================================
# PHẦN 2: HÀM KẾT NỐI COLAB GPU MIỄN PHÍ & GHÉP VIDEO SIÊU TỐC BẰNG FFMPEG
# ==============================================================================

LANCZOS = getattr(Image, "Resampling", Image).LANCZOS


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def run_cmd(cmd: list[str]):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        err_tail = (proc.stderr or proc.stdout or "")[-1200:]
        raise RuntimeError(f"FFmpeg báo lỗi:\n{err_tail}")
    return proc


def probe_duration(path: str) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        path,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return max(0.0, float(proc.stdout.strip()))
    except Exception:
        return 0.0


def probe_video_dimensions(path: str) -> tuple[int, int]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height",
        "-of",
        "csv=p=0:s=x",
        path,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        parts = proc.stdout.strip().splitlines()[0].split("x")
        return int(parts[0]), int(parts[1])
    except Exception:
        return 1280, 720


def probe_has_audio(path: str) -> bool:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=codec_type",
        "-of",
        "csv=p=0",
        path,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return "audio" in (proc.stdout or "").lower()


def hex_to_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (56, 189, 248, alpha)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def make_even(n: int, minimum: int = 64) -> int:
    return max(minimum, (int(n) // 2) * 2)


def create_mask_and_border_pngs(
    width: int,
    height: int,
    shape: str,
    border_hex: str,
    border_px: int,
    out_dir: str,
) -> tuple[str | None, str | None]:
    if shape == "Nguyên khung (Không cắt)":
        return None, None

    scale = 4
    sw, sh = width * scale, height * scale
    mask_hi = Image.new("L", (sw, sh), 0)
    border_hi = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))

    draw_m = ImageDraw.Draw(mask_hi)
    draw_b = ImageDraw.Draw(border_hi)

    pad = max(2, border_px * scale)
    b_rgba = hex_to_rgba(border_hex, 255)

    if shape == "Hình tròn (1:1)":
        draw_m.ellipse((pad // 2, pad // 2, sw - pad // 2 - 1, sh - pad // 2 - 1), fill=255)
        if border_px > 0:
            draw_b.ellipse(
                (pad // 2, pad // 2, sw - pad // 2 - 1, sh - pad // 2 - 1),
                outline=b_rgba,
                width=border_px * scale,
            )
    else:
        radius = int(min(sw, sh) * 0.12)
        draw_m.rounded_rectangle(
            (pad // 2, pad // 2, sw - pad // 2 - 1, sh - pad // 2 - 1),
            radius=radius,
            fill=255,
        )
        if border_px > 0:
            draw_b.rounded_rectangle(
                (pad // 2, pad // 2, sw - pad // 2 - 1, sh - pad // 2 - 1),
                radius=radius,
                outline=b_rgba,
                width=border_px * scale,
            )

    mask_path = os.path.join(out_dir, "mc_mask.png")
    border_path = os.path.join(out_dir, "mc_border.png")
    mask_hi.resize((width, height), LANCZOS).save(mask_path, "PNG")
    border_hi.resize((width, height), LANCZOS).save(border_path, "PNG")
    return mask_path, border_path


def prepare_styled_static_mc_png(
    img_path: str,
    width: int,
    height: int,
    shape: str,
    border_hex: str,
    border_px: int,
    out_dir: str,
) -> str:
    im = Image.open(img_path).convert("RGBA")
    iw, ih = im.size
    target_ratio = width / height
    src_ratio = iw / ih

    if src_ratio > target_ratio:
        new_w = int(ih * target_ratio)
        left = (iw - new_w) // 2
        im = im.crop((left, 0, left + new_w, ih))
    else:
        new_h = int(iw / target_ratio)
        top = max(0, int((ih - new_h) * 0.2))
        im = im.crop((0, top, iw, top + new_h))

    im = im.resize((width, height), LANCZOS)
    mask_path, border_path = create_mask_and_border_pngs(
        width, height, shape, border_hex, border_px, out_dir
    )

    if mask_path and border_path:
        mask_img = Image.open(mask_path).convert("L")
        border_img = Image.open(border_path).convert("RGBA")
        out_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        out_img.paste(im, (0, 0), mask=mask_img)
        out_img = Image.alpha_composite(out_img, border_img)
    else:
        out_img = im

    styled_path = os.path.join(out_dir, "mc_static_styled.png")
    out_img.save(styled_path, "PNG")
    return styled_path


def generate_mc_via_free_colab(
    colab_url: str,
    mc_img_path: str,
    audio_path: str,
    preprocess: str,
    still_mode: bool,
    expression_scale: float,
    use_enhancer: bool,
    work_dir: str,
    on_progress=None,
) -> str:
    """Gửi ảnh MC & giọng đọc sang GPU Google Colab miễn phí (dùng cơ chế job nền chống timeout)."""
    base = colab_url.strip().rstrip("/")
    if not base.startswith("http"):
        raise RuntimeError("Link máy chủ Colab GPU phải bắt đầu bằng https://")

    if on_progress:
        on_progress(5, "Đang gửi ảnh MC và file giọng đọc sang GPU Google Colab miễn phí...")

    with open(mc_img_path, "rb") as f_img, open(audio_path, "rb") as f_aud:
        resp = requests.post(
            f"{base}/start_job",
            files={
                "image": (os.path.basename(mc_img_path), f_img),
                "audio": (os.path.basename(audio_path), f_aud),
            },
            data={
                "preprocess": preprocess,
                "still": "true" if still_mode else "false",
                "expression_scale": str(expression_scale),
                "enhancer": "true" if use_enhancer else "false",
            },
            timeout=120,
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Colab GPU từ chối nhận lệnh (mã {resp.status_code}): {resp.text[:300]}")

    job_id = resp.json().get("job_id")
    if not job_id:
        raise RuntimeError("Không nhận được mã tác vụ (job_id) từ máy chủ Colab.")

    # Hỏi tiến độ mỗi 3 giây (tránh giới hạn timeout 100 giây của đường hầm miễn phí)
    while True:
        time.sleep(3)
        st_resp = requests.get(f"{base}/status/{job_id}", timeout=20)
        if st_resp.status_code != 200:
            raise RuntimeError(f"Mất kết nối khi kiểm tra tiến độ Colab: {st_resp.text[:250]}")

        info = st_resp.json()
        state = info.get("status")
        done = int(info.get("done", 0))
        total = max(1, int(info.get("total", 1)))
        msg = info.get("message", "GPU Colab đang tạo khẩu hình & biểu cảm MC...")

        if state == "done":
            break
        if state == "error":
            raise RuntimeError(f"Lỗi khi tạo MC trên Colab GPU: {info.get('error', 'Không rõ lỗi')}")

        if on_progress:
            pct = min(74, int(10 + (done / total) * 62))
            on_progress(pct, msg)

    if on_progress:
        on_progress(76, "Đang tải video MC AI hoàn chỉnh từ Colab GPU về ghép...")

    out_mc_path = os.path.join(work_dir, "mc_from_colab.mp4")
    with requests.get(f"{base}/download/{job_id}", stream=True, timeout=180) as dl:
        dl.raise_for_status()
        with open(out_mc_path, "wb") as out_f:
            for chunk in dl.iter_content(chunk_size=1024 * 512):
                if chunk:
                    out_f.write(chunk)

    return out_mc_path


def composite_lecture_with_mc(
    lecture_path: str,
    mc_path: str,
    mc_is_video: bool,
    audio_path: str | None,
    out_path: str,
    work_dir: str,
    position: str,
    shape: str,
    size_pct: int,
    border_hex: str,
    border_px: int,
    use_chroma_key: bool,
    chroma_hex: str,
    chroma_sim: float,
    chroma_blend: float,
    add_audio_wave: bool,
    audio_mix_mode: str,
    lecture_vol: float,
    duration_mode: str,
    output_res: str,
    speed_preset: str,
    target_fps: str,
):
    """Ghép MC vào video bài giảng siêu tốc 1-pass bằng FFmpeg."""
    lec_w, lec_h = probe_video_dimensions(lecture_path)
    lec_dur = probe_duration(lecture_path)
    lec_has_audio = probe_has_audio(lecture_path)

    if output_res == "720p (Xuất nhanh nhất — Khuyên dùng)":
        out_h = 720
        out_w = make_even(round(lec_w * (out_h / max(1, lec_h))))
        base_scale = f"scale=-2:{out_h}:flags=fast_bilinear,setsar=1"
    elif output_res == "1080p (Full HD)":
        out_h = 1080
        out_w = make_even(round(lec_w * (out_h / max(1, lec_h))))
        base_scale = f"scale=-2:{out_h}:flags=fast_bilinear,setsar=1"
    else:
        out_w = make_even(lec_w)
        out_h = make_even(lec_h)
        base_scale = "scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1"

    mc_w = make_even(int(out_w * (size_pct / 100.0)), minimum=120)
    if shape == "Hình tròn (1:1)":
        mc_h = mc_w
    elif shape == "Chữ nhật bo góc (4:3)":
        mc_h = make_even(int(mc_w * 0.75), minimum=100)
    elif shape == "Khung dọc chân dung (3:4)":
        mc_h = make_even(int(mc_w * 1.33), minimum=120)
    else:
        mc_h = make_even(int(mc_w * 0.75), minimum=100)

    mc_dur = probe_duration(mc_path) if mc_is_video else 0.0
    aud_dur = probe_duration(audio_path) if audio_path else mc_dur
    if duration_mode == "Theo độ dài giọng đọc MC" and aud_dur > 0:
        target_dur = aud_dur
    elif duration_mode == "Theo độ dài ngắn hơn" and lec_dur > 0 and aud_dur > 0:
        target_dur = min(lec_dur, aud_dur)
    else:
        target_dur = lec_dur if lec_dur > 0 else max(aud_dur, 1.0)

    margin = max(16, int(out_h * 0.03))
    bottom_extra = 42 if (add_audio_wave and not mc_is_video) else 0
    if position == "Góc dưới phải":
        pos_x = f"main_w-overlay_w-{margin}"
        pos_y = f"main_h-overlay_h-{margin + bottom_extra}"
        wave_x = f"main_w-{mc_w}-{margin}"
        wave_y = f"main_h-38-{margin // 2}"
    elif position == "Góc dưới trái":
        pos_x = f"{margin}"
        pos_y = f"main_h-overlay_h-{margin + bottom_extra}"
        wave_x = f"{margin}"
        wave_y = f"main_h-38-{margin // 2}"
    elif position == "Góc trên phải":
        pos_x = f"main_w-overlay_w-{margin}"
        pos_y = f"{margin}"
        wave_x = f"main_w-{mc_w}-{margin}"
        wave_y = f"{margin + mc_h + 4}"
    else:
        pos_x = f"{margin}"
        pos_y = f"{margin}"
        wave_x = f"{margin}"
        wave_y = f"{margin + mc_h + 4}"

    cmd = ["ffmpeg", "-y"]

    if lec_dur > 0 and target_dur > lec_dur + 0.5:
        cmd += ["-stream_loop", "-1"]
    cmd += ["-i", lecture_path]

    if mc_is_video:
        cmd += ["-i", mc_path]
    else:
        mc_styled_static = prepare_styled_static_mc_png(
            mc_path, mc_w, mc_h, shape, border_hex, border_px, work_dir
        )
        cmd += ["-i", mc_styled_static]

    next_idx = 2
    audio_input_idx = None
    if audio_path:
        cmd += ["-i", audio_path]
        audio_input_idx = next_idx
        next_idx += 1
    elif mc_is_video and probe_has_audio(mc_path):
        audio_input_idx = 1

    mask_idx = None
    border_idx = None
    if mc_is_video and not use_chroma_key and shape != "Nguyên khung (Không cắt)":
        mask_path, border_path = create_mask_and_border_pngs(
            mc_w, mc_h, shape, border_hex, border_px, work_dir
        )
        if mask_path and border_path:
            cmd += ["-i", mask_path]
            mask_idx = next_idx
            next_idx += 1
            cmd += ["-i", border_path]
            border_idx = next_idx
            next_idx += 1

    filters = [f"[0:v]{base_scale}[base]"]

    if mc_is_video:
        if use_chroma_key:
            key_str = chroma_hex.replace("#", "0x")
            filters.append(
                f"[1:v]scale={mc_w}:{mc_h}:force_original_aspect_ratio=decrease,"
                f"format=rgba,colorkey={key_str}:{chroma_sim:.2f}:{chroma_blend:.2f}[mc_ready]"
            )
        elif mask_idx is not None and border_idx is not None:
            filters.append(
                f"[1:v]scale={mc_w}:{mc_h}:force_original_aspect_ratio=increase,"
                f"crop={mc_w}:{mc_h},format=rgba[mc_scaled]"
            )
            filters.append(
                f"[{mask_idx}:v]format=gray,loop=loop=-1:size=1:start=0[mc_mask]"
            )
            filters.append("[mc_scaled][mc_mask]alphamerge[mc_cut]")
            filters.append(
                f"[{border_idx}:v]format=rgba,loop=loop=-1:size=1:start=0[mc_border]"
            )
            filters.append("[mc_cut][mc_border]overlay=0:0:format=auto:shortest=1[mc_ready]")
        else:
            filters.append(
                f"[1:v]scale={mc_w}:{mc_h}:force_original_aspect_ratio=increase,"
                f"crop={mc_w}:{mc_h},format=rgba[mc_ready]"
            )
    else:
        filters.append("[1:v]format=rgba[mc_ready]")

    wave_active = bool(add_audio_wave and not mc_is_video and audio_input_idx is not None)
    audio_map_spec = None

    if wave_active:
        wave_fps = 24 if target_fps == "24 fps (Nhanh hơn)" else 25
        filters.append(f"[{audio_input_idx}:a]asplit=2[a_wave][a_main]")
        filters.append(
            f"[a_wave]showwaves=s={mc_w}x34:mode=cline:rate={wave_fps}:colors=0x38bdf8@0.95,format=rgba[wave]"
        )
        filters.append(
            f"[base][mc_ready]overlay=x={pos_x}:y={pos_y}:format=auto:eof_action=repeat[v_tmp]"
        )
        filters.append(
            f"[v_tmp][wave]overlay=x={wave_x}:y={wave_y}:format=auto:eof_action=repeat[vout]"
        )
        mc_audio_ref = "[a_main]"
    else:
        filters.append(
            f"[base][mc_ready]overlay=x={pos_x}:y={pos_y}:format=auto:eof_action=repeat[vout]"
        )
        mc_audio_ref = f"[{audio_input_idx}:a]" if audio_input_idx is not None else None

    if mc_audio_ref is not None:
        if audio_mix_mode == "Giữ tiếng bài giảng (giảm nhỏ) + ghép giọng MC" and lec_has_audio:
            filters.append(f"[0:a]volume={lecture_vol:.2f}[a_lec]")
            filters.append(f"{mc_audio_ref}volume=1.0[a_mc]")
            filters.append(
                "[a_lec][a_mc]amix=inputs=2:duration=longest:dropout_transition=2[aout]"
            )
            audio_map_spec = "[aout]"
        else:
            audio_map_spec = mc_audio_ref if wave_active else f"{audio_input_idx}:a:0"
    elif lec_has_audio:
        audio_map_spec = "0:a:0"

    cmd += ["-filter_complex", ";".join(filters), "-map", "[vout]"]
    if audio_map_spec is not None:
        cmd += ["-map", audio_map_spec]

    if target_fps == "24 fps (Nhanh hơn)":
        cmd += ["-r", "24"]
    elif target_fps == "30 fps (Mượt)":
        cmd += ["-r", "30"]

    preset_val = "ultrafast" if "ultrafast" in speed_preset else "veryfast"
    crf_val = "24" if preset_val == "ultrafast" else "22"

    cmd += [
        "-t",
        f"{target_dur:.2f}",
        "-c:v",
        "libx264",
        "-preset",
        preset_val,
        "-crf",
        crf_val,
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "0",
        "-movflags",
        "+faststart",
    ]
    if audio_map_spec is not None:
        cmd += ["-c:a", "aac", "-b:a", "128k"]
    else:
        cmd += ["-an"]

    cmd.append(out_path)
    run_cmd(cmd)


# ==============================================================================
# KHỞI TẠO SESSION STATE
# ==============================================================================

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
if "final_video_path" not in st.session_state:
    st.session_state["final_video_path"] = None
if "final_video_summary" not in st.session_state:
    st.session_state["final_video_summary"] = ""
if "mc_only_video_path" not in st.session_state:
    st.session_state["mc_only_video_path"] = None


def on_voice_change():
    preset = VOICE_PRESETS[st.session_state["voice_choice"]]
    st.session_state["rate_val"] = preset["rate"]
    st.session_state["pitch_val"] = preset["pitch"]


# ==============================================================================
# GIAO DIỆN CHÍNH (2 TAB — 100% MIỄN PHÍ)
# ==============================================================================

st.title("🎙️ Studio Giọng Đọc AI & Chèn MC AI vào Video Bài Giảng")
st.caption(
    "Miễn phí 100% • Tab 1: Tạo giọng đọc AI không giới hạn • Tab 2: Tạo MC AI khẩu hình khớp chữ & xuất video bài giảng siêu tốc."
)

tab_tts, tab_mc = st.tabs(
    ["🎙️ 1. Tạo Giọng Đọc AI (TTS)", "🎬 2. Chèn MC AI vào Video Bài Giảng (Miễn phí 100%)"]
)

# ------------------------------------------------------------------------------
# TAB 1: GIỮ NGUYÊN 100% TÍNH NĂNG TTS
# ------------------------------------------------------------------------------
with tab_tts:
    col_left, col_right = st.columns([1.45, 1])

    with col_left:
        uploaded_file = st.file_uploader(
            "Mở nhanh từ tệp văn bản (.txt, .md)", type=["txt", "md"], key="tts_txt_up"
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
        est_chunks = (
            len(split_text_for_parallel(cleaned_preview, max_chars=2000))
            if cleaned_preview
            else 0
        )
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
            rate = st.slider(
                "Tốc độ (%)", min_value=-50, max_value=50, step=5, key="rate_val"
            )
        with c2:
            pitch = st.slider(
                "Cao độ (Hz)", min_value=-20, max_value=20, step=1, key="pitch_val"
            )
        with c3:
            vol = st.slider(
                "Âm lượng (%)", min_value=-50, max_value=50, step=5, key="vol_val"
            )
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
                    st.error(
                        f"Không tạo được đoạn thử, vui lòng chờ 10 giây rồi bấm lại. Chi tiết: {err}"
                    )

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
            st.info(
                "💡 File giọng đọc này đã sẵn sàng dùng trực tiếp bên **Tab 2** mà không cần tải lại."
            )
        else:
            st.write(
                "Bấm **Nghe thử giọng này** hoặc **Tạo & Xuất MP3** để phát âm thanh và tải file MP3 tại đây."
            )

# ------------------------------------------------------------------------------
# TAB 2: CHÈN MC AI VÀO VIDEO BÀI GIẢNG — MIỄN PHÍ 100%
# ------------------------------------------------------------------------------
with tab_mc:
    if not has_ffmpeg():
        st.error(
            "Máy chủ chưa có FFmpeg. Hãy tạo tệp `packages.txt` chứa đúng 1 dòng `ffmpeg` trên GitHub, "
            "sau đó vào Manage app → dấu ⋮ → **Reboot app**."
        )

    mc_left, mc_right = st.columns([1.35, 1])

    with mc_left:
        st.subheader("1. Chọn chế độ MC AI (Đều miễn phí 100%)")
        mc_mode = st.radio(
            "Phương thức tạo MC",
            options=[
                "Chế độ 1: Tạo MC AI khẩu hình khớp chữ + biểu cảm thật trực tiếp trên web (GPU Google Colab Miễn phí)",
                "Chế độ 2: Ghép video MC AI đã tạo sẵn vào bài giảng (Miễn phí 100%)",
                "Chế độ 3: Ghép siêu tốc Ảnh MC tĩnh + sóng âm phản ứng giọng nói (Miễn phí 100%, không cần mở Colab)",
            ],
            key="mc_mode_radio",
        )

        st.subheader("2. Tải dữ liệu đầu vào")
        up_lecture = st.file_uploader(
            "Video bài giảng gốc (.mp4, .mov, .mkv)",
            type=["mp4", "mov", "mkv"],
            key="mc_lecture_up",
        )

        up_mc_img = None
        up_mc_vid = None
        colab_server_url = ""
        colab_preprocess = "full"
        colab_still = False
        colab_expr = 1.15
        colab_enhancer = False

        if mc_mode.startswith("Chế độ 1"):
            up_mc_img = st.file_uploader(
                "Ảnh chân dung / bán thân MC (.png, .jpg, .webp) — Rõ mặt, nhìn thẳng",
                type=["png", "jpg", "jpeg", "webp"],
                key="mc_img_colab_up",
            )

            url_col, ping_col = st.columns([3, 1])
            with url_col:
                colab_server_url = st.text_input(
                    "Link máy chủ GPU Google Colab miễn phí (dạng https://....trycloudflare.com)",
                    placeholder="Dán link xuất hiện sau khi chạy Ô 2 trên Google Colab...",
                    key="mc_colab_url",
                )
            with ping_col:
                st.write("")
                st.write("")
                check_btn = st.button("🔍 Kiểm tra GPU")

            if check_btn:
                if not colab_server_url.strip():
                    st.warning("Hãy dán link Colab GPU trước khi kiểm tra.")
                else:
                    try:
                        r = requests.get(
                            f"{colab_server_url.strip().rstrip('/')}/health", timeout=10
                        )
                        if r.status_code == 200 and r.json().get("ok"):
                            st.success(f"Kết nối thành công! GPU đang sẵn sàng: {r.json().get('gpu', 'NVIDIA T4')}")
                        else:
                            st.error(f"Máy chủ phản hồi lạ (mã {r.status_code}).")
                    except Exception as e:
                        st.error(f"Chưa kết nối được tới Colab GPU: {e}")

            g1, g2, g3, g4 = st.columns(4)
            with g1:
                colab_preprocess = st.selectbox(
                    "Khung lấy MC",
                    ["full", "crop"],
                    index=0,
                    key="mc_cb_pre",
                    help="full: giữ nguyên vai & khung ảnh | crop: chỉ cắt cận mặt.",
                )
            with g2:
                colab_expr = st.slider(
                    "Độ sinh động mặt",
                    min_value=0.8,
                    max_value=1.4,
                    value=1.15,
                    step=0.05,
                    key="mc_cb_expr",
                )
            with g3:
                colab_still = st.checkbox(
                    "Ít nghiêng đầu (Still)",
                    value=False,
                    key="mc_cb_still",
                    help="Bật nếu muốn đầu MC ít lắc hơn khi ghép nền.",
                )
            with g4:
                colab_enhancer = st.checkbox(
                    "Làm nét mặt GFPGAN",
                    value=False,
                    key="mc_cb_enh",
                    help="Tắt để tạo nhanh gấp 2.5 lần (rất đủ nét khi đặt góc bài giảng).",
                )

        elif mc_mode.startswith("Chế độ 2"):
            up_mc_vid = st.file_uploader(
                "Video MC AI đã tạo sẵn (.mp4, .mov, .webm)",
                type=["mp4", "mov", "webm"],
                key="mc_vid_ready_up",
            )

        else:
            up_mc_img = st.file_uploader(
                "Ảnh MC (.png, .jpg, .webp)",
                type=["png", "jpg", "jpeg", "webp"],
                key="mc_img_static_up",
            )

        audio_sources = []
        if "mp3_data" in st.session_state and st.session_state["mp3_data"]:
            audio_sources.append("Dùng luôn file giọng đọc MP3 vừa tạo ở Tab 1")
        audio_sources.append("Tải lên tệp giọng đọc riêng (.mp3, .wav, .m4a)")
        if mc_mode.startswith("Chế độ 2"):
            audio_sources.append("Dùng âm thanh có sẵn trong video MC tải lên")

        audio_source_choice = st.radio(
            "Nguồn giọng đọc MC",
            options=audio_sources,
            horizontal=True,
            key="mc_audio_src",
        )
        up_custom_audio = None
        if audio_source_choice == "Tải lên tệp giọng đọc riêng (.mp3, .wav, .m4a)":
            up_custom_audio = st.file_uploader(
                "Chọn tệp âm thanh giọng đọc",
                type=["mp3", "wav", "m4a"],
                key="mc_custom_audio_up",
            )

        st.subheader("3. Bố cục MC & Tối ưu tốc độ xuất video")
        p1, p2, p3 = st.columns(3)
        with p1:
            mc_position = st.selectbox(
                "Vị trí đặt MC",
                ["Góc dưới phải", "Góc dưới trái", "Góc trên phải", "Góc trên trái"],
                index=0,
                key="mc_pos",
            )
        with p2:
            mc_shape = st.selectbox(
                "Khung hình MC",
                [
                    "Hình tròn (1:1)",
                    "Chữ nhật bo góc (4:3)",
                    "Khung dọc chân dung (3:4)",
                    "Nguyên khung (Không cắt)",
                ],
                index=0,
                key="mc_shape",
            )
        with p3:
            mc_size_pct = st.slider(
                "Kích thước MC (% rộng video)",
                min_value=12,
                max_value=38,
                value=22,
                step=1,
                key="mc_size",
            )

        b1, b2, b3 = st.columns(3)
        with b1:
            mc_border_hex = st.color_picker("Màu viền khung MC", "#38BDF8", key="mc_b_col")
        with b2:
            mc_border_px = st.slider("Độ dày viền (px)", 0, 12, 4, key="mc_b_px")
        with b3:
            add_wave = st.checkbox(
                "Hiện sóng âm theo giọng (Chế độ 3)",
                value=True,
                key="mc_wave_chk",
                disabled=not mc_mode.startswith("Chế độ 3"),
            )

        use_chroma = False
        chroma_hex = "#00FF00"
        chroma_sim = 0.25
        chroma_blend = 0.08
        if not mc_mode.startswith("Chế độ 3"):
            use_chroma = st.checkbox(
                "Bật tách phông xanh cho MC (Chroma Key — xóa nền xanh sau lưng MC)",
                value=False,
                key="mc_chroma_chk",
            )
            if use_chroma:
                ck1, ck2, ck3 = st.columns(3)
                with ck1:
                    chroma_hex = st.color_picker("Màu phông cần tách", "#00FF00", key="mc_ck_hex")
                with ck2:
                    chroma_sim = st.slider("Độ nhạy tách nền", 0.05, 0.50, 0.25, 0.01, key="mc_ck_sim")
                with ck3:
                    chroma_blend = st.slider("Độ mềm viền biên", 0.0, 0.30, 0.08, 0.01, key="mc_ck_bld")

        st.markdown("**Tùy chọn âm thanh & tốc độ xuất MP4:**")
        s1, s2, s3 = st.columns(3)
        with s1:
            out_res = st.selectbox(
                "Độ phân giải xuất",
                [
                    "720p (Xuất nhanh nhất — Khuyên dùng)",
                    "Giữ nguyên độ phân giải gốc",
                    "1080p (Full HD)",
                ],
                index=0,
                key="mc_out_res",
            )
        with s2:
            speed_preset = st.selectbox(
                "Tốc độ mã hóa FFmpeg",
                ["Siêu tốc (ultrafast — Nhanh nhất)", "Nhanh & Cân bằng (veryfast)"],
                index=0,
                key="mc_preset",
            )
        with s3:
            target_fps = st.selectbox(
                "Khung hình/giây (FPS)",
                ["24 fps (Nhanh hơn)", "30 fps (Mượt)", "Giữ nguyên"],
                index=0,
                key="mc_fps",
            )

        a1, a2, a3 = st.columns(3)
        with a1:
            audio_mix_mode = st.selectbox(
                "Xử lý âm thanh bài giảng",
                [
                    "Thay hoàn toàn bằng giọng MC",
                    "Giữ tiếng bài giảng (giảm nhỏ) + ghép giọng MC",
                ],
                index=0,
                key="mc_audio_mix",
            )
        with a2:
            lecture_vol = st.slider(
                "Âm lượng tiếng gốc bài giảng",
                min_value=0.05,
                max_value=1.0,
                value=0.20,
                step=0.05,
                key="mc_lec_vol",
                disabled=(audio_mix_mode == "Thay hoàn toàn bằng giọng MC"),
            )
        with a3:
            duration_mode = st.selectbox(
                "Độ dài video xuất ra",
                [
                    "Theo độ dài giọng đọc MC",
                    "Theo độ dài video bài giảng",
                    "Theo độ dài ngắn hơn",
                ],
                index=0,
                key="mc_dur_mode",
            )

        render_btn = st.button("🚀 Tạo MC & Xuất Video Bài Giảng Nhanh", type="primary")

    with mc_right:
        st.subheader("Xem trước & Tải Video Thành Phẩm")

        if up_mc_img is not None:
            st.image(up_mc_img, caption="Ảnh MC đã tải lên", width=220)

        if render_btn:
            if not has_ffmpeg():
                st.error("Chưa có FFmpeg trên máy chủ. Hãy thêm tệp `packages.txt` chứa `ffmpeg` và Reboot app.")
            elif up_lecture is None:
                st.warning("Vui lòng tải lên **Video bài giảng gốc** trước.")
            elif mc_mode.startswith("Chế độ 1") and (up_mc_img is None or not colab_server_url.strip()):
                st.warning("Chế độ 1 cần **Ảnh MC** và **Link máy chủ GPU Colab miễn phí**.")
            elif mc_mode.startswith("Chế độ 2") and up_mc_vid is None:
                st.warning("Chế độ 2 cần bạn tải lên **Video MC AI đã tạo sẵn**.")
            elif mc_mode.startswith("Chế độ 3") and up_mc_img is None:
                st.warning("Chế độ 3 cần bạn tải lên **Ảnh MC**.")
            elif (
                audio_source_choice == "Tải lên tệp giọng đọc riêng (.mp3, .wav, .m4a)"
                and up_custom_audio is None
            ):
                st.warning("Vui lòng tải lên tệp âm thanh giọng đọc.")
            else:
                work_dir = tempfile.mkdtemp(prefix="mc_studio_")
                prog = st.progress(0, text="Đang chuẩn bị tệp đầu vào...")
                t0 = time.perf_counter()

                try:
                    lec_ext = os.path.splitext(up_lecture.name)[1] or ".mp4"
                    lecture_path = os.path.join(work_dir, f"lecture{lec_ext}")
                    with open(lecture_path, "wb") as f:
                        f.write(up_lecture.getbuffer())

                    audio_path = None
                    if audio_source_choice == "Dùng luôn file giọng đọc MP3 vừa tạo ở Tab 1":
                        audio_path = os.path.join(work_dir, "tts_voice.mp3")
                        with open(audio_path, "wb") as f:
                            f.write(st.session_state["mp3_data"])
                    elif audio_source_choice == "Tải lên tệp giọng đọc riêng (.mp3, .wav, .m4a)":
                        aud_ext = os.path.splitext(up_custom_audio.name)[1] or ".mp3"
                        audio_path = os.path.join(work_dir, f"custom_voice{aud_ext}")
                        with open(audio_path, "wb") as f:
                            f.write(up_custom_audio.getbuffer())

                    mc_is_video = False
                    mc_source_path = None

                    if mc_mode.startswith("Chế độ 1"):
                        if audio_path is None:
                            raise RuntimeError("Chế độ 1 yêu cầu có file giọng đọc (từ Tab 1 hoặc tải lên).")
                        img_ext = os.path.splitext(up_mc_img.name)[1] or ".png"
                        mc_img_path = os.path.join(work_dir, f"mc_photo{img_ext}")
                        with open(mc_img_path, "wb") as f:
                            f.write(up_mc_img.getbuffer())

                        def on_colab_progress(pct, msg):
                            prog.progress(pct, text=msg)

                        mc_source_path = generate_mc_via_free_colab(
                            colab_url=colab_server_url,
                            mc_img_path=mc_img_path,
                            audio_path=audio_path,
                            preprocess=colab_preprocess,
                            still_mode=colab_still,
                            expression_scale=colab_expr,
                            use_enhancer=colab_enhancer,
                            work_dir=work_dir,
                            on_progress=on_colab_progress,
                        )
                        mc_is_video = True
                        st.session_state["mc_only_video_path"] = mc_source_path

                    elif mc_mode.startswith("Chế độ 2"):
                        vid_ext = os.path.splitext(up_mc_vid.name)[1] or ".mp4"
                        mc_source_path = os.path.join(work_dir, f"mc_ready{vid_ext}")
                        with open(mc_source_path, "wb") as f:
                            f.write(up_mc_vid.getbuffer())
                        mc_is_video = True
                        st.session_state["mc_only_video_path"] = None

                    else:
                        img_ext = os.path.splitext(up_mc_img.name)[1] or ".png"
                        mc_source_path = os.path.join(work_dir, f"mc_static{img_ext}")
                        with open(mc_source_path, "wb") as f:
                            f.write(up_mc_img.getbuffer())
                        mc_is_video = False
                        st.session_state["mc_only_video_path"] = None

                    prog.progress(82, text="Đang ghép MC vào bài giảng & xuất MP4 siêu tốc bằng FFmpeg...")
                    final_out = os.path.join(work_dir, "bai_giang_mc_ai.mp4")

                    composite_lecture_with_mc(
                        lecture_path=lecture_path,
                        mc_path=mc_source_path,
                        mc_is_video=mc_is_video,
                        audio_path=audio_path,
                        out_path=final_out,
                        work_dir=work_dir,
                        position=mc_position,
                        shape=mc_shape,
                        size_pct=mc_size_pct,
                        border_hex=mc_border_hex,
                        border_px=mc_border_px,
                        use_chroma_key=use_chroma,
                        chroma_hex=chroma_hex,
                        chroma_sim=chroma_sim,
                        chroma_blend=chroma_blend,
                        add_audio_wave=add_wave,
                        audio_mix_mode=audio_mix_mode,
                        lecture_vol=lecture_vol,
                        duration_mode=duration_mode,
                        output_res=out_res,
                        speed_preset=speed_preset,
                        target_fps=target_fps,
                    )

                    elapsed = time.perf_counter() - t0
                    size_mb = os.path.getsize(final_out) / (1024 * 1024)
                    prog.progress(100, text="Xuất video hoàn tất!")
                    time.sleep(0.3)
                    prog.empty()

                    old_path = st.session_state.get("final_video_path")
                    if old_path and os.path.exists(old_path):
                        old_dir = os.path.dirname(old_path)
                        if os.path.basename(old_dir).startswith("mc_studio_"):
                            shutil.rmtree(old_dir, ignore_errors=True)

                    st.session_state["final_video_path"] = final_out
                    st.session_state["final_video_summary"] = (
                        f"Xuất thành công trong {elapsed:.1f} giây • Dung lượng: {size_mb:.1f} MB."
                    )
                except Exception as exc:
                    prog.empty()
                    st.error(f"Quá trình tạo/xuất video gặp lỗi: {exc}")

        final_vid = st.session_state.get("final_video_path")
        if final_vid and os.path.exists(final_vid):
            st.success(st.session_state.get("final_video_summary", "Đã xuất video thành công!"))
            st.video(final_vid)
            with open(final_vid, "rb") as vf:
                st.download_button(
                    label="⬇️ Tải Video Bài Giảng Thành Phẩm (.mp4)",
                    data=vf,
                    file_name="bai_giang_mc_ai.mp4",
                    mime="video/mp4",
                )

            mc_only = st.session_state.get("mc_only_video_path")
            if mc_only and os.path.exists(mc_only):
                with open(mc_only, "rb") as mf:
                    st.download_button(
                        label="⬇️ Tải riêng video MC AI vừa sinh (.mp4)",
                        data=mf,
                        file_name="mc_ai_rieng.mp4",
                        mime="video/mp4",
                    )
        else:
            st.info(
                "Video bài giảng đã chèn MC sẽ hiện tại đây để bạn xem trực tiếp và tải về sau khi bấm **Tạo MC & Xuất Video Bài Giảng Nhanh**."
            )
