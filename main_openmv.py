# main_openmv.py (MicroPython)
import sensor
import image
import time
import pyb

# 1. Инициализация камеры согласно статье (640x480)
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.VGA)  # 640x480
sensor.skip_frames(time=2000)

# Отключение автонастроек для стабильного распознавания QR
sensor.set_auto_gain(False)
sensor.set_auto_whitebal(False)

usb = pyb.USB_VCP()
clock = time.clock()

last_payload = None
last_send_ms = 0
DEBOUNCE_MS = 2500  # Защита от повторной отправки одного кадра

while True:
    clock.tick()
    img = sensor.snapshot()
    codes = img.find_qrcodes()

    if codes:
        payload = codes[0].payload()
        now_ms = time.ticks_ms()

        # Отправляем только новый код или после истечения debounce
        if payload != last_payload or (now_ms - last_send_ms > DEBOUNCE_MS):
            last_payload = payload
            last_send_ms = now_ms

            # Формат передачи: QR:<данные>\r\n
            msg = f"QR:{payload}\r\n"
            usb.write(msg)

            # Визуальная отладка на экране камеры
            img.draw_rectangle(codes[0].rect(), color=(0, 255, 0))
            img.draw_string(codes[0].x(), codes[0].y() - 10, payload, color=(255, 255, 0), scale=2)
    else:
        last_payload = None  # Сброс при исчезновении кода

    # Программное ограничение до ~10 FPS
    time.sleep(max(0, 0.1 - (1.0 / max(clock.fps(), 1e-9))))
