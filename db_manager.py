# db_manager.py
import json
import os
from typing import Optional, Dict, Any

class PartsDB:
    def __init__(self, db_path: str = "parts_db.json"):
        self.db_path = db_path
        self._data = self._load()

    def _load(self) -> Dict[str, Any]:
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"❌ База данных не найдена: {self.db_path}")
        with open(self.db_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_program_index(self, part_id: str) -> Optional[int]:
        """Возвращает порядковый номер программы обработки или None, если детали нет в БД"""
        part = self._data.get(part_id)
        return part.get("program_index") if part else None

    def get_part_info(self, part_id: str) -> Optional[Dict[str, Any]]:
        """Возвращает полные параметры детали (для будущего расширения)"""
        return self._data.get(part_id)