import json
from datetime import datetime
from pathlib import Path

DATA_FILE = Path("parking_data.json")
RATE_PER_HOUR = 30


class ParkingLot:
    def __init__(self):
        self.active_vehicles: dict[str, dict] = {}
        self.history: list[dict] = []
        self.load()

    def load(self):
        if DATA_FILE.exists():
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            self.active_vehicles = data.get("active_vehicles", {})
            self.history = data.get("history", [])

    def save(self):
        DATA_FILE.write_text(
            json.dumps(
                {"active_vehicles": self.active_vehicles, "history": self.history},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    @staticmethod
    def _parse_time(ts: str | None) -> datetime:
        if not ts:
            return datetime.now()
        return datetime.fromisoformat(ts)

    def enter(self, plate: str, vehicle_type: str = "car", ts: str | None = None) -> str:
        plate = plate.strip().upper()
        if plate in self.active_vehicles:
            return f"[阻擋] 車牌 {plate} 已在場內，禁止重複入場。"
        entry_dt = self._parse_time(ts)
        self.active_vehicles[plate] = {
            "entry_time": entry_dt.isoformat(),
            "vehicle_type": vehicle_type,
        }
        self.save()
        return f"[入場成功] 車牌 {plate} ({vehicle_type}) 於 {entry_dt.strftime('%Y-%m-%d %H:%M:%S')} 入場。"

    def exit(self, plate: str, ts: str | None = None) -> str:
        plate = plate.strip().upper()
        if plate not in self.active_vehicles:
            return f"[阻擋] 車牌 {plate} 不在場內，無法出場。"
        info = self.active_vehicles.pop(plate)
        entry_dt = datetime.fromisoformat(info["entry_time"])
        exit_dt = self._parse_time(ts)
        if exit_dt < entry_dt:
            exit_dt = entry_dt

        seconds = (exit_dt - entry_dt).total_seconds()
        hours = max(1, int((seconds + 3599) // 3600))
        multiplier = 0.5 if info["vehicle_type"] == "moto" else 1.0
        fee = int(round(hours * RATE_PER_HOUR * multiplier))

        record = {
            "plate": plate,
            "vehicle_type": info["vehicle_type"],
            "entry_time": entry_dt.isoformat(),
            "exit_time": exit_dt.isoformat(),
            "billed_hours": hours,
            "fee": fee,
        }
        self.history.append(record)
        self.save()
        return f"[出場結算] 車牌 {plate} | 停留 {hours} 小時 (計費) | 金額: {fee} 元"

    def status(self) -> str:
        if not self.active_vehicles:
            return "目前場內無車輛。"
        lines = [f"場內車輛數: {len(self.active_vehicles)}"]
        for plate, info in self.active_vehicles.items():
            lines.append(f"  - {plate} ({info['vehicle_type']}) @ {info['entry_time']}")
        return "\n".join(lines)


def main():
    lot = ParkingLot()
    print("=== 智慧停車場系統 (Mac Demo) ===")
    print("指令: enter <車牌> [car|moto] [YYYY-MM-DDTHH:MM] | exit <車牌> [YYYY-MM-DDTHH:MM] | status | quit")
    while True:
        raw = input("> ").strip()
        if not raw:
            continue
        parts = raw.split()
        cmd = parts[0].lower()

        if cmd == "quit":
            break
        elif cmd == "status":
            print(lot.status())
        elif cmd == "enter" and len(parts) >= 2:
            plate = parts[1]
            vtype = parts[2] if len(parts) >= 3 and parts[2] in ("car", "moto") else "car"
            ts = parts[3] if len(parts) >= 4 else None
            print(lot.enter(plate, vtype, ts))
        elif cmd == "exit" and len(parts) >= 2:
            plate = parts[1]
            ts = parts[2] if len(parts) >= 3 else None
            print(lot.exit(plate, ts))
        else:
            print("格式錯誤，請重新輸入。")


if __name__ == "__main__":
    main()
