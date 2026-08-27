import ctypes
import queue
import shutil
import subprocess
import sys
import threading
import re
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import serial
from serial.tools import list_ports

MODE7 = {"기본값 (30 10 00 07 80 04 B0)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0xB0], "사용자 정의 프리셋": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0xB0]}
HEX = [f"{n:X}" for n in range(16)]
BITS = {"정상 (0)": 0, "오류 (1)": 1}
MODE10_INITIATORS = {"TX 주체 (0)": 0, "RX 주체: TX로 IRQ 전송 (1)": 1}
MODE7_RESOLUTIONS = {
    "1920 x 1080 (FHD)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "1920 x 1200 (WUXGA)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "2560 x 1440 (QHD)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "2560 x 1600 (WQXGA)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "2880 x 1800": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "3440 x 1440 (UWQHD)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "3840 x 2160 (4K UHD)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "3840 x 2400": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "4096 x 2160 (DCI 4K)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "5120 x 1440 (DQHD)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "5120 x 2160 (5K UW)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "5120 x 2880 (5K)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "6016 x 3384 (6K)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "7680 x 4320 (8K UHD)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "1280 x 720 (HD)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "1366 x 768 (HD+)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "1600 x 900 (HD+)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "1600 x 1200 (UXGA)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "1920 x 1280": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
    "2048 x 1152 (2K)": [0x30, 0x10, 0x00, 0x07, 0x80, 0x04, 0x38],
}


def dpi_aware():
    if hasattr(ctypes, "windll"):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except (AttributeError, OSError):
                pass


class RxGui(tk.Tk):
    def __init__(self):
        dpi_aware()
        super().__init__()
        self.title("POL_RX_USB - ADIF RX Controller")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        window_width = min(1280, max(1040, screen_width - 80))
        window_height = min(900, max(760, screen_height - 100))
        self.geometry(f"{window_width}x{window_height}")
        self.minsize(1040, 760)
        self.serial_port = None
        self.reader = None
        self.stop_reader = threading.Event()
        self.lines = queue.Queue()
        self.mode7 = tk.StringVar(value=list(MODE7)[0])
        self.mode7_resolution = tk.StringVar(value=list(MODE7_RESOLUTIONS)[0])
        self.mode7_response = tk.StringVar(value="30")
        self.mode10_initiator = tk.StringVar(value="RX 주체: TX로 IRQ 전송 (1)")
        self.dpn = [tk.StringVar(value=x) for x in "1A2B3"]
        self.fw_main = tk.StringVar(value="A02")
        self.fw_high = tk.StringVar(value="1")
        self.fw_low = tk.StringVar(value="A")
        self.flags = {}
        self.hex_labels = {}
        self.firmware = tk.StringVar()
        self.flash_port = tk.StringVar()
        self.flash_address = tk.StringVar(value="0x0")
        self.flash_baud = tk.StringVar(value="921600")
        self.flash_process = None
        self.flash_progress = tk.DoubleVar(value=0)
        self.flash_status = tk.StringVar(value="대기 중")
        self.build_ui()
        self.refresh_ports()
        self.after(1000, self.auto_refresh_ports)
        self.after(50, self.consume_lines)

    def build_ui(self):
        style = ttk.Style(self)
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 11))
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"))
        outer = ttk.Frame(self, padding=18); outer.pack(fill="both", expand=True)
        outer.rowconfigure(0, weight=1); outer.columnconfigure(0, weight=1)
        tabs = ttk.Notebook(outer); tabs.grid(sticky="nsew")
        rx = ttk.Frame(tabs, padding=18); flash = ttk.Frame(tabs, padding=18)
        tabs.add(rx, text="RX Controller"); tabs.add(flash, text="Firmware Download")
        self.build_rx(rx); self.build_flash(flash)

    def build_rx(self, root):
        root.columnconfigure(1, weight=1); root.rowconfigure(6, weight=1)
        ttk.Label(root, text="POL_RX_USB", style="Title.TLabel").grid(row=0, columnspan=3, sticky="w")
        ttk.Label(root, text="I2C_INT LOW 10 ms  ->  Mode10  ->  Mode7  ->  Mode8  ->  Mode9", style="Subtitle.TLabel").grid(row=1, columnspan=3, sticky="w", pady=(4, 16))
        frame = ttk.LabelFrame(root, text="USB connection", padding=12); frame.grid(row=2, columnspan=3, sticky="ew"); frame.columnconfigure(1, weight=1)
        ttk.Label(frame, text="USB port").grid(row=0, column=0, sticky="w")
        self.port_box = ttk.Combobox(frame, state="readonly", width=45); self.port_box.grid(row=0, column=1, sticky="ew", padx=10)
        self.connection_status = tk.Label(
            frame,
            text="● 미접속",
            width=13,
            fg="white",
            bg="#d9534f",
            font=("Segoe UI", 11, "bold"),
            relief="solid",
            bd=1,
            padx=10,
            pady=5,
            anchor="center",
        )
        self.connection_status.grid(row=0, column=2, sticky="e", padx=(8, 0))
        ttk.Button(frame, text="Refresh", command=self.refresh_ports).grid(row=0, column=3, padx=(8, 0))
        self.connect_button = tk.Button(
            frame,
            text="Connect",
            command=self.toggle_connection,
            width=12,
            font=("Segoe UI", 10, "bold"),
            bg="#d9534f",
            fg="white",
            activebackground="#c9302c",
            activeforeground="white",
            relief="raised",
            bd=1,
        )
        self.connect_button.grid(row=1, column=0, sticky="w", pady=(12, 0))
        self.send_esp32_button = tk.Button(
            frame,
            text="SEND ESP32",
            command=self.send_all_settings,
            width=14,
            font=("Segoe UI", 10, "bold"),
            bg="#2f80ed",
            fg="white",
            activebackground="#1a68d1",
            activeforeground="white",
            relief="raised",
            bd=1,
        )
        self.send_esp32_button.grid(row=1, column=1, sticky="w", padx=(18, 0), pady=(12, 0))
        tk.Button(frame, text="STOP", command=lambda: self.send("STOP"), width=10, font=("Segoe UI", 10, "bold")).grid(row=1, column=2, sticky="e", pady=(12, 0), padx=(16, 0))
        actions = ttk.Frame(frame); actions.grid(row=1, column=3, sticky="e", pady=(12, 0))
        ttk.Button(actions, text="PING", command=lambda: self.send("PING")).pack(side="left", padx=3)
        ttk.Button(actions, text="START", command=lambda: self.send("START")).pack(side="left", padx=3)
        pins = ttk.LabelFrame(root, text="ESP32-S3 RX hardware pins", padding=10)
        pins.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        ttk.Label(pins, text="I2C SDA: GPIO6", font=("Segoe UI", 10, "bold"), foreground="#176b72").pack(side="left", padx=(4, 28))
        ttk.Label(pins, text="I2C SCL: GPIO5", font=("Segoe UI", 10, "bold"), foreground="#176b72").pack(side="left", padx=28)
        ttk.Label(pins, text="I2C_INT: GPIO17", font=("Segoe UI", 10, "bold"), foreground="#176b72").pack(side="left", padx=28)
        ttk.Label(pins, text="I2C: 0x62 / 400 kHz", font=("Segoe UI", 10, "bold"), foreground="#176b72").pack(side="left", padx=28)
        modes = ttk.LabelFrame(root, text="Decoded ADIF response settings", padding=12); modes.grid(row=4, columnspan=3, sticky="ew", pady=(14, 0)); modes.columnconfigure(1, weight=1)
        self.build_mode10(modes, 0); self.build_mode7(modes, 1); self.build_mode8(modes, 2); self.build_mode9(modes, 3)
        logs = ttk.LabelFrame(root, text="USB log", padding=10); logs.grid(row=6, columnspan=3, sticky="nsew", pady=(14, 0)); logs.columnconfigure(0, weight=1); logs.rowconfigure(0, weight=1)
        self.log = tk.Text(logs, state="disabled", font=("Consolas", 10), wrap="none"); self.log.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(logs, command=self.log.yview); scroll.grid(row=0, column=1, sticky="ns"); self.log.configure(yscrollcommand=scroll.set)

    def build_mode7(self, parent, row):
        ttk.Label(parent, text="Mode 7", style="Section.TLabel", width=12).grid(row=row, column=0, sticky="nw", pady=8)
        body = ttk.Frame(parent); body.grid(row=row, column=1, columnspan=2, sticky="ew", pady=6); body.columnconfigure(0, weight=1)
        ttk.Label(body, text="해상도").grid(row=0, column=0, sticky="w")
        resolution = ttk.Combobox(body, textvariable=self.mode7_resolution, state="readonly", values=list(MODE7_RESOLUTIONS))
        resolution.grid(row=0, column=1, sticky="ew", padx=8); resolution.bind("<<ComboboxSelected>>", lambda _: self.update_hex(7))
        ttk.Label(body, text="응답값").grid(row=0, column=2, sticky="e")
        response = ttk.Combobox(body, textvariable=self.mode7_response, state="readonly", values=[f"{n:02X}" for n in range(256)], width=5, justify="center")
        response.grid(row=0, column=3, padx=8); response.bind("<<ComboboxSelected>>", lambda _: self.update_hex(7))
        ttk.Button(body, text="Set Mode 7", command=lambda: self.set_mode(7)).grid(row=0, column=4, padx=(4, 0))
        self.hex_labels[7] = ttk.Label(body, text="HEX: 30 10 00 07 80 04 38", foreground="#176b72", font=("Consolas", 10, "bold")); self.hex_labels[7].grid(row=1, columnspan=5, sticky="w", pady=(5, 0))
        ttk.Label(body, text="해상도는 테스트 프리셋이며, 응답값은 별도로 변경할 수 있습니다.", foreground="#5b6974").grid(row=2, columnspan=5, sticky="w")

    def build_mode10(self, parent, row):
        ttk.Label(parent, text="Mode 10", style="Section.TLabel", width=12).grid(row=row, column=0, sticky="nw", pady=8)
        body = ttk.Frame(parent); body.grid(row=row, column=1, columnspan=2, sticky="ew", pady=6); body.columnconfigure(0, weight=1)
        ttk.Label(body, text="I2C_INT 발생 주체").grid(row=0, column=0, sticky="w")
        selector = ttk.Combobox(body, textvariable=self.mode10_initiator, state="readonly", values=list(MODE10_INITIATORS), width=32)
        selector.grid(row=0, column=1, sticky="w", padx=8); selector.bind("<<ComboboxSelected>>", lambda _: self.update_hex(10))
        ttk.Button(body, text="Set Mode 10", command=lambda: self.set_mode(10)).grid(row=0, column=2, padx=8)
        self.hex_labels[10] = ttk.Label(body, text="HEX: 01", foreground="#176b72", font=("Consolas", 10, "bold")); self.hex_labels[10].grid(row=1, columnspan=3, sticky="w", pady=(5, 0))
        ttk.Label(body, text="TX 주체 = 00, RX에서 TX로 I2C_INT를 전송 = 01", foreground="#5b6974").grid(row=2, columnspan=3, sticky="w")

    def build_mode8(self, parent, row):
        ttk.Label(parent, text="Mode 8", style="Section.TLabel", width=12).grid(row=row, column=0, sticky="nw", pady=8)
        body = ttk.Frame(parent); body.grid(row=row, column=1, columnspan=2, sticky="ew", pady=6)
        ttk.Label(body, text="DPN").grid(row=0, column=0, sticky="w")
        for i, var in enumerate(self.dpn):
            box = ttk.Combobox(body, textvariable=var, state="readonly", values=list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"), width=3, justify="center"); box.grid(row=0, column=i + 1, padx=2); box.bind("<<ComboboxSelected>>", lambda _: self.update_hex(8))
        ttk.Label(body, text="FW main").grid(row=1, column=0, sticky="w", pady=(8, 0))
        box = ttk.Combobox(body, textvariable=self.fw_main, state="readonly", values=[f"{letter}{n:02d}" for letter in "XA" for n in range(100)], width=7); box.grid(row=1, column=1, columnspan=2, sticky="w", pady=(8, 0)); box.bind("<<ComboboxSelected>>", lambda _: self.update_hex(8))
        ttk.Label(body, text="FW sub").grid(row=1, column=3, sticky="e", pady=(8, 0))
        for col, var in ((4, self.fw_high), (5, self.fw_low)):
            box = ttk.Combobox(body, textvariable=var, state="readonly", values=HEX, width=3, justify="center"); box.grid(row=1, column=col, padx=2, pady=(8, 0)); box.bind("<<ComboboxSelected>>", lambda _: self.update_hex(8))
        ttk.Label(body, text="Reserved 00 00 00").grid(row=1, column=6, columnspan=2, sticky="w", pady=(8, 0)); ttk.Button(body, text="Set Mode 8", command=lambda: self.set_mode(8)).grid(row=0, column=7, sticky="e")
        self.hex_labels[8] = ttk.Label(body, text="HEX: 31 41 32 42 33 82 1A 00 00 00", foreground="#176b72", font=("Consolas", 10, "bold")); self.hex_labels[8].grid(row=2, columnspan=8, sticky="w", pady=(5, 0))

    def build_mode9(self, parent, row):
        ttk.Label(parent, text="Mode 9", style="Section.TLabel", width=12).grid(row=row, column=0, sticky="nw", pady=8)
        body = ttk.Frame(parent); body.grid(row=row, column=1, columnspan=2, sticky="ew", pady=6)
        fields = [("Flash memory", "flash"), ("PSR memory", "psr"), ("eDP lane 0", "lane0"), ("eDP lane 1", "lane1"), ("eDP lane 2", "lane2"), ("eDP lane 3", "lane3"), ("Multiple detect", "multi")]
        for i, (label, key) in enumerate(fields):
            r, c = (i // 2) * 2, (i % 2) * 2; ttk.Label(body, text=label).grid(row=r, column=c, sticky="e", padx=(0, 5), pady=3)
            var = tk.StringVar(value="오류 (1)" if key in ("flash", "lane2") else "정상 (0)"); self.flags[key] = var
            box = ttk.Combobox(body, textvariable=var, state="readonly", values=list(BITS), width=12); box.grid(row=r, column=c + 1, sticky="w", padx=(0, 12), pady=3); box.bind("<<ComboboxSelected>>", lambda _: self.update_hex(9))
        ttk.Button(body, text="Set Mode 9", command=lambda: self.set_mode(9)).grid(row=6, column=3, sticky="w", pady=3)
        self.hex_labels[9] = ttk.Label(body, text="HEX: 02 00 00 04 00 00 00 00 00 00 00", foreground="#176b72", font=("Consolas", 10, "bold")); self.hex_labels[9].grid(row=7, columnspan=8, sticky="w", pady=(5, 0))

    def build_flash(self, root):
        root.columnconfigure(1, weight=1); root.rowconfigure(7, weight=1)
        ttk.Label(root, text="ESP32-S3 Firmware Download", style="Title.TLabel").grid(row=0, columnspan=3, sticky="w")
        ttk.Label(root, text="esptool로 선택한 .bin 펌웨어를 ESP32-S3에 기록합니다.", style="Subtitle.TLabel").grid(row=1, columnspan=3, sticky="w", pady=(4, 18))
        ttk.Label(root, text="Firmware .ino").grid(row=2, column=0, sticky="w", pady=8); ttk.Entry(root, textvariable=self.firmware).grid(row=2, column=1, sticky="ew", padx=10); ttk.Button(root, text="Browse...", command=self.choose_firmware).grid(row=2, column=2)
        ttk.Label(root, text="USB port").grid(row=3, column=0, sticky="w", pady=8); self.flash_box = ttk.Combobox(root, textvariable=self.flash_port, state="readonly"); self.flash_box.grid(row=3, column=1, sticky="ew", padx=10); ttk.Button(root, text="Refresh", command=self.refresh_ports).grid(row=3, column=2)
        ttk.Label(root, text="Flash address").grid(row=4, column=0, sticky="w", pady=8); ttk.Entry(root, textvariable=self.flash_address, width=16).grid(row=4, column=1, sticky="w", padx=10); ttk.Label(root, text="Baud").grid(row=4, column=1, sticky="e", padx=(0, 120)); ttk.Combobox(root, textvariable=self.flash_baud, state="readonly", values=("115200", "460800", "921600"), width=12).grid(row=4, column=2, sticky="w")
        self.flash_button = ttk.Button(root, text="Compile + Download", command=self.start_flash); self.flash_button.grid(row=5, column=0, sticky="w", pady=18)
        ttk.Progressbar(root, variable=self.flash_progress, maximum=100).grid(row=5, column=1, sticky="ew", padx=10, pady=18)
        ttk.Label(root, textvariable=self.flash_status).grid(row=5, column=2, sticky="e", pady=18)
        ttk.Label(root, text=".ino 선택 시 arduino-cli로 ESP32-S3 컴파일 후 생성된 .bin을 자동 다운로드합니다.", foreground="#5b6974").grid(row=6, columnspan=3, sticky="w")
        logs = ttk.LabelFrame(root, text="Download log", padding=10); logs.grid(row=7, columnspan=3, sticky="nsew", pady=(14, 0)); logs.columnconfigure(0, weight=1); logs.rowconfigure(0, weight=1); self.flash_log = tk.Text(logs, state="disabled", font=("Consolas", 10), wrap="none"); self.flash_log.grid(row=0, column=0, sticky="nsew")

    def values(self, mode):
        if mode == 10: return [MODE10_INITIATORS[self.mode10_initiator.get()]]
        if mode == 7:
            values = list(MODE7_RESOLUTIONS[self.mode7_resolution.get()])
            values[0] = int(self.mode7_response.get(), 16)
            return values
        if mode == 8:
            main = self.fw_main.get(); return [ord(v.get()) for v in self.dpn] + [(0x80 if main[0] == "A" else 0) | int(main[1:]), int(self.fw_high.get(), 16) * 16 + int(self.fw_low.get(), 16), 0, 0, 0]
        result = [0] * 11; result[0] = BITS[self.flags["flash"].get()] | (BITS[self.flags["psr"].get()] << 1); result[1] = sum(BITS[self.flags[f"lane{n}"].get()] << n for n in range(4)); result[3] = 4 if BITS[self.flags["lane2"].get()] else 0; result[10] = BITS[self.flags["multi"].get()]; return result

    def update_hex(self, mode): self.hex_labels[mode].configure(text="HEX: " + " ".join(f"{v:02X}" for v in self.values(mode)))
    def refresh_ports(self):
        devices = list(list_ports.comports())
        devices.sort(key=lambda port: (0 if port.vid == 0x303A else 1, port.device))
        ports = [f"{port.device} - {port.description}" for port in devices]
        previous_rx = self.port_box.get() if hasattr(self, "port_box") else ""
        previous_flash = self.flash_port.get()
        self.port_box["values"] = ports
        self.flash_box["values"] = ports
        if ports:
            rx_match = next((item for item in ports if item == previous_rx), ports[0])
            flash_match = next((item for item in ports if item == previous_flash), ports[0])
            self.port_box.set(rx_match)
            self.flash_port.set(flash_match)
        else:
            self.port_box.set("")
            self.flash_port.set("")
        self.update_connection_status()
    def auto_refresh_ports(self):
        if not (self.serial_port and self.serial_port.is_open):
            self.refresh_ports()
        self.after(1000, self.auto_refresh_ports)
    def selected_device(self): return self.port_box.get().split(" - ", 1)[0] if self.port_box.get() else ""
    def update_connection_status(self):
        if self.serial_port and self.serial_port.is_open:
            self.connection_status.config(text="● 연결됨", bg="#2f80ed", fg="white")
            self.connect_button.config(text="Disconnect", bg="#2f80ed", fg="white", activebackground="#1a68d1", activeforeground="white")
        else:
            self.connection_status.config(text="● 미접속", bg="#d9534f", fg="white")
            self.connect_button.config(text="Connect", bg="#d9534f", fg="white", activebackground="#c9302c", activeforeground="white")
    def toggle_connection(self): self.disconnect() if self.serial_port and self.serial_port.is_open else self.connect()
    def connect(self):
        self.refresh_ports()
        device = self.selected_device()
        if not device: messagebox.showwarning("Port", "POL_RX_USB 포트를 선택하세요."); return
        available = {port.device: port for port in list_ports.comports()}
        if device not in available:
            messagebox.showwarning("Port", "선택한 COM 포트가 현재 연결되어 있지 않습니다. USB를 다시 연결하고 Refresh를 누르세요."); return
        try: self.serial_port = serial.Serial(device, 115200, timeout=0.2)
        except serial.SerialException as exc: messagebox.showerror("Connection", str(exc)); return
        self.stop_reader.clear(); self.reader = threading.Thread(target=self.read_serial, daemon=True); self.reader.start(); self.connect_button.configure(text="Disconnect"); self.write_log(f"[connected] {device}"); self.write_log("[ready] 설정값을 ESP32로 전송한 뒤 START SEQUENCE를 누르세요."); self.update_connection_status()
    def disconnect(self):
        self.stop_reader.set()
        if self.serial_port: self.serial_port.close()
        self.serial_port = None; self.connect_button.configure(text="Connect"); self.update_connection_status()
    def read_serial(self):
        while not self.stop_reader.is_set() and self.serial_port:
            try:
                line = self.serial_port.readline().decode("ascii", errors="replace").strip()
                if line: self.lines.put(line)
            except (serial.SerialException, OSError): break
    def consume_lines(self):
        while not self.lines.empty(): self.write_log(self.lines.get_nowait())
        self.after(50, self.consume_lines)
    def write_log(self, text): self.log.configure(state="normal"); self.log.insert("end", text + "\n"); self.log.see("end"); self.log.configure(state="disabled")
    def send(self, command):
        if not self.serial_port or not self.serial_port.is_open: messagebox.showwarning("Connection", "먼저 POL_RX_USB에 연결하세요."); return
        self.serial_port.write((command + "\n").encode("ascii")); self.write_log("> " + command)
    def set_mode(self, mode): self.send("MODE," + str(mode) + "," + ",".join(f"{v:02X}" for v in self.values(mode)))
    def send_all_settings(self):
        if not self.serial_port or not self.serial_port.is_open:
            messagebox.showwarning("Connection", "먼저 ESP32_POL_RX에 연결하세요."); return
        self.set_mode(10)
        for mode in (7, 8, 9):
            self.set_mode(mode)
        self.send("CONFIG_READY")
    def choose_firmware(self):
        path = filedialog.askopenfilename(filetypes=(("Arduino sketch", "*.ino"), ("Binary firmware", "*.bin"), ("All files", "*.*")))
        if path: self.firmware.set(path)
    def start_flash(self):
        firmware = Path(self.firmware.get()); port = self.flash_port.get().split(" - ", 1)[0] if self.flash_port.get() else ""
        if not firmware.is_file(): messagebox.showwarning("Firmware", ".ino 또는 .bin 펌웨어를 선택하세요."); return
        if not port: messagebox.showwarning("Port", "ESP32-S3 USB 포트를 선택하세요."); return
        if self.serial_port and self.serial_port.is_open:
            self.write_log("[flash] RX USB 연결을 해제합니다.")
            self.disconnect()
        self.flash_progress.set(0); self.flash_status.set("준비 중"); self.flash_button.configure(state="disabled")
        threading.Thread(target=self.prepare_and_flash, args=(firmware, port), daemon=True).start()

    def find_arduino_cli(self):
        candidates = [
            shutil.which("arduino-cli"),
            str(Path.home() / "AppData" / "Local" / "Programs" / "Arduino CLI" / "arduino-cli.exe"),
            str(Path.home() / "AppData" / "Local" / "arduino-cli" / "arduino-cli.exe"),
            r"C:\Program Files\Arduino CLI\arduino-cli.exe",
            r"C:\Program Files (x86)\Arduino CLI\arduino-cli.exe",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).is_file():
                return candidate
        return None

    def prepare_and_flash(self, firmware, port):
        try:
            binary = firmware
            if firmware.suffix.lower() == ".ino":
                arduino_cli = self.find_arduino_cli()
                if not arduino_cli:
                    raise RuntimeError("arduino-cli.exe를 찾을 수 없습니다. Arduino CLI 설치 후 PATH에 추가하거나 기본 설치 위치에 설치하세요.")
                self.set_flash_status("컴파일 중", None)
                with tempfile.TemporaryDirectory(prefix="pol_rx_build_") as temp_root:
                    temp_root = Path(temp_root)
                    sketch_dir = temp_root / firmware.stem
                    build_dir = temp_root / "build"
                    sketch_dir.mkdir()
                    shutil.copy2(firmware, sketch_dir / f"{firmware.stem}.ino")
                    compile_command = [arduino_cli, "compile", "--fqbn", "esp32:esp32:esp32s3", "--build-path", str(build_dir), str(sketch_dir)]
                    self.append_flash("> " + " ".join(compile_command))
                    result = subprocess.run(compile_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
                    for line in result.stdout.splitlines(): self.append_flash(line)
                    if result.returncode != 0: raise RuntimeError(f"arduino-cli compile failed ({result.returncode})")
                    binary = self.find_compiled_image(build_dir, firmware.stem)
                    self.set_flash_status("다운로드 준비", 0)
                    self.flash_binary(binary, port)
            else:
                self.flash_binary(binary, port)
        except Exception as exc: self.append_flash(f"[error] {exc}")
        finally: self.flash_process = None; self.after(0, lambda: (self.flash_button.configure(state="normal"), self.flash_status.set("완료" if self.flash_progress.get() >= 100 else "오류")))

    def find_compiled_image(self, build_dir, sketch_name):
        files = {path.name: path for path in Path(build_dir).glob("*.bin")}
        app = files.get(f"{sketch_name}.ino.bin") or files.get(f"{sketch_name}.bin")
        bootloader = files.get(f"{sketch_name}.ino.bootloader.bin") or files.get(f"{sketch_name}.bootloader.bin")
        partitions = files.get(f"{sketch_name}.ino.partitions.bin") or files.get(f"{sketch_name}.partitions.bin")
        boot_app0 = files.get("boot_app0.bin")
        missing = [name for name, path in (("app", app), ("bootloader", bootloader), ("partitions", partitions), ("boot_app0", boot_app0)) if path is None]
        if missing:
            raise RuntimeError("컴파일 결과 누락: " + ", ".join(missing))
        return app, bootloader, partitions, boot_app0
    def flash_binary(self, binary, port):
        self.set_flash_status("다운로드 중", 0)
        python_command = sys.executable if not getattr(sys, "frozen", False) else "python"
        if isinstance(binary, tuple):
            app, bootloader, partitions, boot_app0 = binary
            command = [python_command, "-m", "esptool", "--chip", "esp32s3", "--port", port, "--baud", self.flash_baud.get(), "write-flash", "0x0", str(bootloader), "0x8000", str(partitions), "0xE000", str(boot_app0), "0x10000", str(app)]
        else:
            command = [python_command, "-m", "esptool", "--chip", "esp32s3", "--port", port, "--baud", self.flash_baud.get(), "write-flash", self.flash_address.get(), str(binary)]
        self.append_flash("> " + " ".join(command))
        self.flash_process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1)
        for line in self.flash_process.stdout:
            text = line.rstrip(); self.append_flash(text)
            match = re.search(r"(\d{1,3})%", text)
            if match: self.set_flash_status("다운로드 중", float(match.group(1)))
        result = self.flash_process.wait()
        if result != 0: raise RuntimeError(f"esptool failed ({result})")
        self.set_flash_status("다운로드 완료", 100)
        self.append_flash(f"[exit code: {result}]")
    def set_flash_status(self, status, progress):
        self.after(0, self._set_flash_status, status, progress)
    def _set_flash_status(self, status, progress):
        self.flash_status.set(status)
        if progress is not None: self.flash_progress.set(progress)
    def append_flash(self, text): self.after(0, self._append_flash, text)
    def _append_flash(self, text): self.flash_log.configure(state="normal"); self.flash_log.insert("end", text + "\n"); self.flash_log.see("end"); self.flash_log.configure(state="disabled")
    def destroy(self): self.disconnect(); super().destroy()


if __name__ == "__main__":
    RxGui().mainloop()
