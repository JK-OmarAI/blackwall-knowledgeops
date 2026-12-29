"""CI only. Run against a fresh disposable instance."""

import base64
import json
from pathlib import Path
from urllib.request import Request, urlopen

keys = dict(line.split("=", 1) for line in Path(".env").read_text().splitlines())


def request(path, data=None, key="TEAM_A_KEY"):
    r = Request(
        "http://127.0.0.1:8190/api/" + path,
        json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + keys[key]},
    )
    with urlopen(r, timeout=45) as response:
        return json.load(response)


def upload(file):
    return dict(name=file.name, content=base64.b64encode(file.read_bytes()).decode())


request("sources", dict(expected=0, **upload(Path("examples/service-handbook.pdf"))))
q = {"question": "What is the response deadline for priority incidents?"}
r = request("ask", q)
assert "30 minutes" in r["answer"] and r["citation"]["page"] == 2
assert request("ask", q, "TEAM_B_KEY")["answer"] is None
print("Container inference, citation and separation passed")

text = "يفتح مكتب الدعم الساعة ٨:٣٠ صباحًا."
request(
    "sources", dict(expected=0, name="hours.txt", content=base64.b64encode(text.encode()).decode())
)
assert request("ask", {"question": "متى يفتح مكتب الدعم؟"})["answer"] == text
assert request("ask", {"question": "متى يغلق مكتب الدعم؟"})["answer"] is None
print("Arabic inference and abstention passed")

request("sources", dict(expected=0, **upload(Path("evaluation/scans/clinic.pdf"))))
scan = request("ask", {"question": "أين يقع مكتب الاستقبال؟"})
assert scan["citation"]["ocr"] and scan["citation"]["page"] == 1
assert scan["answer"] == "يقع مكتب الاستقبال قرب المدخل."
print("Offline OCR citation passed")
