from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_THEME_COLOR

OUT = "POL_ADIF_RX_설명서_4대3.pptx"
prs = Presentation()
prs.slide_width = Inches(10)
prs.slide_height = Inches(7.5)

NAVY = RGBColor(18, 35, 55)
BLUE = RGBColor(27, 103, 145)
TEAL = RGBColor(26, 137, 139)
ORANGE = RGBColor(224, 119, 47)
RED = RGBColor(181, 61, 57)
INK = RGBColor(35, 45, 55)
MUTED = RGBColor(91, 105, 116)
LIGHT = RGBColor(235, 242, 245)
PALE = RGBColor(248, 250, 250)
WHITE = RGBColor(255, 255, 255)
GREEN = RGBColor(54, 128, 83)


def set_bg(slide, color=PALE):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_text(slide, text, x, y, w, h, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT, font="Aptos"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return box


def add_title(slide, title, subtitle=None, number=None):
    add_text(slide, title, 0.55, 0.3, 8.4, 0.5, 25, NAVY, True)
    if subtitle:
        add_text(slide, subtitle, 0.58, 0.83, 8.5, 0.3, 10.5, MUTED)
    if number is not None:
        add_text(slide, f"POL_ADIF_RX  /  {number:02d}", 8.75, 0.35, 0.8, 0.25, 9, TEAL, True, PP_ALIGN.RIGHT)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.58), Inches(1.18), Inches(8.84), Inches(0.025))
    line.fill.solid(); line.fill.fore_color.rgb = TEAL; line.line.fill.background()


def box(slide, text, x, y, w, h, fill=WHITE, line=LIGHT, size=15, color=INK, bold=False, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill
    s.line.color.rgb = line; s.line.width = Pt(1)
    tf = s.text_frame; tf.clear(); tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.12); tf.margin_right = Inches(0.12)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text; r.font.name = "Aptos"; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
    return s


def bullet(slide, items, x, y, w, h, size=15, color=INK):
    b = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = b.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = Inches(0.05); tf.margin_right = Inches(0.03)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item; p.level = 0; p.font.name = "Aptos"; p.font.size = Pt(size); p.font.color.rgb = color
        p.space_after = Pt(8)
    return b


def table(slide, rows, x, y, w, h, widths=None, header=True, font_size=12):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    if widths:
        for i, width in enumerate(widths): tbl.columns[i].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(value)
            cell.margin_left = Inches(0.08); cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04); cell.margin_bottom = Inches(0.04)
            cell.fill.solid(); cell.fill.fore_color.rgb = NAVY if header and r == 0 else (WHITE if r % 2 else LIGHT)
            for p in cell.text_frame.paragraphs:
                p.font.name = "Aptos"; p.font.size = Pt(font_size); p.font.color.rgb = WHITE if header and r == 0 else INK
                p.font.bold = header and r == 0
                p.alignment = PP_ALIGN.CENTER if c == 0 or (header and r == 0) else PP_ALIGN.LEFT
    return tbl


def arrow(slide, x1, y1, x2, y2, color=TEAL):
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb = color; line.line.width = Pt(2.5); line.line.end_arrowhead = True
    return line

# 1
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, NAVY)
add_text(slide, "POL_ADIF_RX", 0.65, 0.85, 8.7, 0.8, 42, WHITE, True)
add_text(slide, "ESP32-S3 기반 ADIF 수신 에뮬레이터 / I2C 분석기", 0.7, 1.75, 8.2, 0.5, 20, RGBColor(168, 220, 216), False)
box(slide, "TCON DUT  →  I2C 수신  →  ESP32-S3  →  USB CDC  →  PC", 0.7, 3.0, 8.5, 0.8, TEAL, TEAL, 19, WHITE, True)
add_text(slide, "설계 기준: TX 경로의 반대 방향\n문서 버전 1.0  |  2026-08-27", 0.72, 5.55, 5.5, 0.8, 15, WHITE)
add_text(slide, "4:3 Technical Guide", 7.0, 6.55, 2.0, 0.3, 11, RGBColor(168,220,216), False, PP_ALIGN.RIGHT)

