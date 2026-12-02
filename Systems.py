import math
from scipy.signal import find_peaks
import numpy as np

def Dampingratio (a1,a2):#คำนวณ Dampingratio

    if (a1/a2) > 0 and a2 != 0 :
        delta = math.log(a1 / a2)
        zeta_s = (delta / math.sqrt((4*(math.pi**2))+(delta**2)))
        return zeta_s
    else:
        return 0.0

def analyze_vibration(a_data):

    height_threshold=0.05 #ความสูงขั้นต่ำของยอดคลื่น
    min_distance = 10 #ระยะห่างขั้นต่ำระหว่างยอดคลื่น 2 ยอด
    peaks_idx, _ = find_peaks(a_data, height=height_threshold, distance=min_distance)
    a_Peaks = [a_data[i] for i in peaks_idx]

    zeta_list = []
    # วนลูปคำนวณทุกคู่ที่กำลังลดลง (A1/A2, A2/A3, A3/A4 ...) ตามภาพ
    for i in range(len(a_Peaks) - 1):
        a_curr = a_Peaks[i]
        a_next = a_Peaks[i + 1]
        if a_curr > a_next and a_next > 0:
            z = Dampingratio(a_curr, a_next)
            zeta_list.append(z)

    # คืนค่าเฉลี่ยของทุกคู่ที่พบ (หรือเลือก zeta_list[-1] ถ้าต้องการเฉพาะคู่ล่าสุด)
    latest_zeta = sum(zeta_list) / len(zeta_list) if len(zeta_list) > 0 else None
    return a_Peaks, latest_zeta

def Status_Dampingratio (zeta_s):
    if zeta_s <= 0:
        return "● Standby", "#F1F5F9", "#475569"#● รอข้อมูล / รถจอดนิ่ง (Standby)"
    elif zeta_s < 0.15:
        return "✕ Defect", "#FEE2E2", "#991B1B"#"✕ เสื่อมสภาพ / รั่ว (Defect)"
    elif 0.15 <= zeta_s < 0.20:
        return "! Weak", "#FEF3C7", "#92400E"#"! เริ่มเสื่อมสภาพ / ย้วย (Weak)"
    elif 0.20 <= zeta_s <= 0.40:
        return "✓ Optimal", "#D1FAE5", "#065F46"#"✓ สภาพปกติ / สมดุล (Optimal)"

    elif zeta_s > 0.40 :
        return "▲ Harsh", "#EDE9FE", "#5B21B6"  # "▲ แข็งกระด้าง / หนืดเกินเกณฑ์ (Harsh)"
    else:
        return "Error"

#=======================================================================================================================

def Transmissibility (a_s,a_u):
    if a_u != 0 :
        Ta = a_s / a_u
        return Ta
    else:
        return 0.0


def calc_avg_transmissibility(body_list, wheel_list):
    """คำนวณ Transmissibility จากค่าเฉลี่ยขนาดความเร่ง (Mean Absolute)"""
    if len(body_list) == 0 or len(wheel_list) == 0:
        return 0.0

    min_len = min(len(body_list), len(wheel_list))#ตัดเอาข้อมูล 500 ตัวล่าสุดของทั้งคู่ มาคำนวณ
    # ใช้ abs() เพื่อไม่ให้ค่าบวกกับค่าลบหักล้างกันเป็นศูนย์
    avg_body = sum(abs(x) for x in body_list[-min_len:]) / min_len
    avg_wheel = sum(abs(x) for x in wheel_list[-min_len:]) / min_len

    return Transmissibility(avg_body, avg_wheel)

    """
    ถ้าเอา 100 คู่มาหารกันก่อนแล้วค่อยเฉลี่ย ใน 100 คู่นั้นอาจมีบางจุดที่ล้อวิ่งผ่านค่าใกล้ 0 (เช่น 0.0001) ทำให้เกิดตัวเลขเพี้ยนหลักพันติดเข้าไปในกลุ่ม 
    พอเอาไปเฉลี่ยค่าก็จะเพี้ยนตามไปด้วย แต่การ หาค่าเฉลี่ยของตัวถังและล้อแยกกันให้เสร็จก่อน แล้วค่อยเอามาหารกัน จะตัดปัญหาตัวหารเป็นศูนย์ทิ้งไปได้ทั้งหมด 
    ทำให้ได้ค่า Ta ที่นิ่งและแม่นยำ
    """

