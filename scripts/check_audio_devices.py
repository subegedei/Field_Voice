import json

from fieldvoice.audio.device_manager import list_devices

if __name__ == "__main__":
    print(json.dumps([d.to_dict() for d in list_devices()], ensure_ascii=False, indent=2))