# 2
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "1. 시스템 목적과 데이터 방향", "TX의 명령 실행 장치를 RX 수신·응답 장치로 전환", 1)
box(slide, "기존 TX\nPC → USB → ESP32 Master\n→ TCON DUT", 0.7, 2.0, 2.35, 1.65, LIGHT, LIGHT, 16, NAVY, True)
arrow(slide, 3.2, 2.8, 3.75, 2.8, ORANGE)
box(slide, "반전된 RX\nTCON DUT → I2C → ESP32 Slave\n→ USB → PC", 3.75, 2.0, 2.75, 1.65, RGBColor(221, 240, 239), TEAL, 16, NAVY, True)
arrow(slide, 6.65, 2.8, 7.5, 2.8, ORANGE)
box(slide, "PC 분석기\nRX 로그 확인\n응답 데이터 준비", 7.5, 2.0, 1.8, 1.65, RGBColor(255, 238, 222), ORANGE, 15, NAVY, True)
bullet(slide, ["START: 수신 캡처를 시작하고 큐를 초기화", "SEND: 다음 I2C Read에 응답할 바이트를 준비", "I2C Write: 수신 프레임을 큐에 저장한 뒤 메인 루프에서 USB 출력", "I2C Read: 마지막 SEND 데이터를 슬레이브 응답으로 전송"], 1.0, 4.45, 8.0, 1.7, 16)

# 3
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "2. ESP32-S3 핀과 전기 연결", "현재 펌웨어에 고정된 GPIO 및 버스 파라미터", 2)
table(slide, [["신호", "ESP32-S3", "방향", "설명"], ["I2C_SCL", "GPIO5", "입력", "I2C 클록"], ["I2C_SDA", "GPIO6", "양방향", "I2C 데이터"], ["USB D+/D-", "Native USB", "양방향", "USB CDC On Boot"], ["GND", "GND", "공통", "TCON fixture와 반드시 공통"], ["I2C 주소", "0x62 (7-bit)", "-", "8-bit 표기 시 0xC4"]], 0.7, 1.65, 8.55, 3.35, [1.45, 1.65, 1.35, 4.1], True, 14)
box(slide, "TCON DUT", 1.05, 5.65, 1.7, 0.65, NAVY, NAVY, 15, WHITE, True)
arrow(slide, 2.8, 5.97, 4.0, 5.97, TEAL)
box(slide, "GPIO6  SDA\nGPIO5  SCL\nGND", 4.0, 5.42, 2.0, 1.1, RGBColor(221,240,239), TEAL, 15, NAVY, True)
arrow(slide, 6.1, 5.97, 7.0, 5.97, TEAL)
box(slide, "ESP32-S3\nSlave 0x62", 7.0, 5.65, 1.85, 0.65, TEAL, TEAL, 14, WHITE, True)
add_text(slide, "주의: GPIO5/6의 풀업 전압은 연결 대상의 I/O 전압과 맞춰야 합니다.", 0.8, 6.85, 8.5, 0.3, 11, RED, True, PP_ALIGN.CENTER)

# 4
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "3. USB 연결과 포트 식별", "네이티브 USB CDC에서 제품명으로 RX 장치를 구분", 3)
box(slide, "ESP32-S3\nUSB.productName\nESP32_POL_RX", 0.85, 1.75, 2.35, 1.45, RGBColor(221,240,239), TEAL, 17, NAVY, True)
arrow(slide, 3.35, 2.47, 4.25, 2.47, TEAL)
box(slide, "PC USB CDC\n가상 COM 포트\n115200 baud", 4.25, 1.75, 2.35, 1.45, LIGHT, BLUE, 17, NAVY, True)
arrow(slide, 6.75, 2.47, 7.3, 2.47, TEAL)
box(slide, "분석 프로그램\n라인 단위 ASCII", 7.3, 1.75, 1.75, 1.45, RGBColor(255,238,222), ORANGE, 15, NAVY, True)
bullet(slide, ["Arduino IDE: ESP32-S3 보드 선택", "Tools > USB CDC On Boot: Enabled", "업로드 후 운영체제에서 USB 제품명 ESP32_POL_RX로 확인", "라인 종단: LF(\\n) 또는 CR/LF(\\r\\n)", "펌웨어 부팅 보고: BOOT,ESP32_POL_RX / READY,I2C_SLAVE=0x62,SDA=6,SCL=5"], 1.0, 4.05, 8.0, 2.0, 16)