def Status_Transmissibility (Ta):
    if Ta <= 0 :
        return "● Standby", "#6C757D"  # ● รอข้อมูล / รถจอดนิ่ง (Standby)"

    elif Ta < 0.15 :
        return "High Isolaion","#0D9488"#นุ่มนวลมาก / ซับแรงดีเยี่ยม

    elif 0.15 <= Ta <= 0.35 :
        return "Optimal Isolation","#198754"#สภาพปกติ  / สมดุล

    elif 0.35 < Ta <= 0.50:
        return "Firm / Sport","#D97706" #หนืบแน่น / เริ่มกระด้าง

    elif 0.50 > Ta <= 0.85 :
        return "Harsh","#7C3AED"

    else :
        return "Resonance","#DC3545"#เสื่อมสภาพรุนแรง / สั่งพ้อง

#=======================================================================================================================
#Peak-to-Peak
def Peak_to_Peak (a_list):
    if len(a_list) == 0:
        return 0.0
    return max(a_list) - min(a_list)

#=============================================================================================================
#ใช้วิธี จับเวลาจริงจากจุดที่เกิดแรงกระแทกจนกราฟกลับมานิ่งอยู่ในกรอบ 0.05g
def Settling_Time(t_list, a_list, hold_samples=20):

    impact_thresh = 0.25 #เกณฑ์ที่ใช้ เริ่มนับว่าเกิดการกระแทก (เช่น 0.25g)
    settle_band = 0.05 # กรอบความนิ่งที่ยอมรับได้ (เช่น +- 0.05g ตามเอกสาร)


    if len(a_list) < 30:
        return 0.0

    # หาจุดแรกที่เริ่มเกิดการกระแทก (เกิน impact_thresh)
    start_idx = None
    for i, val in enumerate(a_list):
        if abs(val) >= impact_thresh:
            start_idx = i
            break

    # ถ้าไม่มีแรงกระแทกเลยในช่วงเวลานี้ ให้คืนค่า 0.0
    if start_idx is None:
        return 0.0

    #หาจุดสุดท้ายที่ยังแกว่งเกินกรอบ ±0.05g (นับย้อนจากท้ายสุดกลับมา)
    last_exceed_idx = start_idx
    for i in range(len(a_list) - 1, start_idx - 1, -1):
        if abs(a_list[i]) > settle_band:
            last_exceed_idx = i
            break

    # เช็กว่าหลังจากจุด last_exceed_idx กราฟนิ่งอยู่ในกรอบครบตามเวลาที่กำหนดหรือยัง (เช่น 0.2 วินาที)
    # ถ้ายังไม่นิ่ง (เพิ่งเกิดการกระแทก) ให้แสดงเวลาที่กำลังวิ่งอยู่แบบ Real-time
    ts = t_list[last_exceed_idx] - t_list[start_idx]
    return max(0.0, ts)

def Status_Settling_Time (Ts):
    if Ts <= 0 :
        return "● Standby", "#6C757D"  # ● รอข้อมูล / รถจอดนิ่ง (Standby)"

    elif Ts < 0.80 :
        return "Stiff","#7C3AED"#แข็งกระด้าง / หนืดสูง

    elif 0.80 <= Ts <= 1.60 :
        return "Optimal","#198754"#สภาพปกติ / สมดุล

    elif 1.60 < Ts <= 2.00 :
        return "Weak","#D97706"#เริ่มเสื่อมสภาพ / ย้วย

    else :
        return "Defect","#DC3545"#เสื่อมสภาพรุนแรง / รั่ว


    

#====================================================================================================================

#====================================================================================================================

