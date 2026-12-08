from flask import request

def json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("请发送有效的 JSON 对象")
    return data

def text_field(data, name, limit, label):
    value = data.get(name, "")
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
        raise ValueError(f"{label}需为 1–{limit} 字")
    return value.strip()