# 5
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "4. USB 명령 프로토콜", "운용에 필요한 시작·응답 준비·상태 확인 명령", 4)
table(slide, [["명령", "기능", "예상 응답"], ["PING", "장치 확인", "PONG,ESP32_POL_RX"], ["START", "캡처 시작 + RX 큐 초기화", "STARTED"], ["STOP", "캡처 중지", "STOPPED"], ["STATUS", "상태 및 주소 확인", "STATUS,RUNNING,I2C=0x62"], ["SEND,AA,BB,CC", "다음 I2C Read 응답 준비", "SENT,3"]], 0.65, 1.55, 8.7, 3.65, [2.15, 3.4, 3.15], True, 14)
box(slide, "권장 시작 순서", 0.9, 5.65, 1.7, 0.55, NAVY, NAVY, 14, WHITE, True)
box(slide, "PING  →  STATUS  →  START  →  SEND (필요 시)", 2.8, 5.65, 5.9, 0.55, RGBColor(221,240,239), TEAL, 16, NAVY, True)

# 6
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "5. RX 수신 시퀀스", "I2C 콜백과 메인 루프의 역할 분리", 5)
steps = [("① START", "captureEnabled = true\n큐 초기화", TEAL), ("② I2C Write", "onReceive\n프레임 캡처", BLUE), ("③ Queue", "최대 8 프레임\n버퍼링", ORANGE), ("④ USB Report", "메인 루프에서\nRX 로그 출력", GREEN)]
for i, (head, desc, col) in enumerate(steps):
    x = 0.65 + i * 2.25
    box(slide, head, x, 1.8, 1.75, 0.62, col, col, 15, WHITE, True)
    box(slide, desc, x, 2.55, 1.75, 1.18, WHITE, col, 14, NAVY, True)
    if i < 3: arrow(slide, x + 1.78, 2.75, x + 2.18, 2.75, MUTED)
add_text(slide, "수신 로그 포맷", 0.8, 4.45, 2.0, 0.3, 16, NAVY, True)
box(slide, "RX,<millis>,<length>,<hex bytes>", 2.8, 4.28, 5.9, 0.62, NAVY, NAVY, 18, WHITE, True)
box(slide, "예:  RX,1240,4,F8 00 01 02", 2.0, 5.35, 6.4, 0.7, RGBColor(255,238,222), ORANGE, 17, NAVY, True)
add_text(slide, "I2C 콜백 안에서는 Serial 출력 대신 큐에 저장하고, loop()에서 순서대로 USB에 보고합니다.", 0.85, 6.5, 8.2, 0.4, 13, MUTED, False, PP_ALIGN.CENTER)