def Rebound_Compression_Ratio(t_body_list, a_body_list, t_wheel_list, a_wheel_list):

    # เช็กว่ามีข้อมูลเพียงพอ และจำนวนจุดเท่ากัน
    n = min(len(t_body_list), len(a_body_list), len(t_wheel_list), len(a_wheel_list))
    if n < 20:
        return 0.0

    # ตัดให้ขนาดเท่ากันพอดีและแปลงหน่วยความเร่งจาก g เป็น m/s^2
    t_s = np.array(t_body_list[-n:])
    a_s = np.array(a_body_list[-n:]) * 9.81

    t_u = np.array(t_wheel_list[-n:])
    a_u = np.array(a_wheel_list[-n:]) * 9.81

    # 1. ลบค่าเฉลี่ย (DC Offset) ของแต่ละตัวออกก่อนอินทิเกรต เพื่อป้องกันกราฟไหล (Drift)
    a_s_clean = a_s - np.mean(a_s)
    a_u_clean = a_u - np.mean(a_u)

    # 2. อินทิเกรตหาความเร็วแยกตามเวลาจริงของเซนเซอร์แต่ละตัว
    dt_s = np.diff(t_s, prepend=t_s[0])
    v_s = np.cumsum(a_s_clean * dt_s)

    dt_u = np.diff(t_u, prepend=t_u[0])
    v_u = np.cumsum(a_u_clean * dt_u)

    # 3. หาความเร็วสัมพัทธ์ v_rel = v_s - v_u และปรับศูนย์กลางให้อยู่ที่ 0
    v_rel = v_s - v_u
    v_rel = v_rel - np.mean(v_rel)

    # 4. แยกจังหวะ Rebound (v_rel > 0) และ Compression (v_rel < 0)
    reb_mask = v_rel > 0.005
    comp_mask = v_rel < -0.005

    if not np.any(reb_mask) or not np.any(comp_mask):
        return 0.0

    # 5. คำนวณค่า RMS ของแต่ละจังหวะ
    as_rms_reb = np.sqrt(np.mean(a_s[reb_mask] ** 2))
    vrel_rms_reb = np.sqrt(np.mean(v_rel[reb_mask] ** 2))

    as_rms_comp = np.sqrt(np.mean(a_s[comp_mask] ** 2))
    vrel_rms_comp = np.sqrt(np.mean(v_rel[comp_mask] ** 2))

    if vrel_rms_reb == 0 or vrel_rms_comp == 0:
        return 0.0

    c_reb = as_rms_reb / vrel_rms_reb
    c_comp = as_rms_comp / vrel_rms_comp

    if c_comp == 0:
        return 0.0

    return c_reb / c_comp

#สูรตลัด ไม่ใช้
"""
def calc_peak_accel_ratio(a_body_list):
    if len(a_body_list) == 0:
        return 0.0

    peak_pos = max(a_body_list)
    peak_neg = abs(min(a_body_list))

    if peak_neg < 0.05:  # ป้องกันการหารด้วยศูนย์ตอนรถวิ่งทางเรียบ
        return 0.0

    return peak_pos / peak_neg
"""

def Status_Rebound_Compression_Ratio(r_rc):
    if r_rc is None or r_rc <= 0:
        return "Standby", "#6C757D"#รอข้อมูล

    elif r_rc < 1.20:
        return "Weak", "#991B1B"#วาล์ว Rebound รั่ว / ย้วย

    elif 1.20 <= r_rc < 1.50 :
        return "Soft", "#92400E"#เริ่มเสื่อมสภาพ

    elif 1.50 <= r_rc <= 3.00 :
        return "Optimal", "#065F46"#สมดุลมาตรฐาน

    elif 3.00 < r_rc <= 4.00 :
        return "Sport", "#1E40AF"#หนึบแน่น / จูนซิ่ง

    else :
        return "Over-stiff","#5B21B6"#วาล์ว Rebound หนืดเกิน


#=====================================================================================================================

#====================================================================================================================
import numpy as np

def FFT_Spectrum(t_list, a_list):
    """
    คำนวณกราฟสเปกตรัมความถี่ (FFT) จากข้อมูลย้อนหลัง (แนะนำ 200-300 จุด = 2-3 วินาที)
    คืนค่า: (freqs, magnitudes, dominant_freq)
    """
    n = len(a_list)
    if n < 50:
        return np.array([]), np.array([]), 0.0

    # 1. คำนวณ Sampling Rate (fs) จริงจากแกนเวลา
    dt = (t_list[-1] - t_list[0]) / (n - 1)
    if dt <= 0:
        return np.array([]), np.array([]), 0.0
    fs = 1.0 / dt

    # 2. ลบค่าเฉลี่ย (DC Offset) และคูณ Hanning Window เพื่อลดการกระจายของสเปกตรัม
    signal = np.array(a_list) - np.mean(a_list)
    window = np.hanning(n)
    windowed_signal = signal * window

    # 3. คำนวณ Real FFT และปรับสเกลแอมพลิจูดให้ตรงตามจริง (หน่วย g)
    fft_vals = np.fft.rfft(windowed_signal)
    # ชดเชยพลังงานที่หายไปจาก Hanning Window (* 2.0)
    magnitudes = (2.0 / np.sum(window)) * np.abs(fft_vals)
    freqs = np.fft.rfftfreq(n, d=dt)

    # 4. หาความถี่หลักที่เด่นที่สุด (Dominant Frequency) โดยตัดย่านต่ำกว่า 0.3 Hz ทิ้ง
    valid_mask = freqs >= 0.3
    if np.any(valid_mask):
        valid_freqs = freqs[valid_mask]
        valid_mags = magnitudes[valid_mask]
        dom_freq = valid_freqs[np.argmax(valid_mags)]
    else:
        dom_freq = 0.0

    return freqs, magnitudes, dom_freq

