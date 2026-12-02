
import sys
import time
import math
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFrame
)
from PySide6.QtCore import QTimer, Qt
import pyqtgraph as pg
# ดึง Logic การคำนวณมาจากไฟล์ Systems.py
from Systems import analyze_vibration
from Systems import Transmissibility,Status_Transmissibility
from Systems import calc_avg_transmissibility
from Systems import Peak_to_Peak
from Systems import Settling_Time,Status_Settling_Time
from Systems import Rebound_Compression_Ratio,Status_Rebound_Compression_Ratio
from Systems import FFT_Spectrum
from Systems import Status_Dampingratio



class VibrationMonitorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shock Absorber Test System")
        self.resize(1360, 820)
        self.setStyleSheet("""
            QMainWindow, QWidget#CentralWidget {
                background-color: #061325;
                color: #ffffff;
                font-family: 'Segoe UI', Tahoma, sans-serif;
            }
            QFrame#Card {
                background-color: #0b1d36;
                border: 1px solid #1e3a5f;
                border-radius: 10px;
            }
        """)

        # =========================================================================
        # 1. ตัวแปรเก็บข้อมูลและเวลา (คงเดิม 100%)
        # =========================================================================
        self.t_Wheel = []
        self.a_Real_Wheel = []
        self.t_Body = []
        self.a_Real_body = []

        self.start_time = 0.0
        self.is_running = False

        # ตัวแปร Auto-Zero Calibration
        self.calib_samples = 100
        self.calib_wheel_buf = []
        self.calib_body_buf = []
        self.offset_wheel = 0.0
        self.offset_body = 0.0
        self.is_calibrated = False

        # Main Container
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(14, 12, 14, 10)
        main_layout.setSpacing(10)

        # =========================================================================
        # 2. HEADER BAR (แถบชื่อระบบด้านบน + ป้ายสถานะ SYSTEM READY)
        # =========================================================================
        header_layout = QHBoxLayout()

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        lbl_main_title = QLabel("Shock Absorber Test System")
        lbl_main_title.setStyleSheet("font-size: 24px; font-weight: bold; color: #ffffff;")
        lbl_sub_title = QLabel("Suspension Vibration Analysis  •  100 Hz Real-time Monitoring")
        lbl_sub_title.setStyleSheet("font-size: 13px; color: #94a3b8;")
        title_box.addWidget(lbl_main_title)
        title_box.addWidget(lbl_sub_title)

        header_layout.addLayout(title_box)
        header_layout.addStretch()

        # กล่องสถานะมุมขวาบน
        right_header = QVBoxLayout()
        right_header.setAlignment(Qt.AlignRight)
        self.lbl_sys_status = QLabel("●  SYSTEM READY")
        self.lbl_sys_status.setStyleSheet("""
            background-color: #092b1e;
            border: 1px solid #00e676;
            border-radius: 15px;
            color: #00e676;
            font-size: 13px;
            font-weight: bold;
            padding: 5px 16px;
        """)
        self.lbl_clock = QLabel("ยังไม่เพิ่มข้อมูล (วัน/เวลา)")
        self.lbl_clock.setAlignment(Qt.AlignRight)
        self.lbl_clock.setStyleSheet("font-size: 11px; color: #94a3b8; margin-top: 2px;")
        right_header.addWidget(self.lbl_sys_status)
        right_header.addWidget(self.lbl_clock)

        header_layout.addLayout(right_header)
        main_layout.addLayout(header_layout)

        # =========================================================================
        # 3. KPI CARDS ROW (การ์ดตัวเลข 5 ใบเรียงแนวนอนตามภาพ)
        # =========================================================================
        kpi_layout = QHBoxLayout()
        kpi_layout.setSpacing(10)

        # ฟังก์ชันช่วยสร้างการ์ด KPI ให้หน้าตาเหมือนกันทั้ง 5 ใบ
        def create_kpi_card(title_text, range_text):
            card = QFrame()
            card.setObjectName("Card")
            card.setFixedHeight(145)
            vbox = QVBoxLayout(card)
            vbox.setContentsMargins(12, 10, 12, 10)
            vbox.setSpacing(4)

            lbl_title = QLabel(title_text)
            lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #e2e8f0;")

            lbl_val = QLabel("0.00")
            lbl_val.setAlignment(Qt.AlignCenter)
            lbl_val.setStyleSheet("font-size: 32px; font-weight: bold; color: #00e676;")

            lbl_status = QLabel("✔  WAITING")
            lbl_status.setAlignment(Qt.AlignCenter)
            lbl_status.setStyleSheet("font-size: 12px; font-weight: bold; color: #00e676;")

            lbl_range = QLabel(range_text)
            lbl_range.setAlignment(Qt.AlignCenter)
            lbl_range.setStyleSheet("font-size: 11px; color: #94a3b8;")

            vbox.addWidget(lbl_title)
            vbox.addWidget(lbl_val)
            vbox.addWidget(lbl_status)
            vbox.addWidget(lbl_range)
            return card, lbl_val, lbl_status

        # สร้างการ์ดทั้ง 5 ใบตามลำดับในภาพ
        card_zeta, self.lbl_zeta, self.lbl_zeta_status = create_kpi_card("Damping Ratio (ζ)", "(0.20 – 0.40)")
        card_app,  self.lbl_app,  self.lbl_app_status  = create_kpi_card("Peak-to-Peak (a_p-p)", "(≤ 2.50 g)")
        card_ts,   self.lbl_ts,   self.lbl_ts_status   = create_kpi_card("Settling Time (t_s)", "(0.8 – 1.5 s)")
        card_rrc,  self.lbl_rrc,  self.lbl_rrc_status  = create_kpi_card("Rebound / Comp Ratio", "(1.5 : 1 – 3.0 : 1)")
        card_ta,   self.lbl_Ta,   self.lbl_Ta_status   = create_kpi_card("Transmissibility (Ta)", "(0.15 – 0.30)")

        kpi_layout.addWidget(card_zeta)
        kpi_layout.addWidget(card_app)
        kpi_layout.addWidget(card_ts)
        kpi_layout.addWidget(card_rrc)
        kpi_layout.addWidget(card_ta)
        main_layout.addLayout(kpi_layout)

        # =========================================================================
        # 4. MIDDLE SECTION (ซ้าย: กราฟ Real-time 60% | ขวา: กราฟ FFT + Summary 40%)
        # =========================================================================
        mid_layout = QHBoxLayout()
        mid_layout.setSpacing(10)

        # --- กล่องซ้าย: Vibration Signal (Real-time) ---
        left_graph_card = QFrame()
        left_graph_card.setObjectName("Card")
        left_graph_vbox = QVBoxLayout(left_graph_card)
        left_graph_vbox.setContentsMargins(12, 10, 12, 10)

        lbl_vib_title = QLabel("📊  Vibration Signal (Real-time)")
        lbl_vib_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff;")
        left_graph_vbox.addWidget(lbl_vib_title)

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('#081629')
        self.plot_widget.showGrid(x=True, y=True, alpha=0.25)
        self.plot_widget.setLabel('left', 'Acceleration (g)', color='#cbd5e1', size='10pt')
        self.plot_widget.setLabel('bottom', 'Time (s)', color='#cbd5e1', size='10pt')
        self.plot_widget.setYRange(-2.0, 2.0)
        self.plot_widget.addLegend(offset=(-10, 10))

        self.curve_wheel = self.plot_widget.plot(
            pen=pg.mkPen(color='#0095ff', width=2), name='Wheel (Lower)'
        )
        self.curve_body = self.plot_widget.plot(
            pen=pg.mkPen(color='#ff8c00', width=2), name='Body (Upper)'
        )
        left_graph_vbox.addWidget(self.plot_widget)

        # --- กล่องขวา: แบ่งบน (FFT) และ ล่าง (Shock Condition Summary) ---
        right_col_vbox = QVBoxLayout()
        right_col_vbox.setSpacing(10)

        # 4.1 การ์ดกราฟ FFT
        fft_card = QFrame()
        fft_card.setObjectName("Card")
        fft_vbox = QVBoxLayout(fft_card)
        fft_vbox.setContentsMargins(12, 10, 12, 10)

        fft_header = QHBoxLayout()
        lbl_fft_title = QLabel("📶  Frequency Spectrum (FFT)")
        lbl_fft_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff;")
        self.lbl_fft = QLabel("Body: 0.00 Hz | Wheel: 0.00 Hz")
        self.lbl_fft.setStyleSheet("font-size: 12px; color: #38bdf8; font-weight: bold;")
        fft_header.addWidget(lbl_fft_title)
        fft_header.addStretch()
        fft_header.addWidget(self.lbl_fft)
        fft_vbox.addLayout(fft_header)

        self.plot_fft = pg.PlotWidget()
        self.plot_fft.setBackground('#081629')
        self.plot_fft.setLabel('bottom', 'Frequency (Hz)', color='#cbd5e1', size='9pt')
        self.plot_fft.setLabel('left', 'Amplitude', color='#cbd5e1', size='9pt')
        self.plot_fft.setXRange(0, 25)
        self.plot_fft.showGrid(x=True, y=True, alpha=0.25)
        self.plot_fft.addLegend(offset=(-10, 10))

        # ใช้สีม่วงและฟ้าให้กลมกลืนกับธีม
        self.curve_fft_body = self.plot_fft.plot(
            pen=pg.mkPen('#a855f7', width=2), fillLevel=0, brush=(168, 85, 247, 80), name='Body'
        )
        self.curve_fft_wheel = self.plot_fft.plot(
            pen=pg.mkPen('#38bdf8', width=1.5), name='Wheel'
        )
        fft_vbox.addWidget(self.plot_fft)

        # 4.2 การ์ด Shock Condition Summary (สรุปสภาพโช้ค)
        summary_card = QFrame()
        summary_card.setObjectName("Card")
        summary_card.setFixedHeight(135)
        sum_vbox = QVBoxLayout(summary_card)
        sum_vbox.setContentsMargins(12, 8, 12, 8)

        lbl_sum_title = QLabel("📋  Shock Condition Summary")
        lbl_sum_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff;")
        sum_vbox.addWidget(lbl_sum_title)

        sum_content = QHBoxLayout()
        self.lbl_overall_cond = QLabel("✔  SHOCK CONDITION:\n     WAITING DATA")
        self.lbl_overall_cond.setStyleSheet("font-size: 16px; font-weight: bold; color: #00e676;")

        chk_list = QVBoxLayout()
        self.lbl_chk1 = QLabel("✔  Damping: ยังไม่เพิ่มข้อมูล")
        self.lbl_chk2 = QLabel("✔  Absorption: ยังไม่เพิ่มข้อมูล")
        self.lbl_chk3 = QLabel("✔  Ride Comfort: ยังไม่เพิ่มข้อมูล")
        for lbl in (self.lbl_chk1, self.lbl_chk2, self.lbl_chk3):
            lbl.setStyleSheet("font-size: 12px; color: #cbd5e1;")
            chk_list.addWidget(lbl)

        sum_content.addWidget(self.lbl_overall_cond)
        sum_content.addStretch()
        sum_content.addLayout(chk_list)
        sum_vbox.addLayout(sum_content)

        right_col_vbox.addWidget(fft_card, stretch=3)
        right_col_vbox.addWidget(summary_card, stretch=2)

        mid_layout.addWidget(left_graph_card, stretch=6)
        mid_layout.addLayout(right_col_vbox, stretch=4)
        main_layout.addLayout(mid_layout, stretch=1)

        # =========================================================================
        # 5. BOTTOM SECTION (ซ้าย: Test Control Panel | ขวา: Test Information)
        # =========================================================================
        bot_layout = QHBoxLayout()
        bot_layout.setSpacing(10)

        # --- ซ้าย: Test Control Panel ---
        ctrl_card = QFrame()
        ctrl_card.setObjectName("Card")
        ctrl_card.setFixedHeight(115)
        ctrl_vbox = QVBoxLayout(ctrl_card)
        ctrl_vbox.setContentsMargins(12, 8, 12, 10)

        lbl_ctrl_title = QLabel("🎛  Test Control Panel")
        lbl_ctrl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #ffffff;")
        ctrl_vbox.addWidget(lbl_ctrl_title)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_start = QPushButton("▶  START TEST\nเริ่มเก็บข้อมูล")
        self.btn_start.setStyleSheet("""
            QPushButton {
                background-color: #00994d; color: white; font-size: 13px;
                font-weight: bold; border-radius: 8px; padding: 8px;
            }
            QPushButton:hover { background-color: #00b359; }
        """)
        self.btn_start.clicked.connect(self.start_monitoring)

        self.btn_stop = QPushButton("⏹  STOP TEST\nหยุดการทดสอบ")
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet("""
            QPushButton {
                background-color: #cc2929; color: white; font-size: 13px;
                font-weight: bold; border-radius: 8px; padding: 8px;
            }
            QPushButton:hover { background-color: #e62e2e; }
            QPushButton:disabled { background-color: #4a1c1c; color: #888888; }
        """)
        self.btn_stop.clicked.connect(self.stop_monitoring)

        self.btn_clear = QPushButton("🗑  CLEAR DATA\nล้างค่าเริ่มต้นใหม่")
        self.btn_clear.setStyleSheet("""
            QPushButton {
                background-color: #1d63b8; color: white; font-size: 13px;
                font-weight: bold; border-radius: 8px; padding: 8px;
            }
            QPushButton:hover { background-color: #2575d6; }
        """)
        self.btn_clear.clicked.connect(self.clear_data)

        # ปุ่มเสริมตามภาพ (ยังไม่ผูกฟังก์ชัน)
        self.btn_history = QPushButton("🕒  TEST HISTORY\nยังไม่เพิ่มข้อมูล")
        self.btn_history.setStyleSheet("""
            QPushButton {
                background-color: #5b3cc4; color: white; font-size: 13px;
                font-weight: bold; border-radius: 8px; padding: 8px;
            }
            QPushButton:hover { background-color: #6f4ce6; }
        """)

        btn_row.addWidget(self.btn_start)
        btn_row.addWidget(self.btn_stop)
        btn_row.addWidget(self.btn_clear)
        btn_row.addWidget(self.btn_history)
        ctrl_vbox.addLayout(btn_row)

        # --- ขวา: Test Information ---
        info_card = QFrame()
        info_card.setObjectName("Card")
        info_card.setFixedHeight(115)
        info_vbox = QVBoxLayout(info_card)
        info_vbox.setContentsMargins(12, 8, 12, 8)

        lbl_info_title = QLabel("ℹ  Test Information")
        lbl_info_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #ffffff;")
        info_vbox.addWidget(lbl_info_title)

        lbl_info_detail = QLabel(
            "Vehicle :  ยังไม่เพิ่มข้อมูล\n"
            "Test Mode :  ยังไม่เพิ่มข้อมูล\n"
            "Sampling :  100 Hz (Real-time)\n"
            "Sensor :  ADXL1002 (Upper / Lower)"
        )
        lbl_info_detail.setStyleSheet("font-size: 12px; color: #cbd5e1; line-height: 1.3;")
        info_vbox.addWidget(lbl_info_detail)

        bot_layout.addWidget(ctrl_card, stretch=6)
        bot_layout.addWidget(info_card, stretch=4)
        main_layout.addLayout(bot_layout)

        # =========================================================================
        # 6. FOOTER STATUS BAR (แถบสถานะล่างสุด)
        # =========================================================================
        footer_lbl = QLabel("🟢 Data Logging : Ready   |   Database : ยังไม่เพิ่มข้อมูล   |   Last Test : ยังไม่เพิ่มข้อมูล")
        footer_lbl.setStyleSheet("font-size: 11px; color: #94a3b8; padding-top: 2px;")
        main_layout.addWidget(footer_lbl)

        # =========================================================================
        # 7. TIMER (10 ms = 100 Hz)
        # =========================================================================
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_loop)

    #เริ่มเก็บข้อมูลและวาดกราฟ
    #คำสั่ง setEnabled() คือคำสั่งสำหรับ เปิดหรือปิดการใช้งาน (ล็อก/ปลดล็อก) (False/True)
    def start_monitoring(self):
        if not self.is_running:
            self.is_running = True
            if len(self.t_Wheel) == 0:
                self.start_time = time.perf_counter()
            self.btn_start.setEnabled(False)
            self.btn_stop.setEnabled(True)
            self.timer.start(10)

    def stop_monitoring(self):
        self.is_running = False
        self.timer.stop()
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)

        if len(self.t_Wheel) > 0:
            self.curve_wheel.setData(self.t_Wheel, self.a_Real_Wheel)
            self.curve_body.setData(self.t_Body, self.a_Real_body)
            self.plot_widget.setXRange(0, max(self.t_Wheel[-1], self.t_Body[-1]))

    def clear_data(self):
        self.stop_monitoring()
        self.t_Wheel.clear()
        self.a_Real_Wheel.clear()
        self.t_Body.clear()
        self.a_Real_body.clear()
        self.curve_wheel.setData([], [])
        self.curve_body.setData([], [])
        self.plot_widget.setXRange(0, 5)
        self.lbl_zeta.setText("Damping Ratio (ζ):  Waiting...")
        self.lbl_Ta.setText("Transmissibility (Ta):  Waiting...")


    def update_loop(self):
        now = time.perf_counter() - self.start_time

        #===================================================================================
        # ส่วนรับค่าจากเซนเซอร์จริง
        #เมื่อรับค่า g จริงจาก senser จะเหลือแค่
        # ส่วนรับค่าจริงจากฮาร์ดแวร์ (ADC + ADXL1002 และเซนเซอร์ความเร็ว)
        # 1. แปลงค่าแรงดันจาก ADC เป็นค่า g ดิบ (ที่ยังมีแรงโน้มถ่วงโลก 1g รวมอยู่)
        #senser_Wheel = (v_wheel - 2.50) / 0.040  # ค่า g ดิบจากเซนเซอร์ตัวล่าง (ล้อ)
        #senser_body = (v_body - 2.50) / 0.040  # ค่า g ดิบจากเซนเซอร์ตัวบน (ตัวถัง)
        #vehicle_speed = read_speed_sensor()  # ค่าความเร็วจริง (หน่วย km/h)
        # =================================================================================


        # =================================================================================
        # ส่วนจำลองสถานการณ์ (0 - 10 วินาทีแรก = รถจอดนิ่ง / หลัง 10 วินาที = รถวิ่งตกหลุม)

        if now < 10.0:
            # ช่วงที่ 1 (0.0 - 10.0 วินาที): รถจอดนิ่งสนิท
            vehicle_speed = 0.0
            senser_Wheel = 1.0  # ค่าแรงโน้มถ่วงโลก 1g (ยังไม่ได้หัก Offset)
            senser_body = 1.0  # ค่าแรงโน้มถ่วงโลก 1g (ยังไม่ได้หัก Offset)
        else:
            # ช่วงที่ 2 (ตั้งแต่ 10.0 วินาทีเป็นต้นไป): รถเริ่มวิ่ง (สมมติ 60 km/h) และเจอหลุมทุกๆ 3 วินาที
            vehicle_speed = 60.0
            t_drive = now - 10.0  # นับเวลาตั้งแต่เริ่มออกตัว เพื่อให้คลื่นลูกแรกเริ่มสวยๆ ที่วินาทีที่ 10.0 พอดี
            t_cycle = t_drive % 3.0

            senser_Wheel = (1.5 * math.exp(-1.5 * t_cycle) * math.sin(2 * math.pi * 2.5 * t_cycle)) + 1.0
            senser_body = (0.45 * math.exp(-1.2 * t_cycle) * math.sin(2 * math.pi * 1.5 * t_cycle)) + 1.0
        # ====================================================================================================


        # =================================================================================
        # Auto-Zero Calibration: ทำงานเฉพาะตอนความเร็วรถ = 0 (หรือ < 0.5 km/h)
        if vehicle_speed <= 0.5:
            self.calib_wheel_buf.append(senser_Wheel)
            self.calib_body_buf.append(senser_body)

            # เมื่อจอดนิ่งครบ 100 จุดต่อเนื่อง (1.0 วินาที) ให้อัปเดตค่า Zero Offset ใหม่
            if len(self.calib_wheel_buf) >= self.calib_samples:
                self.offset_wheel = sum(self.calib_wheel_buf) / len(self.calib_wheel_buf)
                self.offset_body = sum(self.calib_body_buf) / len(self.calib_body_buf)
                self.is_calibrated = True

                # ล้าง Buffer เพื่อเตรียมนับรอบถัดไป (ถ้ายังจอดแช่อยู่ก็จะอัปเดตทุกๆ 1 วินาที)
                self.calib_wheel_buf.clear()
                self.calib_body_buf.clear()
        else:
            # ถ้ารถเริ่มเคลื่อนที่ (Speed > 0.5) ให้ล้างค่าที่เก็บค้างไว้ทิ้งทันที
            if len(self.calib_wheel_buf) > 0:
                self.calib_wheel_buf.clear()
                self.calib_body_buf.clear()

        # =================================================================================
        # นำค่า Offset ล่าสุดมาหักลบออก
        real_g_wheel = senser_Wheel - self.offset_wheel
        real_g_body = senser_body - self.offset_body


        # 2. ถ้าอยากตัดสัญญาณรบกวนเบาๆ (เช่น ไม่เกิน ±0.05g) ให้เซ็ตเป็น 0.0 (ห้ามข้ามการ append เด็ดขาด!)
        #if abs(real_g_wheel) < 0.05:
            #real_g_wheel = 0.0

        #if abs(real_g_body) < 0.05:
            #real_g_body = 0.0



        #==================================================================================
        #ส่วนของการบันทึกเวลาของ ค่า g senser บน/ล่าง
        self.t_Wheel.append(time.perf_counter() - self.start_time)
        self.a_Real_Wheel.append(real_g_wheel)

        self.t_Body.append(time.perf_counter() - self.start_time)
        self.a_Real_body.append(real_g_body)
        #==================================================================================



        #=================================================================================
        # อัปเดตเส้นกราฟ (โชว์ 300 จุดล่าสุด)
        #ดึงเฉพาะข้อมูล 300 ตัวสุดท้ายนับจากท้าย List มาจนถึงตัวล่าสุด
        #แก้อาการหน่วง
        # 300  จุดเท่ากับ 3.0 วินาที
        self.curve_wheel.setData(self.t_Wheel[-300:], self.a_Real_Wheel[-300:])
        self.curve_body.setData(self.t_Body[-300:], self.a_Real_body[-300:])
        #================================================================================

        #==============================================================================
        #หน้าต่างกล้องของแกนเวลา แกน X ให้วิ่งตามเส้นกราฟล่าสุดไปเรื่อยๆ โดยให้มองเห็นช่วงเวลาล่าสุดทีละ 5 วินาที เสมอ
        current_t = self.t_Wheel[-1]
        self.plot_widget.setXRange(max(0, current_t - 5.0), max(5.0, current_t))
        #self.plot_widget.setXRange(จุดเริ่มต้น, จุดสิ้นสุด)
        #===============================================================================================================
        #เทคนิค จำกัดจังหวะให้ส่งข้อมูลไปคำนวณใน Systems.py และอัปเดตตัวเลขบนหน้าจอแค่ทุกๆ 0.1 วินาที (10 ครั้งต่อวินาที)
        #แทนที่จะส่งไปคำนวณทุกๆ 0.01 วินาที (100 ครั้งต่อวินาที) ซึ่งช่วยประหยัดแรง CPU

        # ส่งข้อมูลไปให้ฟังก์ชันใน Systems.py คำนวณทุกๆ 10 รอบ
        #เซนเซอร์ส่งค่ามา 100 ครั้งต่อวินาที แต่ให้มันคำนวณ zeta แค่ 10 ครั้งต่อวินาที
        #10 = ทุก 0.1  วินาที
        if len(self.a_Real_body) % 10 == 0:
            _, latest_zeta = analyze_vibration(self.a_Real_body[-200:])# 200 = 2.0 วินาที เพื่อให้คลื่นครบ 2 รอบหรือมากกว่า

            #Damping Ratio =======================================================================================
            #ของเดิม
            #if latest_zeta is not None:
             #   self.lbl_zeta.setText(f"{latest_zeta:.4f}")

            # 1. แปลงค่า None เป็น 0.0 เพื่อป้องกัน Error ตอนรถจอดนิ่ง
            zeta_val = latest_zeta if latest_zeta is not None else 0.0

            # 2. อัปเดตตัวเลขใหญ่ตรงกลางการ์ด (self.lbl_zeta)
            self.lbl_zeta.setText(f"{zeta_val:.2f}")

            # 3. ดึงข้อความและสีจาก Systems.py มาอัปเดตป้ายสถานะ (self.lbl_zeta_status)
            text, bg_color, text_color = Status_Dampingratio(zeta_val)

            self.lbl_zeta_status.setText(text)
            self.lbl_zeta_status.setStyleSheet(f"""
                            QLabel {{
                                background-color: {bg_color};
                                color: {text_color};
                                border: 1px solid {text_color};
                                border-radius: 5px;
                                padding: 2px 8px;
                                font-weight: bold;
                                font-size: 11px;
                            }}
                        """)



            #=====================================================================================================

            #คำนวณ Settling Time จากหน้าต่างข้อมูล 3.0 วินาทีล่าสุด (300 จุด)
            ts_val = Settling_Time(self.t_Body[-300:], self.a_Real_body[-300:])

            #แสดงตัวเลขเวลาอย่างเดียวในช่องตัวเลขใหญ่ (การ์ดจะได้ไม่ขยายจนล้นจอ)
            self.lbl_ts.setText(f"{ts_val:.2f} s")

            #ดึงข้อความและสีจาก Systems.py มาแสดงผลที่ป้ายสถานะด้านล่าง
            ts_text, ts_color = Status_Settling_Time(ts_val)
            self.lbl_ts_status.setText(ts_text)
            self.lbl_ts_status.setStyleSheet(f"""
                            QLabel {{
                                color: {ts_color};
                                border: 1px solid {ts_color};
                                border-radius: 5px;
                                padding: 2px 8px;
                                font-weight: bold;
                                font-size: 11px;
                            }}
                        """)

        # อัปเดตค่าเฉลี่ย Ta ทุกๆ 10 รอบ (0.1 วินาที) โดยเฉลี่ยจากข้อมูล 1 วินาทีล่าสุด (100 จุด)
        #ความหมายคือการเอา 100 ค่าไปหารห่าค่า เฉลี่ยเพื่อให้คำนวณ
        if min(len(self.a_Real_body), len(self.a_Real_Wheel)) >= 100 and min(len(self.a_Real_body), len(self.a_Real_Wheel)) % 10 == 0:

            #Transmissibility==================================================================================================
            ta_avg = calc_avg_transmissibility(self.a_Real_body[-100:], self.a_Real_Wheel[-100:])# 100 = 1.0 วินาที
            self.lbl_Ta.setText(f"{ta_avg * 100:.0f} %")

            # ดึงข้อความและสีจาก Systems.py มาแสดงผลที่ป้ายสถานะของการ์ด Ta
            ta_text, ta_color = Status_Transmissibility(ta_avg)
            self.lbl_Ta_status.setText(ta_text)
            self.lbl_Ta_status.setStyleSheet(f"""
                            QLabel {{
                                color: {ta_color};
                                border: 1px solid {ta_color};
                                border-radius: 5px;
                                padding: 2px 8px;
                                font-weight: bold;
                                font-size: 11px;
                            }}
                        """)
            # ===============================================================================================


            #Peak-to-Peak===============================================================================================
            # คำนวณ Peak-to-Peak ของตัวถัง (1.0 วินาทีล่าสุด = 100 จุดล่าสุด)
            app_body = Peak_to_Peak(self.a_Real_body[-100:])
            app_wheel = Peak_to_Peak(self.a_Real_Wheel[-100:])
            # แสดงผลบนหน้าจอ (พร้อมเช็กเกณฑ์โช้คยัน > 2.5g ตามเอกสาร)
            if app_body > 2.5:
                self.lbl_app.setText(f"{app_body:.2f} g  [WARNING: Bottom-out!]")
            else:
                self.lbl_app.setText(f"{app_body:.2f} g / {app_wheel:.2f} g")

            #=========================================================================================================

            # 4. Rebound-to-Compression Ratio (ย้อนหลัง 1.5 วินาที = 150 จุด)=================================================
            # คำนวณเฉพาะตอนมีแรงกระแทกเกิน 0.25g เพื่อกันค่าเพี้ยนตอนวิ่งทางเรียบ
            if app_body > 0.25:
                r_rc = Rebound_Compression_Ratio(
                    self.t_Body[-150:], self.a_Real_body[-150:],
                    self.t_Wheel[-150:], self.a_Real_Wheel[-150:]
                )
                self.lbl_rrc.setText(f"{r_rc:.2f} : 1")
            else:
                r_rc = 0.0
                self.lbl_rrc.setText("-- : 1")

            # ดึงข้อความและสีจาก Systems.py มาแสดงผลที่ป้ายสถานะด้านล่าง
            rrc_text, rrc_color = Status_Rebound_Compression_Ratio(r_rc)
            self.lbl_rrc_status.setText(rrc_text)
            self.lbl_rrc_status.setStyleSheet(f"""
                        QLabel {{
                            color: {rrc_color};
                            border: 1px solid {rrc_color};
                            border-radius: 5px;
                            padding: 2px 8px;
                            font-weight: bold;
                            font-size: 11px;
                        }}
                    """)

            #===========================================================================================================

        # อัปเดตกราฟ FFT ทุกๆ 0.2 วินาที (20 จุด) โดยใช้ข้อมูลย้อนหลัง 3.0 วินาที (300 จุด)=============================================
        if len(self.a_Real_body) >= 100 and len(self.a_Real_body) % 20 == 0:
            freqs_b, mags_b, dom_f_body = FFT_Spectrum(self.t_Body[-500:], self.a_Real_body[-500:])
            freqs_w, mags_w, dom_f_wheel = FFT_Spectrum(self.t_Wheel[-500:], self.a_Real_Wheel[-500:])

            # อัปเดตเส้นกราฟ FFT
            self.curve_fft_body.setData(freqs_b, mags_b)
            self.curve_fft_wheel.setData(freqs_w, mags_w)

            # อัปเดตข้อความความถี่เด่น
            self.lbl_fft.setText(f"Dominant Freq (Body / Wheel):  {dom_f_body:.2f} Hz / {dom_f_wheel:.2f} Hz")

        #===============================================================================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = VibrationMonitorApp()
    window.show()
    sys.exit(app.exec())