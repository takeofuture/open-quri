import json
import time
import uuid
import shutil
import urllib.request
from pathlib import Path
from datetime import datetime

import run_basic as basic

OUT = Path("/workspaces/open-quri/.local_lec09")
RESULT = OUT / "basic_results.json"

# 既存結果をバックアップする
shutil.copy2(RESULT, OUT / "basic_results_backup.json")

records = json.loads(RESULT.read_text(encoding="utf-8"))

# 成功済みの質問だけ保持する
successful = {
    r["number"]: r
    for r in records
    if r.get("answer") and not r.get("error")
}

print(f"成功済み: {sorted(successful)}", flush=True)

offset = basic.TRACE.stat().st_size if basic.TRACE.exists() else 0

for number, question in enumerate(basic.QUESTIONS, 1):
    if number in successful:
        print(f"[{number}/10] 成功済みのためスキップ", flush=True)
        continue

    print(f"\n[{number}/10] {question}", flush=True)

    for attempt in range(1, 4):
        print(f"  試行 {attempt}/3", flush=True)
        started = time.monotonic()
        answer, events, error = "", [], ""

        try:
            payload = json.dumps({
                "message": question,
                "request_token": str(uuid.uuid4()),
            }).encode("utf-8")

            req = urllib.request.Request(
                basic.API,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=240) as response:
                body = response.read().decode("utf-8")

            events = basic.parse_events(body)

            answer = "".join(
                e.get("delta", "")
                for e in events
                if e.get("type") == "text-delta"
                and isinstance(e.get("delta"), str)
            )

            errors = [e for e in events if e.get("type") == "error"]
            if errors:
                error = json.dumps(errors, ensure_ascii=False)
            elif not answer:
                error = "回答が0文字でした"

        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"

        elapsed = round(time.monotonic() - started, 2)
        trace, offset = basic.read_new_trace(offset)

        record = {
            "number": number,
            "question": question,
            "answer": answer,
            "elapsed_s": elapsed,
            "trace": trace,
            "events": events,
            "error": error,
            "attempt": attempt,
            "executed_at": datetime.now().isoformat(),
        }

        if not error:
            successful[number] = record
            print(f"  成功: {elapsed}秒 / {len(answer)}文字", flush=True)
            break

        print(f"  エラー: {error}", flush=True)

        if attempt < 3:
            time.sleep(3)

    # 各質問の終了ごとに保存
    all_records = [
        successful.get(i, record if i == number else None)
        for i in range(1, len(basic.QUESTIONS) + 1)
    ]
    all_records = [r for r in all_records if r is not None]

    basic.save(all_records)

    if error:
        print("3回失敗したため、ここで中断します。")
        break

print(f"\n成功: {len(successful)}/10問")
print("結果:", RESULT)
print("Markdown:", OUT / "basic_results.md")