# 7 timing
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "6. 타이밍 시퀀스: I2C Write 수신", "400 kHz 버스에서 한 트랜잭션이 RX 로그가 되기까지", 6)
add_text(slide, "시간 →", 7.95, 1.55, 1.0, 0.25, 11, MUTED, True)
# grid
for x in [2.0, 3.4, 4.8, 6.2, 7.6, 9.0]:
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(1.8), Inches(x), Inches(5.9)); line.line.color.rgb = LIGHT; line.line.width = Pt(1)
labels = [("START", 0.75), ("START 이후", 2.05), ("주소", 3.35), ("R/W", 4.75), ("DATA[0..n]", 5.95), ("STOP", 8.05)]
for text, x in labels: add_text(slide, text, x, 1.52, 1.15, 0.25, 11, MUTED, True, PP_ALIGN.CENTER)
rows = [("SCL", 2.02), ("SDA", 2.82), ("onReceive", 3.62), ("Queue", 4.42), ("USB", 5.22)]
for name, y in rows: add_text(slide, name, 0.55, y-0.15, 1.25, 0.3, 14, NAVY, True)
# wave segments
for y, segments in [(2.02, [(0.9,1.8,0),(1.8,2.6,1),(2.6,3.4,0),(3.4,4.2,1),(4.2,5.0,0),(5.0,5.8,1),(5.8,6.6,0),(6.6,7.4,1),(7.4,8.2,0),(8.2,8.9,1)]), (2.82, [(0.9,2.0,1),(2.0,2.7,0),(2.7,3.5,1),(3.5,4.3,0),(4.3,5.1,1),(5.1,5.9,0),(5.9,6.7,1),(6.7,7.5,0),(7.5,8.9,1)])]:
    for a,b,level in segments:
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(a), Inches(y - 0.18 if level else y + 0.18), Inches(b), Inches(y - 0.18 if level else y + 0.18)); line.line.color.rgb = TEAL; line.line.width = Pt(2)
# process bars
box(slide, "프레임 생성\nmillis() 타임스탬프", 3.4, 3.36, 2.2, 0.55, RGBColor(221,240,239), TEAL, 13, NAVY, True)
box(slide, "rxQueue[head] 저장", 4.8, 4.16, 2.0, 0.55, RGBColor(255,238,222), ORANGE, 13, NAVY, True)
box(slide, "RX,... 라인 출력", 6.2, 4.96, 2.0, 0.55, RGBColor(226,241,229), GREEN, 13, NAVY, True)
add_text(slide, "버스 비트 시간: 400 kHz 기준 약 2.5 µs/bit (실제 프레임 시간은 바이트 수와 ACK/START/STOP에 따라 증가)", 0.75, 6.45, 8.45, 0.4, 12, RED, True, PP_ALIGN.CENTER)

# 8 timing read
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "7. 타이밍 시퀀스: I2C Read 응답", "SEND로 준비한 응답을 onRequest에서 즉시 제공", 7)
box(slide, "PC", 0.8, 1.75, 1.25, 0.7, NAVY, NAVY, 16, WHITE, True)
box(slide, "ESP32 RX\nresponseBuffer", 3.25, 1.75, 2.0, 0.7, TEAL, TEAL, 16, WHITE, True)
box(slide, "TCON DUT\nMaster Read", 7.15, 1.75, 1.8, 0.7, ORANGE, ORANGE, 16, WHITE, True)
arrow(slide, 2.1, 2.1, 3.2, 2.1, BLUE); add_text(slide, "SEND,90,01,00\\nSENT,3", 2.18, 1.35, 1.5, 0.55, 11, BLUE, True, PP_ALIGN.CENTER)
arrow(slide, 7.0, 2.1, 5.4, 2.1, ORANGE); add_text(slide, "I2C Read 요청", 5.55, 1.55, 1.3, 0.3, 11, ORANGE, True, PP_ALIGN.CENTER)
arrow(slide, 5.4, 2.55, 7.0, 2.55, TEAL); add_text(slide, "onRequest()  →  90 01 00", 5.65, 2.75, 1.6, 0.4, 11, TEAL, True, PP_ALIGN.CENTER)
box(slide, "권장 타이밍", 0.8, 4.0, 1.8, 0.6, NAVY, NAVY, 15, WHITE, True)
bullet(slide, ["1. PC가 SEND로 responseBuffer를 갱신", "2. TCON이 I2C Read를 시작", "3. ESP32-S3 onRequest()에서 responseBuffer 전송", "4. TCON의 ACK/STOP 이후 다음 명령 또는 다음 트랜잭션 진행"], 2.95, 3.82, 6.1, 1.7, 16)
add_text(slide, "현재 구현은 마지막 SEND 데이터만 유지합니다. 명령별 응답 테이블은 다음 단계에서 추가할 수 있습니다.", 0.8, 6.45, 8.4, 0.35, 12, RED, True, PP_ALIGN.CENTER)