""""
import math
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import make_interp_spline
import time
import time
import math
import random
import matplotlib.pyplot as plt
from scipy.signal import find_peaks

# 1. ฟังก์ชันสร้างหน้าต่างกราฟเริ่มต้น (เรียกครั้งเดียวก่อนเข้าลูป)
def init_graph():
    plt.ion()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    bg_color = '#07172b'
    fig.patch.set_facecolor(bg_color)
    ax.set_facecolor(bg_color)

    line1, = ax.plot([], [], color='#0095ff', linewidth=2, label='Wheel')
    line2, = ax.plot([], [], color='#ff8c00', linewidth=2, label='Body')

    # เพิ่มส่วนสร้างกล่องข้อความ zeta_text ตรงนี้
    zeta_text = ax.text(
        0.02, 0.92, 'Damping Ratio (zeta_s): Waiting...',
        transform=ax.transAxes, color='#00ffcc', fontsize=12, fontweight='bold',
        bbox=dict(facecolor='#0d2542', edgecolor='#3a608f', boxstyle='round,pad=0.4')
    )

    legend = ax.legend(loc='upper right', facecolor='#0d2542', edgecolor='#3a608f')
    for text in legend.get_texts():
        text.set_color('white')

    ax.set_ylim(-2.0, 2.0)
    ax.set_xlabel('Time (s)', color='white', fontsize=12)
    ax.set_ylabel('Acceleration (g)', color='white', fontsize=12)
    ax.axhline(0, color='#3a608f', linewidth=1)
    ax.grid(True, linestyle='--', alpha=0.35, color='#4a77a8')
    ax.tick_params(colors='white', labelsize=11)
    for spine in ax.spines.values():
        spine.set_color('#3a608f')

    plt.tight_layout()
    plt.show(block=False)

    # ส่ง zeta_text ออกมาเป็นตัวที่ 5
    return fig, ax, line1, line2, zeta_text

# 2. ฟังก์ชัน Plot_graph สำหรับอัปเดตเส้นกราฟแบบ Real-time
def Plot_graph(t1, y1, t2, y2, current_zeta=None, is_final=False):
    if current_zeta is not None:
        zeta_text.set_text(f'Damping Ratio (zeta_s): {current_zeta:.4f}')

    if is_final:
        line_wheel.set_data(t1, y1)
        line_body.set_data(t2, y2)
        if len(t1) > 0 and len(t2) > 0:
            ax.set_xlim(0, max(t1[-1], t2[-1]))
        fig.canvas.draw()
    else:
        line_wheel.set_data(t1[-200:], y1[-200:])
        line_body.set_data(t2[-200:], y2[-200:])
        if len(t1) > 0:
            current_t = t1[-1]
            ax.set_xlim(max(0, current_t - 5.0), max(5.0, current_t))
        fig.canvas.draw_idle()
        fig.canvas.flush_events()

def Dampingratio (a1,a2):#คำนวณ Dampingratio

    if (a1/a2) > 0 and a2 != 0 :
        delta = math.log(a1 / a2)
        zeta_s = (delta / math.sqrt((4*(math.pi**2))+(delta**2)))
        return zeta_s
    else:
        return 0.0

def analyze_vibration(a_data, height_threshold=0.05, min_distance=10):

    peaks_idx, _ = find_peaks(a_data, height=height_threshold, distance=min_distance)
    a_Peaks = [a_data[i] for i in peaks_idx]

    latest_zeta = None
    if len(a_Peaks) >= 2 and a_Peaks[-2] > a_Peaks[-1]:
        latest_zeta = Dampingratio(a_Peaks[-2], a_Peaks[-1])

    return a_Peaks, latest_zeta

# ส่วนรันทดสอบเฉพาะเวลาเปิดไฟล์ Systems.py โดยตรง (จะไม่ทำงานเมื่อถูก import)
if __name__ == "__main__":
    print("ทดสอบ Logic ใน Systems.py สำเร็จ")

#-----------------------------------------------------------------------------

a_Noise = []  # ความเร่งหลังจากกรอง Noise ออกแล้ว

a_Real_body = []
t_Body = []

a_Real_Wheel = []
t_Wheel = []

fig, ax, line_wheel, line_body, zeta_text = init_graph()
# จับเวลาเริ่มต้นของโปรแกรม (เลข 0 วินาที)
start_time = time.perf_counter()
loop_count = 0
print("กำลังบันทึกข้อมูล... (กดปุ่ม Stop สีแดงใน PyCharm เมื่อต้องการหยุดและแสดงผล)")

latest_zeta = None

try:
    while True:
        # --- ส่วนรับค่าจากเซนเซอร์จริง ---
        now = time.perf_counter() - start_time
        # จำลองการสั่นสะเทือนแบบหน่วงเป็นรอบๆ ทุก 3 วินาที
        t_cycle = now % 3.0
        senser_Wheel = 1.5 * math.exp(-1.5 * t_cycle) * math.sin(2 * math.pi * 2.5 * t_cycle)
        senser_body = 0.45 * math.exp(-1.2 * t_cycle) * math.sin(2 * math.pi * 1.5 * t_cycle)

        t_Wheel.append(time.perf_counter() - start_time)
        a_Real_Wheel.append(senser_Wheel)

        t_Body.append(time.perf_counter() - start_time)
        a_Real_body.append(senser_body)

        loop_count += 1

        # คำนวณและอัปเดตกราฟทุกๆ 5 รอบที่รับค่า
        if loop_count % 5 == 0:
            # ดึงเฉพาะช่วงหน้าต่างล่าสุด (200 จุด) มาหายอดคลื่นแบบ Real-time
            recent_body = a_Real_body[-200:]
            peaks_idx, _ = find_peaks(recent_body, height=0.05, distance=10)
            a_Peaks = [recent_body[i] for i in peaks_idx]

            # ถ้าเจอคลื่นอย่างน้อย 2 ลูก (1 คู่) ให้คำนวณคู่ล่าสุดทันที
            if len(a_Peaks) >= 2:
                # ดึง 2 ยอดล่าสุดที่เพิ่งเกิดขึ้น (a_Peaks[-2] คือลูกแรก, a_Peaks[-1] คือลูกถัดมา)
                if a_Peaks[-2] > a_Peaks[-1]:
                    latest_zeta = Dampingratio(a_Peaks[-2], a_Peaks[-1])
                    print(f"[{t_Body[-1]:.2f}s] ยอดคลื่นล่าสุด: {a_Peaks[-2]:.3f}, {a_Peaks[-1]:.3f} -> zeta_s: {latest_zeta:.4f}")

            # อัปเดตกราฟพร้อมส่งค่า latest_zeta ขึ้นไปโชว์บนหน้าต่าง
            Plot_graph(t_Wheel, a_Real_Wheel, t_Body, a_Real_body, current_zeta=latest_zeta)

        time.sleep(0.01)

except KeyboardInterrupt:
    print("\nหยุดการทำงานแล้ว กำลังแสดงกราฟภาพรวมทั้งหมด...")
    plt.ioff()
    Plot_graph(t_Wheel, a_Real_Wheel, t_Body, a_Real_body, current_zeta=latest_zeta, is_final=True)
    plt.show()  # ค้างหน้าต่างกราฟภาพรวมไว้หลังกดหยุด

"""
#==================================
"""
while(True):
    senser_body = float(0.0)
    senser_Wheel = float(0.0)


    t_Wheel.append(time.perf_counter() - start_time)  # บันทึกเวลาของล้อ (เช่น 1.0)
    a_Real_Wheel.append(senser_body)

    t_Body.append(time.perf_counter() - start_time)  # บันทึกเวลาของตัวถัง (เช่น 1.2)
    a_Real_body.append(senser_Wheel)

    count_a_real = len(a_Real_body)
    for i in range(count_a_real):  # กรอง noise ออกจาก Real
        if a_Real_body[i] > 0.05:
            a_Noise.append(a_Real_body[i])

    print(a_Noise[0:])

    count1 = len(a_Noise[0::2])
    count2 = len(a_Noise[1::2])

    if count1 > count2:  # กรองยอดคลื่นให้มีจำนวนเท่ากัน
        count = count2
    else:
        count = count1

    a1 = a_Noise[0::2]
    a2 = a_Noise[1::2]

    if count != 0:  # เริ่มประมวณผลเมื่อจำนวนยอดคลื่นมากกว่า 0 คู่
        for x in range(count):
            zeta_s = Dampingratio(a1[x], a2[x])
            print(f"Damping Ratio (zeta_s):{zeta_s:.4f}")

    ##หากเจอเหตุการณ์ที่
"""