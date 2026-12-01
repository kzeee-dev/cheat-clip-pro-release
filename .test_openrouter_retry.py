import asyncio
import json
from backend.routers.translation import _translate_openrouter_batch

class FakeResponse:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass

    def json(self):
        return {"choices": [{"message": {"content": self.content}}]}

class FakeClient:
    def __init__(self):
        self.calls = 0

    async def post(self, *args, **kwargs):
        self.calls += 1

        # Batch awal 4 baris sengaja kehilangan satu baris.
        if self.calls == 1:
            data = [
                {"index": 0, "text": "Terjemahan A"},
                {"index": 1, "text": "Terjemahan B"},
                {"index": 2, "text": "Terjemahan C"},
            ]
        else:
            prompt = kwargs["json"]["messages"][1]["content"]
            source = json.loads(prompt.split("\n")[-1])
            data = [
                {"index": i, "text": f"Terjemahan {line['text']}"}
                for i, line in enumerate(source)
            ]

        return FakeResponse(json.dumps(data))

async def main():
    client = FakeClient()
    chunk = [{"text": letter, "start": i, "end": i + 1}
             for i, letter in enumerate(["A", "B", "C", "D"])]

    result = await _translate_openrouter_batch(
        client=client,
        model="test/mock",
        api_key="dummy-test-key",
        chunk=chunk,
        target_language="Indonesian",
    )

    assert len(result) == 4, result
    assert client.calls == 3, client.calls
    assert result == [
        "Terjemahan A", "Terjemahan B",
        "Terjemahan C", "Terjemahan D",
    ], result

    print("PASS: batch gagal berhasil dipecah dan diulang.")
    print("PASS: urutan 4 hasil tetap benar.")
    print("PASS: jumlah request mock:", client.calls)

asyncio.run(main())