# 9 state
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "8. 상태 전이와 버퍼 조건", "캡처 제어와 프레임 유실 조건을 명확히 확인", 8)
box(slide, "IDLE\ncaptureEnabled = false", 0.9, 2.0, 2.1, 1.0, LIGHT, BLUE, 17, NAVY, True)
arrow(slide, 3.1, 2.5, 4.0, 2.5, TEAL)
box(slide, "RUNNING\nSTART 이후 캡처", 4.0, 2.0, 2.1, 1.0, RGBColor(221,240,239), TEAL, 17, NAVY, True)
arrow(slide, 6.1, 2.5, 7.3, 2.5, ORANGE)
box(slide, "IDLE\nSTOP 이후", 7.3, 2.0, 1.7, 1.0, LIGHT, BLUE, 16, NAVY, True)
add_text(slide, "START", 3.28, 2.05, 0.65, 0.25, 11, TEAL, True, PP_ALIGN.CENTER)
add_text(slide, "STOP", 6.38, 2.05, 0.65, 0.25, 11, ORANGE, True, PP_ALIGN.CENTER)
table(slide, [["항목", "값", "동작"], ["RX queue", "8 슬롯", "head가 tail을 만나면 신규 프레임 폐기"], ["프레임 최대", "32 bytes", "초과 바이트는 읽고 폐기"], ["USB line", "127 chars", "초과 입력 시 ERR,LINE_TOO_LONG"], ["캡처 전 수신", "기록 안 함", "START 이후 프레임만 RX 보고"]], 0.75, 4.05, 8.5, 2.15, [1.8, 1.5, 5.2], True, 13)

# 10
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide); add_title(slide, "9. 설치·검증 절차", "전기 연결부터 첫 RX 로그까지", 9)
steps = ["1  Arduino IDE에서 .ino 열기", "2  ESP32-S3 보드 선택", "3  USB CDC On Boot = Enabled", "4  GPIO5/6/GND 연결 및 전압 확인", "5  업로드 후 ESP32_POL_RX 포트 선택", "6  PING → STATUS → START", "7  TCON I2C Write 발생 확인", "8  RX,<millis>,... 로그 확인"]
for i, text in enumerate(steps):
    col = i % 2; row = i // 2
    box(slide, text, 0.8 + col * 4.35, 1.7 + row * 1.05, 3.9, 0.65, WHITE, TEAL if col == 0 else ORANGE, 15, NAVY, True)
box(slide, "정상 부팅 예", 0.9, 6.0, 1.5, 0.5, NAVY, NAVY, 14, WHITE, True)
box(slide, "BOOT,ESP32_POL_RX\nREADY,I2C_SLAVE=0x62,SDA=6,SCL=5", 2.7, 5.85, 6.25, 0.8, RGBColor(221,240,239), TEAL, 14, NAVY, True)

# 11
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, NAVY); add_title(slide, "10. 현재 범위와 다음 확장", "첫 RX 시퀀스 검증을 위한 구현 경계", 10)
add_text(slide, "현재 포함", 0.9, 1.7, 3.2, 0.4, 20, RGBColor(168,220,216), True)
bullet(slide, ["I2C slave 0x62 / 400 kHz", "GPIO5 SCL, GPIO6 SDA", "START / STOP / STATUS / PING", "SEND 기반 I2C Read 응답", "I2C Write 수신 큐 및 USB RX 로그", "ESP32_POL_RX USB 제품명"], 1.0, 2.25, 3.4, 3.2, 16, WHITE)
add_text(slide, "다음 단계 후보", 5.35, 1.7, 3.2, 0.4, 20, RGBColor(255, 205, 159), True)
bullet(slide, ["TX 원본과 실제 바이트 시퀀스 대조", "명령별 자동 응답 테이블", "프레임 헤더/길이/CRC 해석", "I2C repeated-start 및 레지스터 주소 처리", "PC 분석 GUI와 CSV 저장", "오실로스코프 기준 타이밍 캡처"], 5.45, 2.25, 3.7, 3.2, 16, WHITE)
add_text(slide, "POL_ADIF_RX  |  ESP32-S3  |  4:3", 0.85, 6.55, 8.3, 0.3, 12, RGBColor(168,220,216), False, PP_ALIGN.CENTER)

prs.save(OUT)
print(OUT)
