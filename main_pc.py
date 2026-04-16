# main_pc.py
import serial
import time
import logging
from db_manager import PartsDB

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

class RTKVisionSystem:
    def __init__(self, port: str = "COM3", baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.db = PartsDB()
        
        # 🔑 ЗАПРОШЕННАЯ ПЕРЕМЕННАЯ: порядковый номер программы обработки
        self.current_program_number: int = 0
        self.is_part_valid: bool = False
        self.last_scanned_id: str = ""
        
        self.serial_conn = None
        self.running = False

    def start(self):
        try:
            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(2)  # Ожидание инициализации OpenMV
        except serial.SerialException as e:
            logging.error(f"Не удалось подключиться к камере: {e}")
            return

        self.running = True
        logging.info("🟢 Система технического зрения запущена. Ожидание QR-кодов...")
        
        try:
            self._serial_loop()
        except KeyboardInterrupt:
            logging.info("🔴 Остановка системы по команде пользователя.")
        finally:
            self.stop()

    def _serial_loop(self):
        """Чтение данных от OpenMV в синхронном режиме"""
        buffer = ""
        while self.running:
            if self.serial_conn.in_waiting:
                chunk = self.serial_conn.read(self.serial_conn.in_waiting).decode('utf-8', errors='ignore')
                buffer += chunk
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    line = line.strip()
                    if line.startswith("QR:"):
                        payload = line[3:]
                        self._process_qr(payload)
            time.sleep(0.01)  # Разгрузка CPU

    def _process_qr(self, part_id: str):
        """Обработка идентификатора и запись номера программы в переменную"""
        if part_id == self.last_scanned_id:
            return  # Защита от повторной отправки одного кадра

        program_idx = self.db.get_program_index(part_id)
        
        if program_idx is not None:
            self.current_program_number = program_idx
            self.is_part_valid = True
            self.last_scanned_id = part_id
            logging.info(f"✅ Распознано: {part_id} | Программа обработки №{self.current_program_number} установлена.")
        else:
            self.current_program_number = 0
            self.is_part_valid = False
            self.last_scanned_id = part_id
            logging.warning(f"🛑 Ошибка номенклатуры: '{part_id}' отсутствует в БД. Цикл приостановлен.")

    def stop(self):
        self.running = False
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
        logging.info("🔌 Соединение с камерой закрыто.")

# ==========================================================
# ПРИМЕР ВНЕШНЕГО ДОСТУПА К ПЕРЕМЕННОЙ (для будущих интеграций)
# ==========================================================
if __name__ == "__main__":
    vision_system = RTKVisionSystem(port="COM3")  # Укажите актуальный порт
    
    # Запуск в отдельном потоке, чтобы переменная оставалась доступной извне
    import threading
    t = threading.Thread(target=vision_system.start, daemon=True)
    t.start()
    
    try:
        while True:
            # 🔍 Здесь видно текущее значение запрошенной переменной
            print(f"\r📦 Активная программа УП: №{vision_system.current_program_number} | Статус: {'✅ OK' if vision_system.is_part_valid else '⏸ Ожидание'}", end="")
            time.sleep(0.5)
    except KeyboardInterrupt:
        vision_system.stop()
